# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

MODES = ("shadow", "live")
LOCKS = {"share": "FOR SHARE", "update": "FOR UPDATE"}


class IePeriod(models.Model):
    _name = "ie.period"
    _description = "IE Period"
    _order = "company_id, date_from desc"
    _check_company_auto = True

    name = fields.Char(compute="_compute_name", store=True)
    date_from = fields.Date(required=True, readonly=True, index=True)
    date_to = fields.Date(required=True, readonly=True)
    state = fields.Selection(
        selection=[("open", "Open"), ("closing", "Closing"), ("closed", "Closed")],
        required=True,
        default="open",
        readonly=True,
    )
    mode = fields.Selection(
        selection=[("shadow", "Shadow"), ("live", "Live")],
        required=True,
        default="shadow",
        readonly=True,
    )
    closed_by = fields.Many2one(comodel_name="res.users", readonly=True)
    closed_at = fields.Datetime(readonly=True)
    close_message = fields.Text(readonly=True)
    company_id = fields.Many2one(
        comodel_name="res.company", required=True, readonly=True, index=True
    )

    _sql_constraints = [
        (
            "company_month_unique",
            "UNIQUE (company_id, date_from)",
            "A company has one IE period per month.",
        ),
    ]

    @api.depends("date_from")
    def _compute_name(self):
        for period in self:
            period.name = period.date_from.strftime("%Y-%m") if period.date_from else False

    # ------------------------------------------------------------------
    # Mode
    # ------------------------------------------------------------------

    @api.model
    def _ie_mode_on(self, date, company):
        """The ie.mode parameter on a date, or None when it is missing or not a mode."""
        try:
            mode = self.env["base.time.parameter"]._strict_get("ie.mode", date, company)
        except UserError as error:
            _logger.warning("IE: no mode for %s on %s: %s", company.name, date, error)
            return None
        if mode not in MODES:
            _logger.warning("IE: ie.mode of %s on %s is not a mode: %r", company.name, date, mode)
            return None
        return mode

    def _ie_refresh_mode(self):
        for period in self.filtered(lambda p: p.state == "open"):
            mode = self._ie_mode_on(period.date_from, period.company_id)
            if mode and mode != period.mode:
                period.sudo().mode = mode

    # ------------------------------------------------------------------
    # Periods ahead
    # ------------------------------------------------------------------

    @api.model
    def _ie_ensure_periods(self, company):
        """Create the company's missing periods from its start date to next month."""
        if not company.ie_start_date:
            return self.browse()
        Period = self.sudo()
        existing = set(Period.search([("company_id", "=", company.id)]).mapped("date_from"))
        month = company.ie_start_date.replace(day=1)
        last = company._ie_today().replace(day=1) + relativedelta(months=1)
        vals_list = []
        while month <= last:
            if month not in existing:
                vals_list.append(
                    {
                        "company_id": company.id,
                        "date_from": month,
                        "date_to": month + relativedelta(months=1, days=-1),
                        "mode": self._ie_mode_on(month, company) or "shadow",
                    }
                )
            month += relativedelta(months=1)
        return Period.create(vals_list)

    # ------------------------------------------------------------------
    # Closed dates and booking
    # ------------------------------------------------------------------

    @api.model
    def _ie_closed_through(self, company, closed_only=False):
        """The last day of the company's last closing or closed period, else False.

        With closed_only, closed periods only: the run builder builds a closing period, since the close
        runs it and the enrichment job never does while a period is closing.
        """
        states = ("closed",) if closed_only else ("closing", "closed")
        last = self.sudo().search(
            [("company_id", "=", company.id), ("state", "in", states)],
            order="date_to desc",
            limit=1,
        )
        return last.date_to or False

    @api.model
    def _ie_closed_for_any(self, date):
        """Whether a date is closed for any company that uses IE."""
        companies = self.env["res.company"].sudo().search([("ie_start_date", "!=", False)])
        for company in companies:
            through = self._ie_closed_through(company)
            if through and date <= through:
                return True
        return False

    @api.model
    def _ie_first_open(self, company):
        return self.sudo().search(
            [("company_id", "=", company.id), ("state", "=", "open")],
            order="date_from",
            limit=1,
        )

    def _ie_lock(self, mode):
        """Lock the periods' rows, then read their state again."""
        if not self:
            return
        self.env.cr.execute(
            f"SELECT id FROM ie_period WHERE id IN %s {LOCKS[mode]}", [tuple(self.ids)]
        )
        self.invalidate_recordset(["state"])

    @api.model
    def _ie_booking(self, date, company):
        """The booking date and period of a credit dated on a date: (date, period) or (False, empty)."""
        nothing = (False, self.browse())
        start = company.ie_start_date
        if not date or not start or date < start or date > company._ie_today():
            return nothing
        period = self.sudo().search(
            [
                ("company_id", "=", company.id),
                ("date_from", "<=", date),
                ("date_to", ">=", date),
            ],
            limit=1,
        )
        if not period:
            return nothing
        period._ie_lock("share")
        through = self._ie_closed_through(company)
        if period.state == "open" and not (through and date <= through):
            return (date, period)
        first = self._ie_first_open(company)
        if not first:
            return nothing
        first._ie_lock("share")
        if first.state != "open":
            return nothing
        return (first.date_from, first)

    # ------------------------------------------------------------------
    # The daily job
    # ------------------------------------------------------------------

    @api.model
    def _ie_daily(self):
        companies = self.env["res.company"].sudo().search([("ie_start_date", "!=", False)])
        for company in companies:
            self._ie_ensure_periods(company)
            self.sudo().search(
                [("company_id", "=", company.id), ("state", "=", "open")]
            )._ie_refresh_mode()
        self.env["ie.method"].sudo().search([])._ie_refresh_operation_times()
        self.env["mes.credit"]._ie_book_waiting()

    # ------------------------------------------------------------------
    # The close (technical design §10)
    # ------------------------------------------------------------------

    def _ie_close_checks(self):
        """The reasons the period cannot close yet. Later modules add theirs."""
        self.ensure_one()
        _ = self.env._
        errors = []
        if self.state != "open":
            errors.append(_("The period is not open."))
        if self.date_to >= self.company_id._ie_today():
            errors.append(_("The period has not ended yet."))
        earlier = self.sudo().search(
            [
                ("company_id", "=", self.company_id.id),
                ("date_from", "<", self.date_from),
                ("state", "!=", "closed"),
            ],
            order="date_from",
        )
        if earlier:
            errors.append(
                _("Earlier periods are not closed: %(periods)s.", periods=", ".join(earlier.mapped("name")))
            )
        return errors

    def action_close(self):
        self.ensure_one()
        self.check_access("write")
        errors = self._ie_close_checks()
        if errors:
            raise UserError("\n".join(errors))
        self._ie_lock("update")
        if self.state != "open":
            raise UserError(self.env._("The period is not open."))
        self.sudo().write({"state": "closing", "closed_by": self.env.uid, "close_message": False})
        self.env.ref("ie_base.ir_cron_ie_close").sudo()._trigger()
        return True

    @api.model
    def _ie_run_close(self):
        """The close job: run each closing period's steps, then lock it; on an error reopen it."""
        periods = self.sudo().search([("state", "=", "closing")], order="company_id, date_from")
        for period in periods:
            try:
                with self.env.cr.savepoint():
                    period._ie_close_steps()
                    period.write(
                        {
                            "state": "closed",
                            "closed_at": fields.Datetime.now(),
                            "mode": self._ie_mode_on(period.date_from, period.company_id)
                            or period.mode,
                        }
                    )
            except Exception as error:
                _logger.exception("IE: closing period %s of %s failed", period.name, period.company_id.name)
                period.write({"state": "open", "close_message": str(error)})

    def _ie_close_steps(self):
        """What the close does before the period locks. Later modules add their steps."""
        self.ensure_one()
        self.env["mes.credit"]._ie_enrich(periods=self)

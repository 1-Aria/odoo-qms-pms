# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools.sql import create_index

# Fields whose change makes a booked credit wait for enrichment again.
IE_FLAG_FIELDS = {"employee_id", "operation_id", "date_start", "credit_date", "qty", "active"}


class MesCredit(models.Model):
    _inherit = "mes.credit"

    ie_date = fields.Date(string="Booking Date", readonly=True, copy=False)
    ie_period_id = fields.Many2one(
        comodel_name="ie.period",
        string="IE Period",
        readonly=True,
        copy=False,
        index=True,
        ondelete="restrict",
    )
    ie_to_enrich = fields.Boolean(
        string="Waiting", readonly=True, copy=False, help="Waiting for the enrichment job."
    )
    ie_method_id = fields.Many2one(
        comodel_name="ie.method",
        string="Method",
        readonly=True,
        index="btree_not_null",
        ondelete="restrict",
    )
    ie_family_id = fields.Many2one(
        comodel_name="ie.family", string="Family", readonly=True, ondelete="restrict"
    )
    ie_sam_version_id = fields.Many2one(
        comodel_name="ie.sam.version", string="SAM Version", readonly=True, ondelete="restrict"
    )
    ie_sam = fields.Float(string="SAM", digits=(16, 4), readonly=True)
    ie_em_gross = fields.Float(string="Earned Minutes", digits=(16, 4), readonly=True)
    ie_run_id = fields.Many2one(
        comodel_name="ie.production.run",
        string="Run",
        readonly=True,
        copy=False,
        index="btree_not_null",
        ondelete="set null",
    )
    ie_late = fields.Boolean(
        string="Late", compute="_compute_ie_late", search="_search_ie_late",
        help="Booked in a later period than its credit date.",
    )

    def init(self):
        super().init()
        cr = self.env.cr
        create_index(cr, "mes_credit_ie_to_enrich_index", self._table, ["id"], where="ie_to_enrich")
        create_index(cr, "mes_credit_ie_employee_date_index", self._table, ["employee_id", "ie_date"])
        create_index(cr, "mes_credit_ie_line_date_index", self._table, ["line_id", "credit_date"])

    @api.depends("ie_date", "credit_date")
    def _compute_ie_late(self):
        for credit in self:
            credit.ie_late = bool(credit.ie_date) and credit.ie_date != credit.credit_date

    def _search_ie_late(self, operator, value):
        if operator not in ("=", "!="):
            raise UserError(self.env._("Unsupported search on Late."))
        self.env["mes.credit"].flush_model(["ie_date", "credit_date"])
        self.env.cr.execute(
            "SELECT id FROM mes_credit WHERE ie_date IS NOT NULL AND ie_date <> credit_date"
        )
        ids = [row[0] for row in self.env.cr.fetchall()]
        positive = (operator == "=") == bool(value)
        return [("id", "in" if positive else "not in", ids)]

    # ------------------------------------------------------------------
    # Booking (TD-70)
    # ------------------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        credits = super().create(vals_list)
        credits._ie_book()
        return credits

    def write(self, vals):
        res = super().write(vals)
        if "credit_date" in vals:
            self.sudo().filtered(
                lambda credit: not credit.ie_period_id or credit.ie_period_id.state == "open"
            )._ie_book()
        if IE_FLAG_FIELDS & vals.keys():
            waiting = self.sudo().filtered(
                lambda credit: credit.ie_period_id and not credit.ie_to_enrich
            )
            if waiting:
                waiting.write({"ie_to_enrich": True})
        return res

    def _ie_book(self):
        """Book the credits on their credit date, or late ones in the first open period."""
        Period = self.env["ie.period"]
        for credit in self.sudo():
            date, period = Period._ie_booking(credit.credit_date, credit.company_id)
            credit.write(
                {"ie_date": date, "ie_period_id": period.id, "ie_to_enrich": bool(period)}
            )

    @api.model
    def _ie_book_waiting(self):
        """Book the unbooked credits whose date has come, from each company's start date."""
        companies = self.env["res.company"].sudo().search([("ie_start_date", "!=", False)])
        Credit = self.sudo()
        for company in companies:
            Credit.search(
                [
                    ("company_id", "=", company.id),
                    ("ie_period_id", "=", False),
                    ("credit_date", ">=", company.ie_start_date),
                    ("credit_date", "<=", company._ie_today()),
                ]
            )._ie_book()

    # ------------------------------------------------------------------
    # The change hook (TD-58, TD-70)
    # ------------------------------------------------------------------

    def _mes_change_refusal(self):
        reason = super()._mes_change_refusal()
        if reason:
            return reason
        for credit in self.sudo():
            period = credit.ie_period_id
            if period.state in ("closing", "closed"):
                return self.env._(
                    "This credit is booked in closed IE period %(period)s.", period=period.name
                )
        return False

    # ------------------------------------------------------------------
    # Enrichment (TD-71)
    # ------------------------------------------------------------------

    @api.model
    def _ie_enrich(self, periods=None):
        """Give flagged credits their method, family, SAM and earned minutes.

        Without periods: the flagged credits of companies that use IE and have no closing period.
        With periods (the close): the flagged credits booked in them.
        """
        Credit = self.sudo().with_context(active_test=False)
        domain = [("ie_to_enrich", "=", True)]
        allowed = self.env["ie.period"]
        if periods is not None:
            allowed = periods.sudo()
            domain.append(("ie_period_id", "in", allowed.ids))
        else:
            companies = self.env["res.company"].sudo().search([("ie_start_date", "!=", False)])
            closing = self.env["ie.period"].sudo().search([("state", "=", "closing")])
            companies -= closing.company_id
            if not companies:
                return Credit.browse()
            domain.append(("company_id", "in", companies.ids))
        credits = Credit.search(domain)
        rebuild = {}
        for credit in credits:
            period = credit.ie_period_id
            if period and credit.line_id:
                # From the credit's date, or the start of the run it left (re-dated or archived).
                start = min(d for d in (credit.credit_date, credit.ie_run_id.date_start) if d)
                line = credit.line_id
                rebuild[line] = min(rebuild.get(line, start), start)
            vals = {"ie_to_enrich": False}
            if period and (period.state == "open" or period in allowed):
                method = credit.operation_id.ie_method_id
                version = method._ie_sam_at(credit.credit_date) if method else method.sam_version_ids
                vals.update(
                    {
                        "ie_method_id": method.id,
                        "ie_family_id": method.family_id.id,
                        "ie_sam_version_id": version.id,
                        "ie_sam": version.sam,
                        "ie_em_gross": credit.qty * version.sam,
                    }
                )
            credit.write(vals)
        Run = self.env["ie.production.run"]
        for line, start in rebuild.items():
            Run._ie_rebuild(line, start)
        return credits

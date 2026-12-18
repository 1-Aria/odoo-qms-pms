# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from collections import defaultdict

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import float_compare

# The context key under which the actions write a grant's decision (with elevated rights only).
IE_GRANT_ACTION = "ie_grant_action"
# Fields only the actions write.
IE_DECISION_FIELDS = {"state", "decided_by_id", "decided_at", "refusal_reason"}


def _fmt(value):
    return f"{value:g}"


class IeOffstandard(models.Model):
    _name = "ie.offstandard"
    _description = "Off-Standard Grant"
    _inherit = ["mail.thread"]
    _order = "date desc, id desc"

    employee_id = fields.Many2one(
        comodel_name="hr.employee", string="Worker", required=True, index=True, tracking=True
    )
    date = fields.Date(
        required=True, default=lambda self: self.env.company._ie_today(), tracking=True
    )
    code_id = fields.Many2one(
        comodel_name="ie.offstandard.code", string="Code", required=True, tracking=True
    )
    minutes = fields.Float(required=True, digits=(16, 4), tracking=True)
    note = fields.Text()
    state = fields.Selection(
        selection=[("requested", "Requested"), ("approved", "Approved"), ("refused", "Refused")],
        required=True,
        default="requested",
        readonly=True,
        index=True,
        tracking=True,
    )
    decided_by_id = fields.Many2one(
        comodel_name="res.users", string="Decided By", readonly=True, tracking=True
    )
    decided_at = fields.Datetime(string="Decided On", readonly=True)
    refusal_reason = fields.Text(readonly=True, tracking=True)
    period_id = fields.Many2one(
        comodel_name="ie.period",
        string="IE Period",
        compute="_compute_period_id",
        store=True,
        index=True,
    )
    company_id = fields.Many2one(related="employee_id.company_id", store=True, index=True)
    day_id = fields.Many2one(
        comodel_name="ie.worker.day",
        string="Worker-Day",
        readonly=True,
        index=True,
        ondelete="set null",
        help="Set by the worker-day rebuild.",
    )
    line_id = fields.Many2one(related="day_id.line_id", string="Line", store=True)

    _sql_constraints = [
        ("minutes_positive", "CHECK (minutes > 0)", "Granted minutes must be positive."),
    ]

    @api.depends("employee_id.company_id", "date")
    def _compute_period_id(self):
        Period = self.env["ie.period"].sudo()
        for grant in self:
            grant.period_id = Period.search(
                [
                    ("company_id", "=", grant.employee_id.company_id.id),
                    ("date_from", "<=", grant.date),
                    ("date_to", ">=", grant.date),
                ],
                limit=1,
            ) if grant.date and grant.employee_id else False

    # ------------------------------------------------------------------
    # Requests
    # ------------------------------------------------------------------

    @api.model
    def _ie_is_approver(self):
        return self.env.su or self.env.user.has_group("ie_time.group_ie_grant_approver")

    def _ie_is_action_write(self):
        return self.env.su and self.env.context.get(IE_GRANT_ACTION)

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [
            {key: value for key, value in vals.items() if key not in IE_DECISION_FIELDS}
            for vals in vals_list
        ]
        grants = super(IeOffstandard, self.with_context(mail_create_nolog=True)).create(vals_list)
        grants._ie_check_open()
        return grants

    def write(self, vals):
        if self._ie_is_action_write():
            return super().write(vals)
        if IE_DECISION_FIELDS & vals.keys():
            raise UserError(
                self.env._("A grant's decision changes only through Approve, Refuse and Send Back.")
            )
        self._ie_check_open()
        self._ie_check_editable()
        res = super().write(vals)
        if {"employee_id", "date"} & vals.keys():
            self._ie_check_open()
        return res

    def unlink(self):
        self._ie_check_open()
        self._ie_check_editable()
        return super().unlink()

    def _ie_check_open(self):
        """Grants live in open IE periods only, from the company's IE start date."""
        Period = self.env["ie.period"].sudo()
        for grant in self:
            company = grant.employee_id.sudo().company_id
            period = Period.search(
                [
                    ("company_id", "=", company.id),
                    ("date_from", "<=", grant.date),
                    ("date_to", ">=", grant.date),
                ],
                limit=1,
            )
            start = company.ie_start_date
            if not (start and grant.date >= start and period.state == "open"):
                raise UserError(
                    self.env._(
                        "Grants can only be dated in an open IE period (%(date)s).", date=grant.date
                    )
                )

    def _ie_check_editable(self):
        """Requests change only by their requester or an approver; decided grants not at all."""
        approver = self._ie_is_approver()
        for grant in self:
            if grant.state != "requested":
                raise UserError(
                    self.env._(
                        "Approved and refused grants cannot be changed or deleted; "
                        "a grant approver can send one back."
                    )
                )
            if not approver and grant.create_uid != self.env.user:
                raise UserError(
                    self.env._("Only the requester or a grant approver can change this request.")
                )

    # ------------------------------------------------------------------
    # Decisions
    # ------------------------------------------------------------------

    def _ie_check_approver(self):
        if not self._ie_is_approver():
            raise AccessError(self.env._("Only grant approvers can decide off-standard grants."))

    def _ie_check_state(self, states):
        if any(grant.state not in states for grant in self):
            raise UserError(
                self.env._("This action does not apply to grants in their current state.")
            )

    def _ie_write_decision(self, vals):
        self.sudo().with_context(**{IE_GRANT_ACTION: True}).write(vals)

    @api.model
    def _ie_paid_minutes(self, employee, date, period):
        """The worker's paid minutes on a date: final up to the completeness date, else expected."""
        employee = employee.sudo()
        figures = employee._attendance_days(date, date)[employee.id].get(date)
        if not figures:
            return 0.0
        through = period.sudo().attendance_through
        if through and date <= through:
            return (figures["normal_hours"] + figures["overtime_hours"]) * 60
        return figures["expected_hours"] * 60

    def action_ie_approve(self):
        """Approve requests within each worker-day's paid minutes and each code's cap; all or none."""
        self._ie_check_approver()
        if not self:
            return True
        self._ie_check_state(("requested",))
        self._ie_check_open()
        _ = self.env._
        Grant = self.sudo()
        days = defaultdict(lambda: Grant.browse())
        for grant in self.sudo().sorted("id"):
            days[(grant.employee_id, grant.date)] |= grant
        for (employee, date), grants in days.items():
            # Lock the worker-day's grants: a grant another approver changed meanwhile fails this
            # transaction on the concurrent update, and Odoo retries it on a fresh snapshot.
            self.env.cr.execute(
                "SELECT id FROM ie_offstandard WHERE employee_id = %s AND date = %s FOR UPDATE",
                [employee.id, date],
            )
            approved = Grant.search(
                [("employee_id", "=", employee.id), ("date", "=", date), ("state", "=", "approved")]
            )
            total = sum(approved.mapped("minutes"))
            by_code = defaultdict(float)
            for grant in approved:
                by_code[grant.code_id] += grant.minutes
            paid = self._ie_paid_minutes(employee, date, grants[:1].period_id)
            for grant in grants:
                total += grant.minutes
                if float_compare(total, paid, precision_digits=4) > 0:
                    raise UserError(
                        _(
                            "Approving %(minutes)s min would give %(name)s %(total)s min of approved "
                            "grants on %(date)s, above the %(paid)s paid minutes.",
                            minutes=_fmt(grant.minutes),
                            name=employee.name,
                            total=_fmt(total),
                            date=date,
                            paid=_fmt(paid),
                        )
                    )
                code = grant.code_id
                by_code[code] += grant.minutes
                if code.max_minutes > 0 and float_compare(
                    by_code[code], code.max_minutes, precision_digits=4
                ) > 0:
                    raise UserError(
                        _(
                            "%(code)s is capped at %(cap)s min per worker-day; %(name)s would have "
                            "%(total)s min on %(date)s.",
                            code=code.code,
                            cap=_fmt(code.max_minutes),
                            name=employee.name,
                            total=_fmt(by_code[code]),
                            date=date,
                        )
                    )
        self._ie_write_decision(
            {"state": "approved", "decided_by_id": self.env.uid, "decided_at": fields.Datetime.now()}
        )
        return True

    def action_ie_reset(self):
        """Send approved or refused grants back to requested, while their period is open."""
        self._ie_check_approver()
        self._ie_check_state(("approved", "refused"))
        self._ie_check_open()
        self._ie_write_decision(
            {"state": "requested", "decided_by_id": False, "decided_at": False, "refusal_reason": False}
        )
        return True

    def action_ie_refuse(self):
        self._ie_check_approver()
        self._ie_check_state(("requested",))
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Refuse Grants"),
            "res_model": "ie.offstandard.refuse",
            "view_mode": "form",
            "target": "new",
            "context": {"default_grant_ids": [(6, 0, self.ids)]},
        }

    def _ie_refuse(self, reason):
        self._ie_check_approver()
        self._ie_check_state(("requested",))
        self._ie_check_open()
        self._ie_write_decision(
            {
                "state": "refused",
                "refusal_reason": reason,
                "decided_by_id": self.env.uid,
                "decided_at": fields.Datetime.now(),
            }
        )
        return True

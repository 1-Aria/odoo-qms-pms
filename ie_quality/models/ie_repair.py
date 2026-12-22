# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import float_compare

from .ie_defect_attribution import CONFIRMED_STATES, FINAL_STATES

# The context key under which the actions write a repair's result (with elevated rights only).
IE_REPAIR_ACTION = "ie_repair_action"
# Fields only the actions write.
DECISION_FIELDS = {"result", "decided_by_id", "decided_at", "ie_date", "ie_period_id"}


class IeRepair(models.Model):
    _name = "ie.repair"
    _description = "Repair"
    _inherit = ["mail.thread"]
    _order = "id desc"
    _check_company_auto = True

    attribution_id = fields.Many2one(
        comodel_name="ie.defect.attribution",
        string="Defect",
        required=True,
        index=True,
        ondelete="restrict",
    )
    badge = fields.Char(store=False, help="Scan the repairer's badge: it fills the worker.")
    employee_id = fields.Many2one(
        comodel_name="hr.employee",
        string="Repaired By",
        required=True,
        index=True,
        check_company=True,
        tracking=True,
        help="The worker who made the pieces good: the one who made the defect, or someone else.",
    )
    qty = fields.Float(
        string="Pieces", digits="Product Unit of Measure", required=True, default=1.0, tracking=True
    )
    note = fields.Text()
    result = fields.Selection(
        selection=[("pending", "Pending"), ("pass", "Passed"), ("fail", "Failed")],
        required=True,
        default="pending",
        readonly=True,
        copy=False,
        index=True,
        tracking=True,
    )
    decided_by_id = fields.Many2one(
        comodel_name="res.users", string="Decided By", readonly=True, copy=False
    )
    decided_at = fields.Datetime(string="Result Set On", readonly=True, copy=False)
    # The booking: the day QC set the result, or the inspection's approval when that is later (D10)
    ie_date = fields.Date(
        string="Counted On",
        readonly=True,
        copy=False,
        index=True,
        help="Empty while the repair is pending or its inspection waits for approval.",
    )
    ie_period_id = fields.Many2one(
        comodel_name="ie.period",
        string="IE Period",
        readonly=True,
        copy=False,
        index=True,
        ondelete="restrict",
    )

    # The defect's: they follow its refresh while its period is open and are frozen with it (D12)
    inspection_id = fields.Many2one(related="attribution_id.inspection_id", store=True)
    defect_code_id = fields.Many2one(
        related="attribution_id.defect_code_id", string="Defect Code", store=True
    )
    bundle_id = fields.Many2one(related="attribution_id.bundle_id", store=True)
    operation_id = fields.Many2one(
        related="attribution_id.operation_id", string="Operation", store=True
    )
    line_id = fields.Many2one(related="attribution_id.line_id", string="Line", store=True)
    family_id = fields.Many2one(related="attribution_id.family_id", string="Family", store=True)
    company_id = fields.Many2one(related="attribution_id.company_id", store=True, index=True)
    sam = fields.Float(related="attribution_id.sam", string="SAM", store=True)
    em = fields.Float(
        string="Earned",
        digits=(16, 4),
        compute="_compute_em",
        store=True,
        help="Pieces × the SAM of the defect's operation, in minutes, once passed.",
    )

    _sql_constraints = [
        ("qty_positive", "CHECK (qty > 0)", "The repaired pieces must be positive."),
    ]

    @api.depends("qty", "sam", "result")
    def _compute_em(self):
        for repair in self:
            repair.em = repair.qty * repair.sam if repair.result == "pass" else 0.0

    @api.depends("bundle_id", "operation_id")
    def _compute_display_name(self):
        for repair in self:
            defect = repair.sudo()
            names = [name for name in (defect.bundle_id.name, defect.operation_id.name) if name]
            repair.display_name = " · ".join(names) or self.env._("New")

    # ------------------------------------------------------------------
    # Entry (D9)
    # ------------------------------------------------------------------

    @api.model
    def _ie_parse_badge(self, badge, company):
        """The worker of a badge in the company. Badges are HR's data, so they are read as superuser."""
        employee = (
            self.env["hr.employee"]
            .sudo()
            .search([("barcode", "=", badge.strip()), ("company_id", "=", company.id)], limit=1)
        )
        if not employee:
            raise UserError(self.env._("Unknown badge %(badge)s.", badge=badge))
        return employee

    @api.onchange("badge")
    def _onchange_badge(self):
        if not self.badge:
            return None
        badge, self.badge = self.badge, False
        try:
            employee = self._ie_parse_badge(badge, self.attribution_id.sudo().company_id)
        except UserError as error:
            return {"warning": {"title": self.env._("Badge"), "message": str(error)}}
        self.employee_id = employee.id
        return None

    @api.model
    def _ie_entry_vals(self, vals, attribution):
        """The values a user enters, a badge read into its worker unless a worker is given too."""
        vals = dict(vals)
        badge = vals.pop("badge", False)
        if badge and not vals.get("employee_id"):
            vals["employee_id"] = self._ie_parse_badge(badge, attribution.sudo().company_id).id
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        Attribution = self.env["ie.defect.attribution"]
        default = self.env.context.get("default_attribution_id")
        entered = []
        for vals in vals_list:
            attribution = Attribution.browse(vals.get("attribution_id") or default or [])
            vals = self._ie_entry_vals(vals, attribution)
            entered.append({key: value for key, value in vals.items() if key not in DECISION_FIELDS})
        repairs = super(IeRepair, self.with_context(mail_create_nolog=True)).create(entered)
        repairs._ie_check_attribution()
        repairs._ie_check_quantity()
        return repairs

    def write(self, vals):
        if self._ie_is_action_write():
            return super().write(vals)
        attribution = self.env["ie.defect.attribution"].browse(vals.get("attribution_id") or [])
        vals = self._ie_entry_vals(vals, attribution or self.attribution_id[:1])
        if DECISION_FIELDS & vals.keys():
            raise UserError(
                self.env._("A repair's result changes only through Pass, Fail and Return to Pending.")
            )
        self._ie_check_editable()
        res = super().write(vals)
        if "attribution_id" in vals:
            self._ie_check_attribution()
        if {"attribution_id", "qty"} & vals.keys():
            self._ie_check_quantity()
        return res

    def unlink(self):
        self._ie_check_editable()
        return super().unlink()

    # ------------------------------------------------------------------
    # Checks
    # ------------------------------------------------------------------

    @api.model
    def _ie_is_qc(self):
        return self.env.su or self.env.user.has_group(
            "quality_control_oca.group_quality_control_user"
        )

    def _ie_is_action_write(self):
        return self.env.su and self.env.context.get(IE_REPAIR_ACTION)

    def _ie_check_editable(self):
        """Pending repairs change only by their recorder or QC; decided ones not at all."""
        is_qc = self._ie_is_qc()
        for repair in self:
            if repair.result != "pending":
                raise UserError(
                    self.env._(
                        "A repair with a result cannot be changed or deleted; "
                        "QC can return it to pending."
                    )
                )
            if not is_qc and repair.create_uid != self.env.user:
                raise UserError(
                    self.env._("Only the person who recorded this repair or a QC user can change it.")
                )

    def _ie_check_attribution(self):
        """A repair needs a confirmed inspection and an operation to credit."""
        for attribution in self.sudo().attribution_id:
            if attribution.inspection_id.state not in CONFIRMED_STATES:
                raise UserError(self.env._("Confirm the inspection before recording repairs."))
            if not attribution.operation_id:
                raise UserError(
                    self.env._("This defect names no operation, so there is no repair to credit.")
                )

    def _ie_check_quantity(self):
        """A defect's pending and passed repairs hold at most its pieces, and none if it is closed."""
        attributions = self.sudo().attribution_id
        attributions._ie_touch()
        if attributions.disposition_id:
            raise UserError(self.env._("This defect is closed: reopen it first."))
        totals = {
            attribution.id: total
            for attribution, total in self.sudo()._read_group(
                [("attribution_id", "in", attributions.ids), ("result", "!=", "fail")],
                ["attribution_id"],
                ["qty:sum"],
            )
        }
        for attribution in attributions:
            total = totals.get(attribution.id, 0.0)
            if float_compare(total, attribution.qty, precision_digits=4) > 0:
                raise UserError(
                    self.env._(
                        "%(repaired)s pieces would be under repair or repaired; the defect has %(qty)s.",
                        repaired=f"{total:g}",
                        qty=f"{attribution.qty:g}",
                    )
                )

    # ------------------------------------------------------------------
    # The result (D10)
    # ------------------------------------------------------------------

    def _ie_check_qc(self):
        if not self._ie_is_qc():
            raise AccessError(self.env._("Only quality control users can set a repair's result."))

    def _ie_action_write(self, vals):
        self.sudo().with_context(**{IE_REPAIR_ACTION: True}).write(vals)

    def _ie_check_pending(self):
        if any(repair.result != "pending" for repair in self):
            raise UserError(self.env._("Only pending repairs can get a result."))

    def _ie_decide(self, result):
        """Give pending repairs their result, all or none, and book it."""
        self._ie_check_qc()
        self._ie_check_pending()
        # Touched, so that an approval at the same time does not miss the result it has to book.
        self.sudo().attribution_id._ie_touch()
        self._ie_action_write(
            {"result": result, "decided_by_id": self.env.uid, "decided_at": fields.Datetime.now()}
        )
        self._ie_book()
        return True

    def _ie_book(self):
        """Book each result on the local date QC set it, or on that of the inspection's final result when
        that is later: a repair never counts before its defect. Unbooked until both exist."""
        Period = self.env["ie.period"]
        Credit = self.env["mes.credit"]
        for repair in self.sudo():
            company, inspection = repair.company_id, repair.inspection_id
            date, period = False, Period
            if repair.decided_at and inspection.state in FINAL_STATES and inspection.date_done:
                day = max(
                    Credit._mes_local_date(repair.decided_at, company),
                    Credit._mes_local_date(inspection.date_done, company),
                )
                date, period = Period._ie_booking(day, company)
            repair._ie_action_write({"ie_date": date, "ie_period_id": period.id})

    def action_ie_pass(self):
        return self._ie_decide("pass")

    def action_ie_fail(self):
        return self._ie_decide("fail")

    def action_ie_partial(self):
        self.ensure_one()
        self._ie_check_qc()
        self._ie_check_pending()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Partly Passed"),
            "res_model": "ie.repair.partial",
            "view_mode": "form",
            "target": "new",
            "context": {"default_repair_id": self.id},
        }

    def _ie_pass_partly(self, qty_passed):
        """Pass some of the pieces; the rest become a failed repair of the same worker."""
        self.ensure_one()
        self._ie_check_qc()
        self._ie_check_pending()
        rest = self.qty - qty_passed
        self.qty = qty_passed
        failed = self.create(
            {
                "attribution_id": self.attribution_id.id,
                "employee_id": self.employee_id.id,
                "qty": rest,
                "note": self.note,
            }
        )
        self._ie_decide("pass")
        failed._ie_decide("fail")
        return failed

    def action_ie_reset(self):
        """Return decided repairs to pending, while the period of their result is open."""
        self._ie_check_qc()
        if any(repair.result == "pending" for repair in self):
            raise UserError(self.env._("Only repairs with a result can return to pending."))
        periods = self.sudo().ie_period_id
        periods._ie_lock("share")
        for period in periods:
            if period.state != "open":
                raise UserError(
                    self.env._(
                        "This repair is booked in closed IE period %(period)s.", period=period.name
                    )
                )
        self._ie_action_write(
            {
                "result": "pending",
                "decided_by_id": False,
                "decided_at": False,
                "ie_date": False,
                "ie_period_id": False,
            }
        )
        # a failed repair takes its pieces back
        self._ie_check_quantity()
        return True

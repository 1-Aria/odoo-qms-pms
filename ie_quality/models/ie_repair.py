# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import float_compare

from .ie_defect_attribution import FINAL_STATES

# The context key under which the system writes repair lines (with elevated rights only).
IE_REPAIR_ACTION = "ie_repair_action"


class IeRepair(models.Model):
    """A repair credit's allocation to one defect, with QC's result (step 4, D17).

    Lines are made by the system when a repair is scanned or credited by hand; users only set
    their result."""

    _name = "ie.repair"
    _description = "Repair"
    _inherit = ["mail.thread"]
    _order = "id desc"
    _check_company_auto = True

    credit_id = fields.Many2one(
        comodel_name="mes.credit",
        string="Repair Credit",
        required=True,
        readonly=True,
        index=True,
        ondelete="cascade",
        domain=[("kind", "=", "repair")],
    )
    attribution_id = fields.Many2one(
        comodel_name="ie.defect.attribution",
        string="Defect",
        required=True,
        readonly=True,
        index=True,
        ondelete="restrict",
    )
    employee_id = fields.Many2one(
        related="credit_id.employee_id", string="Repaired By", store=True, index=True
    )
    date_start = fields.Datetime(related="credit_id.date_start", string="Started")
    date_finish = fields.Datetime(related="credit_id.date_finish", string="Finished")
    source = fields.Selection(related="credit_id.source")
    qty = fields.Float(string="Pieces", digits="Product Unit of Measure", required=True, readonly=True)
    note = fields.Char(related="credit_id.note", string="Note")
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
    # Made and changed by the system only (D17)
    # ------------------------------------------------------------------

    def _ie_is_action_write(self):
        return self.env.su and self.env.context.get(IE_REPAIR_ACTION)

    def _ie_system(self):
        return self.sudo().with_context(**{IE_REPAIR_ACTION: True})

    def _ie_refuse_user_change(self):
        raise UserError(
            self.env._("Repairs are recorded by scanning; they change only through their result.")
        )

    @api.model_create_multi
    def create(self, vals_list):
        if not self._ie_is_action_write():
            self._ie_refuse_user_change()
        return super(IeRepair, self.with_context(mail_create_nolog=True)).create(vals_list)

    def write(self, vals):
        if not self._ie_is_action_write():
            self._ie_refuse_user_change()
        return super().write(vals)

    def unlink(self):
        if not self._ie_is_action_write():
            self._ie_refuse_user_change()
        return super().unlink()

    # ------------------------------------------------------------------
    # The result (D10)
    # ------------------------------------------------------------------

    @api.model
    def _ie_is_qc(self):
        return self.env.su or self.env.user.has_group(
            "quality_control_oca.group_quality_control_user"
        )

    def _ie_check_qc(self):
        if not self._ie_is_qc():
            raise AccessError(self.env._("Only quality control users can set a repair's result."))

    def _ie_check_pending(self):
        if any(repair.result != "pending" for repair in self):
            raise UserError(self.env._("Only pending repairs can get a result."))

    def _ie_decide(self, result):
        """Give pending repairs their result, all or none, and book it."""
        self._ie_check_qc()
        self._ie_check_pending()
        # Touched, so that an approval at the same time does not miss the result it has to book.
        self.sudo().attribution_id._ie_touch()
        self._ie_system().write(
            {"result": result, "decided_by_id": self.env.uid, "decided_at": fields.Datetime.now()}
        )
        self._ie_book()
        return True

    def _ie_book(self):
        """Book each result on the later of the day QC set it and the day the inspection's result
        became final: a repair never counts before its defect. Then the credits follow (D18)."""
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
            repair._ie_system().write({"ie_date": date, "ie_period_id": period.id})
        self.sudo().credit_id._ie_repair_refresh()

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
        """Pass some of the pieces; the rest become a failed line of the same repair credit."""
        self.ensure_one()
        self._ie_check_qc()
        self._ie_check_pending()
        rest = self.qty - qty_passed
        system = self._ie_system()
        system.write({"qty": qty_passed})
        failed = system.create(
            {"credit_id": self.credit_id.id, "attribution_id": self.attribution_id.id, "qty": rest}
        ).with_env(self.env)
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
        self._ie_system().write(
            {
                "result": "pending",
                "decided_by_id": False,
                "decided_at": False,
                "ie_date": False,
                "ie_period_id": False,
            }
        )
        # A failed repair takes its pieces back.
        self._ie_check_quantity()
        self.sudo().credit_id._ie_repair_refresh()
        return True

    def _ie_check_quantity(self):
        """A defect's pending and passed repairs hold at most its pieces, and none if it is closed."""
        attributions = self.sudo().attribution_id
        attributions._ie_touch()
        if attributions.disposition_id:
            raise UserError(self.env._("This defect is closed: reopen it first."))
        for attribution in attributions:
            held = sum(
                repair.qty for repair in attribution.repair_ids if repair.result != "fail"
            )
            if float_compare(held, attribution.qty, precision_digits=4) > 0:
                raise UserError(
                    self.env._(
                        "%(repaired)s pieces would be under repair or repaired; the defect has %(qty)s.",
                        repaired=f"{held:g}",
                        qty=f"{attribution.qty:g}",
                    )
                )

    def action_ie_remove(self):
        """Remove pending repairs' credits, and so the repairs (D20)."""
        self._ie_check_qc()
        credits = self.sudo().credit_id
        if any(repair.result != "pending" for repair in credits.ie_repair_ids):
            raise UserError(self.env._("This repair has a result: return it to pending first."))
        credits.write(
            {
                "active": False,
                "removed": True,
                "fixed": True,
                "set_by_id": self.env.uid,
                "set_at": fields.Datetime.now(),
                "note": self.env._("Removed by quality control"),
            }
        )
        return True

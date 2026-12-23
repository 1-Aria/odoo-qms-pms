# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import UserError

from ..models.ie_worker_period import GRADES


class IeGradeDecide(models.TransientModel):
    """A proposal rejected, or a grade set by hand, for the current month (D7)."""

    _name = "ie.grade.decide"
    _description = "Decide on a Grade"
    _check_company_auto = True

    kind = fields.Selection(
        selection=[("reject", "Reject"), ("manual", "By Hand")], required=True, default="manual"
    )
    worker_period_id = fields.Many2one(
        comodel_name="ie.worker.period", string="Worker Month", readonly=True, ondelete="cascade"
    )
    employee_id = fields.Many2one(
        comodel_name="hr.employee", string="Worker", required=True, check_company=True
    )
    company_id = fields.Many2one(
        comodel_name="res.company", required=True, default=lambda self: self.env.company
    )
    current_grade = fields.Selection(selection=GRADES, compute="_compute_current_grade")
    proposal_grade = fields.Selection(related="worker_period_id.proposal_grade")
    grade = fields.Selection(selection=GRADES, string="New Grade")
    reason = fields.Text(required=True)

    @api.depends("employee_id", "company_id")
    def _compute_current_grade(self):
        Record = self.env["ie.worker.period"]
        for wizard in self:
            last = Record.search(
                [
                    ("employee_id", "=", wizard.employee_id.id),
                    ("company_id", "=", wizard.company_id.id),
                ],
                order="date_from desc",
                limit=1,
            )
            wizard.current_grade = last.grade or "G1"

    def action_confirm(self):
        self.ensure_one()
        reason = (self.reason or "").strip()
        if not reason:
            raise UserError(self.env._("Give the reason for this decision."))
        if self.kind == "reject":
            self.worker_period_id._ie_reject(reason)
        else:
            self.env["ie.worker.period"]._ie_set_grade(
                self.employee_id, self.company_id, self.grade, reason, source=self.worker_period_id
            )
        return {"type": "ir.actions.act_window_close"}

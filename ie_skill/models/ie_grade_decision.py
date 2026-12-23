# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models

from .ie_worker_period import GRADES


class IeGradeDecision(models.Model):
    """What was decided about a worker's grade, by whom and why. Never edited or deleted (D10)."""

    _name = "ie.grade.decision"
    _description = "Grade Decision"
    _order = "id desc"

    worker_period_id = fields.Many2one(
        comodel_name="ie.worker.period",
        string="Worker Month",
        required=True,
        readonly=True,
        index=True,
        ondelete="restrict",
    )
    employee_id = fields.Many2one(
        related="worker_period_id.employee_id", string="Worker", store=True, index=True
    )
    period_id = fields.Many2one(related="worker_period_id.period_id", string="IE Period", store=True)
    company_id = fields.Many2one(related="worker_period_id.company_id", store=True, index=True)
    kind = fields.Selection(
        selection=[
            ("approve", "Approved"),
            ("reject", "Rejected"),
            ("manual", "By Hand"),
            ("inactivity", "Inactivity"),
        ],
        string="Decision",
        required=True,
        readonly=True,
    )
    grade_from = fields.Selection(selection=GRADES, string="From", required=True, readonly=True)
    grade_to = fields.Selection(
        selection=GRADES,
        string="To",
        required=True,
        readonly=True,
        help="For a rejection, the grade that was proposed.",
    )
    reason = fields.Text(readonly=True)
    decided_by_id = fields.Many2one(
        comodel_name="res.users",
        string="Decided By",
        readonly=True,
        help="Empty when the close applied inactivity.",
    )
    decided_at = fields.Datetime(string="Decided On", required=True, readonly=True)

    _sql_constraints = [
        (
            "reason_required",
            "CHECK (kind NOT IN ('reject', 'manual') OR reason IS NOT NULL)",
            "A rejection or a grade set by hand needs a reason.",
        ),
    ]

    @api.depends("employee_id", "period_id", "grade_from", "grade_to")
    def _compute_display_name(self):
        for decision in self:
            decision.display_name = (
                f"{decision.employee_id.name} · {decision.period_id.name} · "
                f"{decision.grade_from} → {decision.grade_to}"
            )

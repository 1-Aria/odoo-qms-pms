# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class IeWorkerPeriodFamily(models.Model):
    """A family the worker earned minutes in during the month, with its leeway (D5)."""

    _name = "ie.worker.period.family"
    _description = "Worker Month Family"
    _order = "worker_period_id, family_id"

    worker_period_id = fields.Many2one(
        comodel_name="ie.worker.period",
        string="Worker Month",
        required=True,
        readonly=True,
        index=True,
        ondelete="cascade",
    )
    family_id = fields.Many2one(
        comodel_name="ie.family", string="Family", required=True, readonly=True, ondelete="restrict"
    )
    skill_evaluated = fields.Boolean(readonly=True)
    proven = fields.Boolean(readonly=True, help="Proven on the period's first day: no leeway.")
    em_period = fields.Float(string="Earned this Month", digits=(16, 4), readonly=True)
    em_before = fields.Float(
        string="Earned Before",
        digits=(16, 4),
        readonly=True,
        help="Minutes earned in the family in all earlier months. They use up the leeway's limit.",
    )
    leeway = fields.Float(digits=(16, 4), readonly=True)
    employee_id = fields.Many2one(
        related="worker_period_id.employee_id", string="Worker", store=True, index=True
    )
    period_id = fields.Many2one(related="worker_period_id.period_id", string="IE Period", store=True)
    company_id = fields.Many2one(related="worker_period_id.company_id", store=True, index=True)

    _sql_constraints = [
        (
            "record_family_unique",
            "UNIQUE (worker_period_id, family_id)",
            "A monthly record has one line per family.",
        ),
    ]

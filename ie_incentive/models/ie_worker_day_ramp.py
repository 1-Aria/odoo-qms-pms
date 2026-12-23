# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class IeWorkerDayRamp(models.Model):
    """One ramp day of a run behind a worker-day's threshold (D3)."""

    _name = "ie.worker.day.ramp"
    _description = "Worker-Day Ramp Line"
    _order = "day_id, run_id, day_number"

    day_id = fields.Many2one(
        comodel_name="ie.worker.day", required=True, readonly=True, index=True, ondelete="cascade"
    )
    run_id = fields.Many2one(
        comodel_name="ie.production.run",
        string="Run",
        required=True,
        readonly=True,
        index=True,
        ondelete="cascade",
    )
    day_number = fields.Integer(string="Run Day", readonly=True, aggregator=None)
    r = fields.Float(
        string="Ramp Share",
        digits=(16, 4),
        readonly=True,
        aggregator=None,
        help="The share of the normal threshold asked on this day of the run.",
    )
    share = fields.Float(
        string="Share of Output %",
        digits=(16, 4),
        readonly=True,
        aggregator=None,
        help="The part of the day's earned minutes made in this run.",
    )
    allowance = fields.Float(
        string="Ramp Allowance",
        digits=(16, 4),
        readonly=True,
        help="Threshold minutes the ramp gave away. A report figure: it enters no pay figure.",
    )
    employee_id = fields.Many2one(related="day_id.employee_id", string="Worker", store=True, index=True)
    date = fields.Date(related="day_id.date", store=True, index=True)
    period_id = fields.Many2one(related="day_id.period_id", string="IE Period", store=True)
    company_id = fields.Many2one(related="day_id.company_id", store=True, index=True)
    line_id = fields.Many2one(related="run_id.line_id", string="Line", store=True)
    product_tmpl_id = fields.Many2one(related="run_id.product_tmpl_id", string="Style", store=True)
    product_type_id = fields.Many2one(
        related="run_id.product_tmpl_id.ie_product_type_id", string="Product Type", store=True
    )
    ramp_class = fields.Selection(related="run_id.ramp_class", store=True)

    _sql_constraints = [
        (
            "day_run_number_unique",
            "UNIQUE (day_id, run_id, day_number)",
            "A worker-day has one line per run day.",
        ),
    ]

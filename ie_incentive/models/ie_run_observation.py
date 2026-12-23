# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models
from odoo.tools import SQL


class IeRunObservation(models.Model):
    """What each worker reached in a run on each of its days, by family (D10). A query, not a table."""

    _name = "ie.run.observation"
    _description = "Run Efficiency"
    _auto = False
    _order = "date desc, id"
    _depends = {
        "mes.credit": [
            "active",
            "kind",
            "employee_id",
            "credit_date",
            "ie_date",
            "ie_run_id",
            "ie_family_id",
            "ie_em_gross",
        ],
        "ie.production.run": ["line_id", "product_tmpl_id", "familiarity", "ramp_class", "company_id"],
        "ie.production.run.day": ["run_id", "date", "day_number", "r"],
        "ie.worker.day": ["employee_id", "date", "period_id", "nam", "em_gross"],
        "ie.worker.period": ["employee_id", "period_id"],
        "ie.worker.period.family": ["worker_period_id", "family_id", "proven"],
        "product.template": ["ie_product_type_id"],
    }

    run_id = fields.Many2one(comodel_name="ie.production.run", string="Run", readonly=True)
    line_id = fields.Many2one(comodel_name="mrp.workcenter", string="Line", readonly=True)
    product_tmpl_id = fields.Many2one(comodel_name="product.template", string="Style", readonly=True)
    product_type_id = fields.Many2one(comodel_name="ie.product.type", string="Product Type", readonly=True)
    familiarity = fields.Selection(
        selection=[("new", "New"), ("return", "Return"), ("repeat", "Repeat"), ("start", "Start")],
        readonly=True,
    )
    ramp_class = fields.Selection(
        selection=[("R0", "R0 – no ramp"), ("R1", "R1"), ("R2", "R2"), ("R3", "R3")], readonly=True
    )
    date = fields.Date(readonly=True)
    day_number = fields.Integer(string="Run Day", readonly=True, aggregator=None)
    employee_id = fields.Many2one(comodel_name="hr.employee", string="Worker", readonly=True)
    family_id = fields.Many2one(comodel_name="ie.family", string="Family", readonly=True)
    proven = fields.Boolean(readonly=True, help="The worker had proven the family when the month started.")
    em = fields.Float(string="Earned (Gross)", digits=(16, 4), readonly=True)
    nam = fields.Float(
        string="NAM",
        digits=(16, 4),
        readonly=True,
        help="The worker's NAM, shared by the day's earned minutes.",
    )
    efficiency = fields.Float(
        string="Efficiency %",
        digits=(16, 4),
        readonly=True,
        aggregator="avg",
        help="Gross earned minutes ÷ NAM, over days with available time. Grouped: a ratio of sums.",
    )
    curve = fields.Float(
        string="Curve %",
        digits=(16, 4),
        readonly=True,
        aggregator="avg",
        help="The share of the normal threshold asked on the run day. Grouped: weighted by NAM.",
    )
    company_id = fields.Many2one(comodel_name="res.company", readonly=True)

    @property
    def _table_query(self):
        # A credit belongs to one row only, so the row's first credit is a stable id.
        return SQL(
            """
            SELECT MIN(credit.id) AS id,
                   run.id AS run_id,
                   run.line_id,
                   run.product_tmpl_id,
                   template.ie_product_type_id AS product_type_id,
                   run.familiarity,
                   run.ramp_class,
                   run.company_id,
                   run_day.date,
                   run_day.day_number,
                   run_day.r * 100 AS curve,
                   day.employee_id,
                   credit.ie_family_id AS family_id,
                   COALESCE(month_family.proven, FALSE) AS proven,
                   SUM(credit.ie_em_gross) AS em,
                   day.nam * SUM(credit.ie_em_gross) / day.em_gross AS nam,
                   CASE WHEN day.nam > 0 THEN day.em_gross / day.nam * 100 ELSE 0 END AS efficiency
              FROM ie_production_run_day run_day
              JOIN ie_production_run run ON run.id = run_day.run_id
              JOIN product_template template ON template.id = run.product_tmpl_id
              JOIN mes_credit credit
                ON credit.ie_run_id = run.id
               AND credit.credit_date = run_day.date
               AND credit.ie_date = credit.credit_date
               AND credit.active
               AND credit.kind = 'production'
               AND credit.ie_em_gross > 0
              JOIN ie_worker_day day
                ON day.employee_id = credit.employee_id
               AND day.date = credit.credit_date
               AND day.em_gross > 0
         LEFT JOIN ie_worker_period month
                ON month.employee_id = day.employee_id AND month.period_id = day.period_id
         LEFT JOIN ie_worker_period_family month_family
                ON month_family.worker_period_id = month.id
               AND month_family.family_id = credit.ie_family_id
          GROUP BY run.id, template.id, run_day.id, day.id, credit.ie_family_id, month_family.proven
            """
        )

    def _read_group_select(self, aggregate_spec, query):
        """Efficiency as a ratio of sums, and the curve weighted by NAM (D10). Output on days without
        available time counts in the earned minutes but not in the efficiency."""
        if aggregate_spec not in ("efficiency:avg", "curve:avg"):
            return super()._read_group_select(aggregate_spec, query)
        em, nam, curve = (
            self._field_to_sql(self._table, field, query) for field in ("em", "nam", "curve")
        )
        if aggregate_spec == "curve:avg":
            return SQL("SUM(%s * %s) / NULLIF(SUM(%s), 0)", curve, nam, nam)
        return SQL("SUM(CASE WHEN %s > 0 THEN %s END) / NULLIF(SUM(%s), 0) * 100", nam, em, nam)

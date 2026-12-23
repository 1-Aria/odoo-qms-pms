# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime

from odoo import api, fields, models
from odoo.tools import SQL, float_compare

FAMILY_GRADES = [("A", "A"), ("B", "B"), ("C", "C")]


class IeSkillEvaluation(models.Model):
    """One worker's figures in one skill-evaluated family over the window of a period's close (D2).

    Written by the close only, and never changed: the worker's skill history."""

    _name = "ie.skill.evaluation"
    _description = "Skill Evaluation"
    _order = "date_from desc, employee_id, family_id"

    period_id = fields.Many2one(
        comodel_name="ie.period",
        string="IE Period",
        required=True,
        readonly=True,
        index=True,
        ondelete="restrict",
    )
    date_from = fields.Date(related="period_id.date_from", string="Period Start", store=True)
    employee_id = fields.Many2one(
        comodel_name="hr.employee", string="Worker", required=True, readonly=True, index=True
    )
    family_id = fields.Many2one(
        comodel_name="ie.family", string="Family", required=True, readonly=True, ondelete="restrict"
    )
    family_grade = fields.Selection(
        selection=FAMILY_GRADES, required=True, readonly=True, help="The family's grade at the close."
    )
    window_from = fields.Date(required=True, readonly=True)
    window_to = fields.Date(required=True, readonly=True)
    volume = fields.Float(
        string="Volume (EM)",
        digits=(16, 4),
        readonly=True,
        help="Gross earned minutes in the family over the window, repairs included.",
    )
    nam = fields.Float(
        string="NAM", digits=(16, 4), readonly=True, help="The family's share of the net available minutes."
    )
    em_net = fields.Float(
        string="Earned (Net)", digits=(16, 4), readonly=True, help="Volume less the defect deductions."
    )
    pieces = fields.Float(digits=(16, 4), readonly=True, help="Production pieces credited, without repairs.")
    defective = fields.Float(string="Defective Pieces", digits=(16, 4), readonly=True)
    efficiency = fields.Float(
        string="Efficiency %",
        digits=(16, 4),
        readonly=True,
        aggregator=None,
        help="Net earned minutes ÷ NAM.",
    )
    defect_rate = fields.Float(
        string="Defect Rate %",
        digits=(16, 4),
        readonly=True,
        aggregator=None,
        help="Defective pieces ÷ credited pieces.",
    )
    result = fields.Selection(
        selection=[("proven", "Proven"), ("below", "Below"), ("not_evaluated", "Not Evaluated")],
        required=True,
        readonly=True,
        help="Not evaluated: too little work in the window. The worker's result in the family is kept.",
    )
    company_id = fields.Many2one(
        comodel_name="res.company", required=True, readonly=True, index=True
    )

    _sql_constraints = [
        (
            "period_employee_family_unique",
            "UNIQUE (period_id, employee_id, family_id)",
            "A family is evaluated once per worker and period.",
        ),
    ]

    @api.depends("employee_id", "family_id", "period_id")
    def _compute_display_name(self):
        for evaluation in self:
            evaluation.display_name = " · ".join(
                name
                for name in (
                    evaluation.employee_id.name,
                    evaluation.family_id.name,
                    evaluation.period_id.name,
                )
                if name
            )

    @api.model
    def _ie_evaluate(self, period):
        """Evaluate every worker's skill-evaluated families at the period's close; the evaluations."""
        period = period.sudo()
        company = period.company_id
        Parameter = self.env["base.time.parameter"]

        def parameter(code):
            return Parameter._strict_get(code, period.date_from, company)

        min_volume = parameter("ie.min_volume")
        eff_min = parameter("ie.eff_min")
        dr_max = parameter("ie.dr_max")
        window_to = period.date_to
        window_from = window_to - datetime.timedelta(days=parameter("ie.window_days") - 1)
        self.env.flush_all()
        rows = self.env.execute_query(
            SQL(
                """
                SELECT day.employee_id, line.family_id, family.grade,
                       SUM(COALESCE(line.em_gross, 0)), SUM(COALESCE(line.nam_share, 0)),
                       SUM(COALESCE(line.dd, 0)), SUM(COALESCE(line.qty, 0)),
                       SUM(COALESCE(line.defective_qty, 0))
                  FROM ie_worker_day_family line
                  JOIN ie_worker_day day ON day.id = line.day_id
                  JOIN ie_family family ON family.id = line.family_id
                  JOIN ie_machine_type machine ON machine.id = family.machine_type_id
                 WHERE day.company_id = %s AND day.date BETWEEN %s AND %s AND machine.skill_evaluated
              GROUP BY day.employee_id, line.family_id, family.grade
                HAVING SUM(COALESCE(line.em_gross, 0)) > 0
              ORDER BY day.employee_id, line.family_id
                """,
                company.id,
                window_from,
                window_to,
            )
        )
        vals_list = []
        for employee_id, family_id, grade, *figures in rows:
            volume, nam, dd, pieces, defective = (float(figure) for figure in figures)
            efficiency = (volume - dd) / nam if nam else 0.0
            defect_rate = defective / pieces if pieces else 0.0
            if float_compare(volume, min_volume, precision_digits=4) < 0 or nam <= 0 or pieces <= 0:
                result = "not_evaluated"
            elif (
                float_compare(efficiency, eff_min, precision_digits=6) >= 0
                and float_compare(defect_rate, dr_max, precision_digits=6) <= 0
            ):
                result = "proven"
            else:
                result = "below"
            vals_list.append(
                {
                    "period_id": period.id,
                    "employee_id": employee_id,
                    "family_id": family_id,
                    "family_grade": grade,
                    "window_from": window_from,
                    "window_to": window_to,
                    "volume": volume,
                    "nam": nam,
                    "em_net": volume - dd,
                    "pieces": pieces,
                    "defective": defective,
                    "efficiency": efficiency * 100,
                    "defect_rate": defect_rate * 100,
                    "result": result,
                    "company_id": company.id,
                }
            )
        return self.sudo().create(vals_list)

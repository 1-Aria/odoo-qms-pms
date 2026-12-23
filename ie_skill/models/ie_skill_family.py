# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import UserError


class IeSkillFamily(models.Model):
    """A worker's current result in a family (D3). The history is the evaluations."""

    _name = "ie.skill.family"
    _description = "Worker Skill"
    _order = "employee_id, family_id"

    employee_id = fields.Many2one(
        comodel_name="hr.employee", string="Worker", required=True, readonly=True, index=True
    )
    family_id = fields.Many2one(
        comodel_name="ie.family",
        string="Family",
        required=True,
        readonly=True,
        index=True,
        ondelete="restrict",
    )
    result = fields.Selection(
        selection=[("proven", "Proven"), ("below", "Below"), ("not_yet", "Not Yet")],
        required=True,
        readonly=True,
    )
    # A pivot shows numbers only (D11)
    proven = fields.Integer(
        string="Proven (1 or 0)", compute="_compute_proven", store=True, aggregator="sum"
    )
    evaluation_id = fields.Many2one(
        comodel_name="ie.skill.evaluation",
        string="Evaluation",
        readonly=True,
        ondelete="restrict",
        help="The evaluation the result comes from.",
    )
    result_date = fields.Date(
        readonly=True, help="The last day of the period whose close gave the result."
    )
    efficiency = fields.Float(related="evaluation_id.efficiency", store=True, aggregator="avg")
    defect_rate = fields.Float(related="evaluation_id.defect_rate", store=True, aggregator="avg")
    company_id = fields.Many2one(
        comodel_name="res.company", required=True, readonly=True, index=True
    )

    _sql_constraints = [
        (
            "employee_family_unique",
            "UNIQUE (employee_id, family_id)",
            "A worker has one result per family.",
        ),
    ]

    @api.depends("result")
    def _compute_proven(self):
        for skill in self:
            skill.proven = 1 if skill.result == "proven" else 0

    @api.depends("employee_id", "family_id")
    def _compute_display_name(self):
        for skill in self:
            names = (skill.employee_id.name, skill.family_id.name)
            skill.display_name = " · ".join(name for name in names if name)

    @api.model
    def _ie_apply(self, evaluations):
        """Each evaluated family's result becomes the worker's; the others keep theirs."""
        Skill = self.sudo()
        evaluated = evaluations.sudo().filtered(lambda line: line.result != "not_evaluated")
        existing = {
            (skill.employee_id.id, skill.family_id.id): skill
            for skill in Skill.search([("employee_id", "in", evaluated.employee_id.ids)])
        }
        vals_list = []
        for evaluation in evaluated:
            vals = {
                "result": evaluation.result,
                "evaluation_id": evaluation.id,
                "result_date": evaluation.period_id.date_to,
                "company_id": evaluation.company_id.id,
            }
            key = (evaluation.employee_id.id, evaluation.family_id.id)
            if key in existing:
                existing[key].write(vals)
            else:
                vals_list.append(dict(vals, employee_id=key[0], family_id=key[1]))
        Skill.create(vals_list)

    @api.model
    def _ie_reset(self, employees, period):
        """Inactive workers start again: every result back to not yet, the evaluations kept (D6)."""
        self.sudo().search(
            [("employee_id", "in", employees.ids), ("company_id", "=", period.company_id.id)]
        ).write({"result": "not_yet", "evaluation_id": False, "result_date": period.date_to})

    # ------------------------------------------------------------------
    # The profile's grade (D4)
    # ------------------------------------------------------------------

    @api.model
    def _ie_grade_rules(self, date, company):
        """The checked ie.grades: (grade, families, of which Grade A), the highest grade first."""
        rules = self.env["base.time.parameter"]._strict_get("ie.grades", date, company)
        try:
            checked = [(grade, int(families), int(grade_a)) for grade, families, grade_a in rules]
            valid = all(grade in ("G2", "G3", "G4") for grade, __, __ in checked)
        except (TypeError, ValueError):
            valid = False
        if not valid:
            raise UserError(
                self.env._("The parameter ie.grades is not a list of [grade, families, Grade A families].")
            )
        return sorted(checked, reverse=True)

    @api.model
    def _ie_profile(self, employees, date, company):
        """Each worker's profile: {employee id: (grade, proven skill-evaluated families)}.

        A family counts with the grade it had when it was evaluated."""
        rules = self._ie_grade_rules(date, company)
        proven = self.sudo().search(
            [
                ("employee_id", "in", employees.ids),
                ("company_id", "=", company.id),
                ("result", "=", "proven"),
            ]
        ).filtered(lambda skill: skill.family_id.skill_evaluated)
        by_employee = proven.grouped("employee_id")
        profiles = {}
        for employee in employees:
            skills = by_employee.get(employee.sudo(), self.browse())
            grade_a = len(skills.filtered(lambda skill: skill.evaluation_id.family_grade == "A"))
            grade = next(
                (name for name, families, minimum in rules if len(skills) >= families and grade_a >= minimum),
                "G1",
            )
            profiles[employee.id] = (grade, skills.family_id)
        return profiles

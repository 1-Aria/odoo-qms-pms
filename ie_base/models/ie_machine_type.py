# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models

SKILL_EVALUATED_COMPLEXITY = ("mechanic", "manual")


class IeMachineType(models.Model):
    _name = "ie.machine.type"
    _description = "Machine Type"
    _order = "code"
    _rec_names_search = ["code", "name"]

    code = fields.Char(required=True, help="The IE's code, as in timeSSD, e.g. LOCK1.")
    name = fields.Char(required=True, translate=True)
    purpose = fields.Char(help="e.g. Sewing machine, Pressing.")
    complexity = fields.Selection(
        selection=[
            ("automat", "Automatic"),
            ("semiautomat", "Semi-automatic"),
            ("mechanic", "Mechanic"),
            ("manual", "Manual"),
        ],
        required=True,
    )
    skill_evaluated = fields.Boolean(
        compute="_compute_skill_evaluated",
        store=True,
        readonly=False,
        help="Families on this machine type are skill-evaluated: qualifications, leeway and the "
        "grade. Follows the complexity; can be changed.",
    )
    family_ids = fields.One2many(comodel_name="ie.family", inverse_name="machine_type_id")
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("code_unique", "UNIQUE (code)", "This machine type code already exists."),
    ]

    @api.depends("complexity")
    def _compute_skill_evaluated(self):
        for machine_type in self:
            machine_type.skill_evaluated = machine_type.complexity in SKILL_EVALUATED_COMPLEXITY

    @api.depends("code", "name")
    def _compute_display_name(self):
        for machine_type in self:
            machine_type.display_name = f"[{machine_type.code}] {machine_type.name}"

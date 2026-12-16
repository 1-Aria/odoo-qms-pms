# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class IeFamily(models.Model):
    _name = "ie.family"
    _description = "Operation Family"
    _order = "code"
    _rec_names_search = ["code", "name"]

    code = fields.Char(required=True)
    name = fields.Char(required=True, translate=True, help="e.g. Collar setting.")
    machine_type_id = fields.Many2one(
        comodel_name="ie.machine.type", required=True, ondelete="restrict", index=True
    )
    grade = fields.Selection(
        selection=[("A", "A"), ("B", "B"), ("C", "C")],
        required=True,
        help="A: critical and precise or visible; C: not critical, hidden, low precision; "
        "B: the rest.",
    )
    skill_evaluated = fields.Boolean(related="machine_type_id.skill_evaluated")
    method_ids = fields.One2many(comodel_name="ie.method", inverse_name="family_id")
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("code_unique", "UNIQUE (code)", "This family code already exists."),
    ]

    @api.depends("name", "machine_type_id.code", "grade")
    def _compute_display_name(self):
        for family in self:
            family.display_name = " · ".join(
                part for part in (family.name, family.machine_type_id.code, family.grade) if part
            )

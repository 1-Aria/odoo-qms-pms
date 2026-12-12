# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class MesSection(models.Model):
    _name = "mes.section"
    _description = "Section"
    _order = "sequence, code"
    _rec_names_search = ["code", "name"]

    code = fields.Char(required=True, help="The IE's code for the section, e.g. SHR03.")
    name = fields.Char(
        required=True,
        translate=True,
        help="e.g. Collar, Sleeve, Front, Body. Each section prints as one ticket of a bundle.",
    )
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("code_unique", "UNIQUE (code)", "This section code already exists."),
    ]

    @api.depends("code", "name")
    def _compute_display_name(self):
        for section in self:
            section.display_name = (
                f"[{section.code}] {section.name}" if section.code else section.name
            )

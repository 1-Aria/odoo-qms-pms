# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class IeOffstandardCode(models.Model):
    _name = "ie.offstandard.code"
    _description = "Off-Standard Code"
    _order = "code"
    _rec_names_search = ["code", "name"]

    code = fields.Char(required=True)
    name = fields.Char(required=True, translate=True)
    max_minutes = fields.Float(
        string="Cap per Worker-Day",
        digits=(16, 4),
        help="Most approved minutes of this code per worker and day. 0: no cap.",
    )
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("code_unique", "UNIQUE (code)", "This off-standard code already exists."),
        ("max_minutes_positive", "CHECK (max_minutes >= 0)", "A cap cannot be negative."),
    ]

    @api.depends("code", "name")
    def _compute_display_name(self):
        for code in self:
            code.display_name = f"{code.code} {code.name}"

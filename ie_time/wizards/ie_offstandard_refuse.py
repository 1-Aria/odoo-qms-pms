# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class IeOffstandardRefuse(models.TransientModel):
    _name = "ie.offstandard.refuse"
    _description = "Refuse Off-Standard Grants"

    grant_ids = fields.Many2many(comodel_name="ie.offstandard", string="Grants", required=True)
    reason = fields.Text(required=True)

    def action_confirm(self):
        self.ensure_one()
        self.grant_ids._ie_refuse(self.reason)
        return {"type": "ir.actions.act_window_close"}

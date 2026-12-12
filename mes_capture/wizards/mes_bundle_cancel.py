# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class MesBundleCancel(models.TransientModel):
    _name = "mes.bundle.cancel"
    _description = "Cancel Bundles"

    bundle_ids = fields.Many2many(comodel_name="mes.bundle", string="Bundles", required=True)
    reason = fields.Char(required=True)

    def action_confirm(self):
        self.ensure_one()
        self.bundle_ids._mes_cancel(self.reason)
        return {"type": "ir.actions.act_window_close"}

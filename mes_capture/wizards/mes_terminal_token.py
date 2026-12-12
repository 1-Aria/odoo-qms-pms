# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class MesTerminalToken(models.TransientModel):
    _name = "mes.terminal.token"
    _description = "Terminal Setup Code"

    terminal_id = fields.Many2one(
        comodel_name="mes.terminal", required=True, readonly=True, ondelete="cascade"
    )
    qr_image = fields.Binary(string="Setup Code", attachment=False, readonly=True)

    def action_done(self):
        # The setup code holds the token: it is not kept once the device is set up.
        self.write({"qr_image": False})
        return {"type": "ir.actions.act_window_close"}

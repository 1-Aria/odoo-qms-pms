# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class MesReviewDismiss(models.TransientModel):
    _name = "mes.review.dismiss"
    _description = "Dismiss Review Items"

    review_ids = fields.Many2many(comodel_name="mes.review", string="Review Items", required=True)
    note = fields.Char(required=True)

    def action_confirm(self):
        self.ensure_one()
        self.env["mes.review"].check_access("write")
        self.review_ids.filtered(lambda item: item.state == "open").sudo().write(
            {
                "state": "dismissed",
                "note": self.note,
                "resolved_by": self.env.uid,
                "resolved_at": fields.Datetime.now(),
            }
        )
        return {"type": "ir.actions.act_window_close"}

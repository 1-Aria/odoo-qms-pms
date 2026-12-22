# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare


class IeRepairPartial(models.TransientModel):
    _name = "ie.repair.partial"
    _description = "Partly Passed Repair"

    repair_id = fields.Many2one(
        comodel_name="ie.repair", required=True, readonly=True, ondelete="cascade"
    )
    repair_qty = fields.Float(related="repair_id.qty", string="Repaired Pieces")
    qty_passed = fields.Float(
        string="Passed Pieces", digits="Product Unit of Measure", required=True
    )

    def action_confirm(self):
        self.ensure_one()
        repair = self.repair_id
        if (
            float_compare(self.qty_passed, 0, precision_digits=4) <= 0
            or float_compare(self.qty_passed, repair.qty, precision_digits=4) >= 0
        ):
            raise UserError(
                self.env._(
                    "Enter fewer pieces than the repair's %(qty)s, and more than 0; otherwise use "
                    "Pass or Fail.",
                    qty=f"{repair.qty:g}",
                )
            )
        repair._ie_pass_partly(self.qty_passed)
        return {"type": "ir.actions.act_window_close"}

# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models

from ..models.ie_defect_attribution import NOT_CLOSING_CODES


class IeDefectClose(models.TransientModel):
    _name = "ie.defect.close"
    _description = "Close Defects without Repair"

    attribution_ids = fields.Many2many(
        comodel_name="ie.defect.attribution", string="Defects", required=True, readonly=True
    )
    disposition_id = fields.Many2one(
        comodel_name="qms.disposition",
        string="Usage Decision",
        required=True,
        domain=[("code", "not in", NOT_CLOSING_CODES)],
    )

    def action_confirm(self):
        self.ensure_one()
        self.attribution_ids._ie_close(self.disposition_id)
        return {"type": "ir.actions.act_window_close"}

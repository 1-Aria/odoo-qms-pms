# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class MrpRoutingWorkcenter(models.Model):
    _inherit = "mrp.routing.workcenter"

    ie_method_id = fields.Many2one(
        comodel_name="ie.method",
        string="IE Method",
        ondelete="restrict",
        index="btree_not_null",
    )
    ie_family_id = fields.Many2one(related="ie_method_id.family_id", string="Family")
    ie_machine_type_id = fields.Many2one(
        related="ie_method_id.machine_type_id", string="Machine Type"
    )
    ie_sam = fields.Float(related="ie_method_id.sam", string="Current SAM")

    @api.onchange("ie_method_id")
    def _onchange_ie_method_id(self):
        method = self.ie_method_id
        if not method:
            return
        if not self.name:
            self.name = method.name
        if method.sam > 0:
            self.time_mode = "manual"
            self.time_cycle_manual = method.sam

    @api.model_create_multi
    def create(self, vals_list):
        Method = self.env["ie.method"]
        for vals in vals_list:
            if vals.get("ie_method_id") and not vals.get("name"):
                vals["name"] = Method.browse(vals["ie_method_id"]).name
        operations = super().create(vals_list)
        operations.ie_method_id._ie_refresh_operation_times()
        return operations

    def write(self, vals):
        res = super().write(vals)
        if "ie_method_id" in vals:
            self.ie_method_id._ie_refresh_operation_times()
            credits = (
                self.env["mes.credit"]
                .sudo()
                .with_context(active_test=False)
                .search([("operation_id", "in", self.ids), ("ie_period_id.state", "=", "open")])
            )
            credits.filtered(lambda credit: not credit.ie_to_enrich).write({"ie_to_enrich": True})
        return res

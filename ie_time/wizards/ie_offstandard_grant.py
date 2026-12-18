# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class IeOffstandardGrant(models.TransientModel):
    _name = "ie.offstandard.grant"
    _description = "Request Off-Standard Time"

    employee_ids = fields.Many2many(comodel_name="hr.employee", string="Workers", required=True)
    date = fields.Date(required=True, default=lambda self: self.env.company._ie_today())
    code_id = fields.Many2one(comodel_name="ie.offstandard.code", string="Code", required=True)
    minutes = fields.Float(required=True, digits=(16, 4))
    note = fields.Text()
    is_approver = fields.Boolean(
        compute="_compute_is_approver", help="Technical: shows Request and Approve to approvers."
    )

    def _compute_is_approver(self):
        approver = self.env["ie.offstandard"]._ie_is_approver()
        for wizard in self:
            wizard.is_approver = approver

    def _ie_create(self):
        """One request per worker, in one call: a refused one refuses them all."""
        self.ensure_one()
        return self.env["ie.offstandard"].create(
            [
                {
                    "employee_id": employee.id,
                    "date": self.date,
                    "code_id": self.code_id.id,
                    "minutes": self.minutes,
                    "note": self.note,
                }
                for employee in self.employee_ids
            ]
        )

    def _ie_list(self, grants):
        action = self.env["ir.actions.act_window"]._for_xml_id("ie_time.action_ie_offstandard")
        action["domain"] = [("id", "in", grants.ids)]
        return action

    def action_confirm(self):
        return self._ie_list(self._ie_create())

    def action_confirm_approve(self):
        grants = self._ie_create()
        grants.action_ie_approve()
        return self._ie_list(grants)

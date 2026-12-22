# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError


class IeRepairRecord(models.TransientModel):
    """A repair credited by hand from a defect, by quality control (D19)."""

    _name = "ie.repair.record"
    _description = "Record Repair"

    attribution_id = fields.Many2one(
        comodel_name="ie.defect.attribution", string="Defect", required=True, readonly=True
    )
    company_id = fields.Many2one(related="attribution_id.company_id")
    badge = fields.Char(store=False, help="Scan the repairer's badge: it fills the worker.")
    employee_id = fields.Many2one(
        comodel_name="hr.employee",
        string="Repaired By",
        required=True,
        domain="[('company_id', '=', company_id)]",
    )
    note = fields.Char(help="What was redone.")

    @api.model
    def _ie_parse_badge(self, badge, company):
        employee = (
            self.env["hr.employee"]
            .sudo()
            .search([("barcode", "=", badge.strip()), ("company_id", "=", company.id)], limit=1)
        )
        if not employee:
            raise UserError(self.env._("Unknown badge %(badge)s.", badge=badge))
        return employee

    @api.onchange("badge")
    def _onchange_badge(self):
        if not self.badge:
            return None
        badge, self.badge = self.badge, False
        try:
            employee = self._ie_parse_badge(badge, self.attribution_id.sudo().company_id)
        except UserError as error:
            return {"warning": {"title": self.env._("Badge"), "message": str(error)}}
        self.employee_id = employee.id
        return None

    def _ie_record(self):
        self.ensure_one()
        if not self.env["ie.repair"]._ie_is_qc():
            raise AccessError(self.env._("Only quality control users can record a repair by hand."))
        attribution = self.attribution_id.sudo()
        if not attribution.operation_id:
            raise UserError(self.env._("This defect names no operation, so there is no repair to credit."))
        return (
            self.env["mes.credit"]
            .sudo()
            ._mes_set_repair(
                attribution.bundle_id,
                attribution.operation_id,
                self.employee_id,
                self.note or self.env._("Recorded by quality control"),
            )
        )

    def action_record(self):
        self._ie_record()
        return {"type": "ir.actions.act_window_close"}

    def action_record_pass(self):
        credit = self._ie_record()
        self.env["ie.repair"].browse(credit.ie_repair_ids.ids)._ie_decide("pass")
        return {"type": "ir.actions.act_window_close"}

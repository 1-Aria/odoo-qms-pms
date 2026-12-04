# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    attendance_normalize_in_before = fields.Integer(
        related="company_id.attendance_normalize_in_before", readonly=False
    )
    attendance_normalize_in_after = fields.Integer(
        related="company_id.attendance_normalize_in_after", readonly=False
    )
    attendance_normalize_out_before = fields.Integer(
        related="company_id.attendance_normalize_out_before", readonly=False
    )
    attendance_normalize_out_after = fields.Integer(
        related="company_id.attendance_normalize_out_after", readonly=False
    )

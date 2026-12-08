# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    attendance_correction_control = fields.Boolean(
        related="company_id.attendance_correction_control", readonly=False
    )

# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    attendance_correction_control = fields.Boolean(
        string="Control Attendance Corrections",
        default=False,
        help="Mark attendances added or changed by hand, require a correction reason for them, "
        "and let only attendance administrators delete attendances.",
    )

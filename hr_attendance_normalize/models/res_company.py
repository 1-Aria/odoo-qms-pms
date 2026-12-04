# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    attendance_normalize_in_before = fields.Integer(
        string="Early Check-In Window",
        default=0,
        help="Minutes. A check-in up to this long before the start of the shift it begins "
        "is moved to that start. 0: off; 1440: any earlier check-in that day.",
    )
    attendance_normalize_in_after = fields.Integer(
        string="Late Check-In Window",
        default=0,
        help="Minutes. A check-in up to this long after the start of the shift it falls in "
        "is moved to that start. 0: off.",
    )
    attendance_normalize_out_before = fields.Integer(
        string="Early Check-Out Window",
        default=0,
        help="Minutes. A check-out up to this long before the end of the shift it falls in "
        "is moved to that end. 0: off.",
    )
    attendance_normalize_out_after = fields.Integer(
        string="Late Check-Out Window",
        default=0,
        help="Minutes. A check-out up to this long after the end of the shift it ends is "
        "moved to that end; a later one is kept, overtime included. 0: off; 1440: any "
        "later check-out that day.",
    )

    _sql_constraints = [
        (
            "attendance_normalize_windows_positive",
            "CHECK(attendance_normalize_in_before >= 0 AND attendance_normalize_in_after >= 0 "
            "AND attendance_normalize_out_before >= 0 AND attendance_normalize_out_after >= 0)",
            "Attendance normalization windows cannot be negative.",
        ),
    ]

# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models
from odoo.exceptions import UserError


class IePeriod(models.Model):
    _inherit = "ie.period"

    attendance_through = fields.Date(
        string="Attendance Complete Through",
        help="The last date whose attendance is complete. Days after it read the calendar's expected "
        "minutes. The period closes only once this reaches its last day.",
    )

    def write(self, vals):
        if "attendance_through" in vals and any(period.state != "open" for period in self):
            raise UserError(
                self.env._("The completeness date can only change while the period is open.")
            )
        return super().write(vals)

    def _ie_close_checks(self):
        errors = super()._ie_close_checks()
        if not self.attendance_through or self.attendance_through < self.date_to:
            errors.append(self.env._("Attendance is not complete through the period's last day."))
        waiting = self.env["ie.offstandard"].sudo().search_count(
            [("period_id", "=", self.id), ("state", "=", "requested")]
        )
        if waiting:
            errors.append(
                self.env._(
                    "Grant requests dated in the period are waiting for approval: %(count)s.",
                    count=waiting,
                )
            )
        return errors

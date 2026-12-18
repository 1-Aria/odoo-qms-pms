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
        changed = "attendance_through" in vals and self.filtered(
            lambda period: period.attendance_through != fields.Date.to_date(vals["attendance_through"])
        )
        if "attendance_through" in vals and any(period.state != "open" for period in self):
            raise UserError(
                self.env._("The completeness date can only change while the period is open.")
            )
        res = super().write(vals)
        if changed:
            self._ie_trigger_rebuild()
        return res

    def _ie_trigger_rebuild(self):
        """Run the worker-day rebuild now, in the background (D9)."""
        self.env.ref("ie_time.ir_cron_ie_worker_days").sudo()._trigger()

    def action_ie_recompute(self):
        """Rebuild the open periods' bundle minutes and worker-days in the background (D9)."""
        self.check_access("write")
        if any(period.state != "open" for period in self):
            raise UserError(self.env._("Only open periods are recomputed."))
        self._ie_trigger_rebuild()
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "info",
                "message": self.env._(
                    "The worker-days are being rebuilt in the background. Reload in a few minutes."
                ),
                "sticky": False,
            },
        }

    def _ie_close_steps(self):
        """After enrichment and runs (ie_base): the closing period's bundle minutes and worker-days.

        Without isolation: a worker that fails raises, so the close rolls back and the period reopens.
        """
        super()._ie_close_steps()
        self.env["ie.worker.day"]._ie_rebuild(periods=self)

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

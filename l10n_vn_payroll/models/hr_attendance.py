# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import pytz

from odoo import api, fields, models
from odoo.exceptions import UserError


class HrAttendance(models.Model):
    """Closed attendance is locked where the company controls corrections (D121)."""

    _inherit = "hr.attendance"

    @api.model
    def _l10n_vn_attendance_closed_period(self, employee, check_in):
        """The closed period of ``employee``'s company holding the local date of ``check_in``."""
        Period = self.env["l10n_vn.payroll.period"].sudo()
        employee = employee.sudo()
        if not employee or not check_in:
            return Period
        moment = pytz.utc.localize(fields.Datetime.to_datetime(check_in))
        day = moment.astimezone(pytz.timezone(employee._get_tz())).date()
        return Period.search(
            [
                ("company_id", "=", employee.company_id.id),
                ("date_from", "<=", day),
                ("date_to", ">=", day),
                ("attendance_closed", "=", True),
            ],
            limit=1,
        )

    def _l10n_vn_attendance_refuse_closed(self, period):
        raise UserError(
            self.env._(
                "Attendance of %(period)s is closed: a payroll manager reopens it first.",
                period=period.name,
            )
        )

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.su:
            Employee = self.env["hr.employee"].sudo()
            for vals in vals_list:
                employee = Employee.browse(vals.get("employee_id"))
                if employee.company_id.attendance_correction_control:
                    period = self._l10n_vn_attendance_closed_period(employee, vals.get("check_in"))
                    if period:
                        self._l10n_vn_attendance_refuse_closed(period)
        return super().create(vals_list)

    def write(self, vals):
        if not self.env.su:
            Employee = self.env["hr.employee"].sudo()
            for attendance in self._correction_controlled()._correction_hand_changed(vals):
                employee = attendance.sudo().employee_id
                new_employee = (
                    Employee.browse(vals["employee_id"]) if "employee_id" in vals else employee
                )
                new_check_in = vals["check_in"] if "check_in" in vals else attendance.check_in
                for who, when in ((employee, attendance.check_in), (new_employee, new_check_in)):
                    period = self._l10n_vn_attendance_closed_period(who, when)
                    if period:
                        self._l10n_vn_attendance_refuse_closed(period)
        return super().write(vals)

    def unlink(self):
        if not self.env.su:
            for attendance in self._correction_controlled():
                period = self._l10n_vn_attendance_closed_period(
                    attendance.sudo().employee_id, attendance.check_in
                )
                if period:
                    self._l10n_vn_attendance_refuse_closed(period)
        return super().unlink()

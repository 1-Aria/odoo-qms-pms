# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError

# modes set by the kiosk, the systray and Odoo's own jobs
# (hr_attendance/models/hr_attendance.py:58-75)
MACHINE_IN = ("kiosk", "systray", "technical")
MACHINE_OUT = ("kiosk", "systray", "technical", "auto_check_out")
# the fields whose change is a change of the attendance (D16)
WATCHED = ("employee_id", "check_in", "check_out")
# context key under which the module writes the mark itself (D17)
MARK = "attendance_correction_mark"


class HrAttendance(models.Model):
    _inherit = "hr.attendance"

    correction_reason = fields.Char(
        help="Why this attendance was added or changed by hand. "
        "Payroll lists corrected days for review.",
    )
    changed_by_hand = fields.Boolean(
        string="Changed by Hand",
        readonly=True,
        copy=False,
        index=True,
        help="Added or changed by a person, not by the import, the kiosk or the systray. "
        "Payroll lists such days for review.",
    )

    # ------------------------------------------------------------------ helpers (D14-D16)
    def _correction_controlled(self):
        """The attendances whose employee's company controls corrections (D14)."""
        return self.filtered(
            lambda attendance: (
                attendance.sudo().employee_id.company_id.attendance_correction_control
            )
        )

    @api.model
    def _correction_hand_created(self, vals):
        """Created by a person: not by the import, the kiosk or the systray (D15)."""
        return not self.env.context.get("import_file") and vals.get("in_mode") not in MACHINE_IN

    def _correction_hand_changed(self, vals):
        """The attendances of ``self`` that ``vals`` changes by hand (D16)."""
        if vals.get("out_mode") in MACHINE_OUT or not any(name in vals for name in WATCHED):
            return self.browse()

        def changed(attendance):
            for name in WATCHED:
                if name not in vals:
                    continue
                if name == "employee_id":
                    if (vals[name] or False) != attendance.employee_id.id:
                        return True
                elif (fields.Datetime.to_datetime(vals[name]) or False) != (
                    attendance[name] or False
                ):
                    return True
            return False

        return self.filtered(changed)

    def _correction_reason_error(self):
        return UserError(
            self.env._("Enter a Correction Reason: this attendance is added or changed by hand.")
        )

    # ------------------------------------------------------------------ ORM (D17-D19)
    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [dict(vals) for vals in vals_list]
        Employee = self.env["hr.employee"].sudo()
        default_employee = None
        for vals in vals_list:
            if not self.env.context.get(MARK):
                vals.pop("changed_by_hand", None)
            employee_id = vals.get("employee_id")
            if not employee_id:
                if default_employee is None:
                    default_employee = self.default_get(["employee_id"]).get("employee_id")
                employee_id = default_employee
            controlled = Employee.browse(employee_id).company_id.attendance_correction_control
            if controlled and self._correction_hand_created(vals):
                if not vals.get("correction_reason"):
                    raise self._correction_reason_error()
                vals["changed_by_hand"] = True
        return super().create(vals_list)

    def write(self, vals):
        if not self.env.context.get(MARK) and "changed_by_hand" in vals:
            vals = {key: value for key, value in vals.items() if key != "changed_by_hand"}
            if not vals:
                return True
        controlled = self._correction_controlled()
        if (
            "correction_reason" in vals
            and not vals["correction_reason"]
            and controlled.filtered("changed_by_hand")
        ):
            raise self._correction_reason_error()
        hand = controlled._correction_hand_changed(vals)
        if hand:
            if "correction_reason" in vals:
                missing = not vals["correction_reason"]
            else:
                missing = any(not attendance.correction_reason for attendance in hand)
            if missing:
                raise self._correction_reason_error()
        result = super().write(vals)
        if hand:
            hand.with_context(**{MARK: True}).write({"changed_by_hand": True})
        return result

    def unlink(self):
        if (
            not self.env.su
            and not self.env.user.has_group("hr_attendance.group_hr_attendance_manager")
            and self._correction_controlled()
        ):
            raise AccessError(
                self.env._(
                    "Only attendance administrators delete attendances: "
                    "correct the attendance instead."
                )
            )
        return super().unlink()

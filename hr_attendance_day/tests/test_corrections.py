# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged

from .common import MON, SAT, TUE, AttendanceDayCase, utc


@tagged("post_install", "-at_install")
class TestCorrections(AttendanceDayCase):
    """Controlled corrections (step 4, D14-D19)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company.attendance_correction_control = True
        cls.officer = cls._user(
            "attendance_day_officer", "hr_attendance.group_hr_attendance_officer"
        )
        cls.administrator = cls._user(
            "attendance_day_administrator", "hr_attendance.group_hr_attendance_manager"
        )

    @classmethod
    def _user(cls, login, group):
        return cls.env["res.users"].create(
            {
                "name": login,
                "login": login,
                "company_id": cls.company.id,
                "company_ids": [(6, 0, [cls.company.id])],
                "groups_id": [(6, 0, [cls.env.ref("base.group_user").id, cls.env.ref(group).id])],
            }
        )

    def _as(self, user):
        return self.env(
            user=user, context=dict(self.env.context, allowed_company_ids=[self.company.id])
        )

    def _by_hand(self, employee, day, start, end, **vals):
        """An attendance created as the form creates it: no import, no kiosk."""
        return self.env["hr.attendance"].create(
            {
                "employee_id": employee.id,
                "check_in": utc(day, start),
                "check_out": utc(day, end),
                **vals,
            }
        )

    # ------------------------------------------------------------------ the switch (D14)
    def test_off_by_default(self):
        self.company.attendance_correction_control = False
        attendance = self._by_hand(self.employee, MON, 7.5, 17)
        self.assertFalse(attendance.changed_by_hand)
        attendance.check_out = utc(MON, 18)
        self.assertFalse(attendance.changed_by_hand)

    # ------------------------------------------------------------------ what is by hand (D15, D16)
    def test_import_not_marked(self):
        attendance = self._scan(self.employee, MON, 7.5, 17)
        self.assertFalse(attendance.changed_by_hand)
        self.assertFalse(attendance.correction_reason)

    def test_kiosk_not_marked(self):
        employee = self._hire(self.day_calendar)
        employee._attendance_action_change({"mode": "kiosk"})
        employee._attendance_action_change({"mode": "kiosk"})
        attendance = self.env["hr.attendance"].search([("employee_id", "=", employee.id)])
        self.assertEqual(len(attendance), 1)
        self.assertEqual((attendance.in_mode, attendance.out_mode), ("kiosk", "kiosk"))
        self.assertTrue(attendance.check_out)
        self.assertFalse(attendance.changed_by_hand)

    def test_hand_create_needs_reason(self):
        with self.assertRaises(UserError):
            self._by_hand(self.employee, MON, 7.5, 17)
        attendance = self._by_hand(
            self.employee, MON, 7.5, 17, correction_reason="Forgot check-in"
        )
        self.assertTrue(attendance.changed_by_hand)
        day = self._day(self.employee, MON)
        self.assertTrue(day["corrected"])
        self.assertEqual(day["correction_reasons"], ["Forgot check-in"])

    def test_edit_needs_reason(self):
        attendance = self._scan(self.employee, MON, 7.5, 17)
        with self.assertRaises(UserError):
            attendance.write({"check_out": utc(MON, 18)})
        self.assertFalse(attendance.changed_by_hand)
        attendance.write({"check_out": utc(MON, 18), "correction_reason": "Power cut"})
        self.assertTrue(attendance.changed_by_hand)
        self.assertTrue(self._day(self.employee, MON)["corrected"])

    def test_open_closed_by_hand(self):
        attendance = self._scan(self.employee, SAT, 7.5)
        with self.assertRaises(UserError):
            attendance.write({"check_out": utc(SAT, 17)})
        attendance.write({"check_out": utc(SAT, 17), "correction_reason": "Forgot check-out"})
        self.assertTrue(attendance.changed_by_hand)

    def test_no_change_not_marked(self):
        attendance = self._scan(self.employee, MON, 7.5, 17)
        attendance.write({"check_in": utc(MON, 7.5)})
        attendance.write({"correction_reason": "Checked with the line leader"})
        self.assertFalse(attendance.changed_by_hand)

    def test_employee_change_marked(self):
        other = self._hire(self.day_calendar)
        attendance = self._scan(self.employee, TUE, 7.5, 17)
        with self.assertRaises(UserError):
            attendance.write({"employee_id": other.id})
        attendance.write({"employee_id": other.id, "correction_reason": "Scanned the wrong card"})
        self.assertTrue(attendance.changed_by_hand)

    # ------------------------------------------------------------------ the mark (D13, D17, D18)
    def test_mark_kept(self):
        attendance = self._by_hand(self.employee, MON, 7.5, 17, correction_reason="Off-site work")
        attendance.write({"changed_by_hand": False})
        self.assertTrue(attendance.changed_by_hand)
        scan = self.env["hr.attendance"].with_context(import_file=True).create(
            {
                "employee_id": self.employee.id,
                "check_in": utc(TUE, 7.5),
                "check_out": utc(TUE, 17),
                "changed_by_hand": True,
            }
        )
        self.assertFalse(scan.changed_by_hand)
        with self.assertRaises(UserError):
            attendance.write({"correction_reason": False})

    def test_mark_alone_flags_day(self):
        attendance = self._by_hand(self.employee, MON, 7.5, 17, correction_reason="Off-site work")
        self.company.attendance_correction_control = False
        attendance.write({"correction_reason": False})
        day = self._day(self.employee, MON)
        self.assertTrue(day["corrected"])
        self.assertEqual(day["correction_reasons"], [])

    # ------------------------------------------------------------------ deleting (D19)
    def test_delete_restricted(self):
        employee = self._hire(self.day_calendar)
        employee.attendance_manager_id = self.officer
        first = self._scan(employee, MON, 7.5, 17)
        second = self._scan(employee, TUE, 7.5, 17)
        officer_first = first.with_env(self._as(self.officer))
        # positive control: the officer may correct this employee's attendance
        officer_first.write({"check_out": utc(MON, 17.5), "correction_reason": "Power cut"})
        with self.assertRaises(AccessError):
            officer_first.unlink()
        second.with_env(self._as(self.administrator)).unlink()
        self.assertFalse(second.exists())
        self.assertTrue(first.exists())

# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import D
from .input_common import InputCase


@tagged("post_install", "-at_install")
class TestAttendanceLock(InputCase):
    """Closed attendance is locked where the company controls corrections (step 16, D121)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company.attendance_correction_control = True
        cls.clerk = cls._user(
            "test.l10n_vn_payroll.attendance_admin", ["hr_attendance.group_hr_attendance_manager"]
        )
        cls.manager = cls._user(
            "test.l10n_vn_payroll.lock_manager", ["payroll.group_payroll_manager"]
        )

    def setUp(self):
        super().setUp()
        self._attend_month()
        self.period.action_build()
        self.period.action_close_attendance()
        self.Attendance = self._as(self.clerk)["hr.attendance"]

    def _on(self, day):
        return self.Attendance.search(
            [
                ("employee_id", "=", self.employee.id),
                ("check_in", ">=", self._utc(day, "00:00")),
                ("check_in", "<=", self._utc(day, "23:59")),
            ]
        )

    def _new(self, day, start="07:00", end="11:00"):
        return self.Attendance.create(
            {
                "employee_id": self.employee.id,
                "check_in": self._utc(day, start),
                "check_out": self._utc(day, end),
                "correction_reason": "Off-site work",
            }
        )

    def _later(self, day):
        """A check-out an hour later, with a reason."""
        return {"check_out": self._utc(day, "17:00"), "correction_reason": "Late scan"}

    def _assert_closed(self, caught):
        self.assertIn(self.period.name, str(caught.exception))

    def test_closed_period_locked(self):
        monday = self._on(D(2026, 10, 5))
        self.assertEqual(len(monday), 1)
        with self.assertRaises(UserError) as caught:
            monday.write(self._later(D(2026, 10, 5)))
        self._assert_closed(caught)
        with self.assertRaises(UserError) as caught:
            self._new(D(2026, 10, 4))  # a Sunday, no scan
        self._assert_closed(caught)
        with self.assertRaises(UserError) as caught:
            monday.unlink()
        self._assert_closed(caught)
        # positive control: November is not closed
        november = self._new(D(2026, 11, 2))
        self.assertTrue(november.changed_by_hand)

    def test_moved_into_closed_period(self):
        november = self._new(D(2026, 11, 2))
        with self.assertRaises(UserError) as caught:
            november.write(
                {
                    "check_in": self._utc(D(2026, 10, 4), "07:00"),
                    "check_out": self._utc(D(2026, 10, 4), "11:00"),
                }
            )
        self._assert_closed(caught)

    def test_reopen_unlocks(self):
        self.period.with_env(self._as(self.manager)).action_reopen_attendance()
        monday = self._on(D(2026, 10, 5))
        monday.write(self._later(D(2026, 10, 5)))
        self.assertTrue(monday.changed_by_hand)

    def test_control_off(self):
        self.company.attendance_correction_control = False
        monday = self._on(D(2026, 10, 5))
        monday.write({"check_out": self._utc(D(2026, 10, 5), "17:00")})
        self.assertFalse(monday.changed_by_hand)

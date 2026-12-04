# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from datetime import date, datetime, time, timedelta

import pytz

from odoo import Command
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

TZ_NAME = "Asia/Ho_Chi_Minh"
TZ = pytz.timezone(TZ_NAME)
MONDAY = date(2026, 11, 2)
TUESDAY = MONDAY + timedelta(days=1)
WEDNESDAY = MONDAY + timedelta(days=2)
THURSDAY = MONDAY + timedelta(days=3)
SUNDAY = MONDAY + timedelta(days=6)


def utc(day, hhmm):
    """Naive UTC datetime of a local time (Asia/Ho_Chi_Minh) on a day."""
    hour, minute = (int(part) for part in hhmm.split(":"))
    local = TZ.localize(datetime.combine(day, time(hour, minute)))
    return local.astimezone(pytz.utc).replace(tzinfo=None)


def line(name, dayofweek, hour_from, hour_to, period):
    return Command.create(
        {
            "name": name,
            "dayofweek": str(dayofweek),
            "hour_from": hour_from,
            "hour_to": hour_to,
            "day_period": period,
        }
    )


# post_install: the fixtures create hr.employee, which payroll and other modules extend.
@tagged("post_install", "-at_install")
class TestNormalize(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # A company of its own: changing an existing company's overtime tolerances
        # recomputes all its overtime.
        cls.company = cls.env["res.company"].create(
            {
                "name": "Normalize Test Co",
                "overtime_company_threshold": 48,
                "overtime_employee_threshold": 5,
            }
        )
        cls.env.user.write({"company_ids": [Command.link(cls.company.id)]})
        cls.env = cls.env(
            context=dict(
                cls.env.context,
                allowed_company_ids=[cls.company.id, *cls.env.user.company_ids.ids],
            )
        )
        Calendar = cls.env["resource.calendar"]
        cls.day_calendar = Calendar.create(
            {
                "name": "Day 7:30",
                "tz": TZ_NAME,
                "company_id": cls.company.id,
                "attendance_ids": [
                    item
                    for day in range(6)
                    for item in (
                        line("Morning", day, 7.5, 11.5, "morning"),
                        line("Lunch", day, 11.5, 13.0, "lunch"),
                        line("Afternoon", day, 13.0, 17.0, "afternoon"),
                    )
                ],
            }
        )
        cls.shift_calendar = Calendar.create(
            {
                "name": "Two shifts",
                "tz": TZ_NAME,
                "company_id": cls.company.id,
                "attendance_ids": [
                    item
                    for day in range(6)
                    for item in (
                        line("Early shift", day, 6.0, 14.0, "morning"),
                        line("Late shift", day, 14.0, 22.0, "afternoon"),
                    )
                ],
            }
        )
        Employee = cls.env["hr.employee"]
        cls.day_worker = Employee.create(
            {
                "name": "Day worker",
                "company_id": cls.company.id,
                "resource_calendar_id": cls.day_calendar.id,
                "tz": TZ_NAME,
            }
        )
        cls.shift_worker = Employee.create(
            {
                "name": "Shift worker",
                "company_id": cls.company.id,
                "resource_calendar_id": cls.shift_calendar.id,
                "tz": TZ_NAME,
            }
        )

    def _windows(self, in_before=0, in_after=0, out_before=0, out_after=0):
        self.company.write(
            {
                "attendance_normalize_in_before": in_before,
                "attendance_normalize_in_after": in_after,
                "attendance_normalize_out_before": out_before,
                "attendance_normalize_out_after": out_after,
            }
        )

    def _attend(self, employee, day, check_in, check_out=None, out_day=None):
        vals = {"employee_id": employee.id, "check_in": utc(day, check_in)}
        if check_out:
            vals["check_out"] = utc(out_day or day, check_out)
        return self.env["hr.attendance"].create(vals)

    def test_off_by_default(self):
        attendance = self._attend(self.day_worker, MONDAY, "07:05", "17:00")
        self.assertEqual(attendance.check_in, utc(MONDAY, "07:05"))
        self.assertFalse(attendance.check_in_original)

    def test_early_check_in(self):
        self._windows(in_before=1440)
        attendance = self._attend(self.day_worker, MONDAY, "07:05", "17:00")
        self.assertEqual(attendance.check_in, utc(MONDAY, "07:30"))
        self.assertEqual(attendance.check_in_original, utc(MONDAY, "07:05"))
        self.assertFalse(attendance.check_out_original)

    def test_early_window_limit(self):
        self._windows(in_before=20)
        kept = self._attend(self.day_worker, MONDAY, "07:05", "17:00")
        moved = self._attend(self.day_worker, TUESDAY, "07:15", "17:00")
        self.assertEqual(kept.check_in, utc(MONDAY, "07:05"))
        self.assertEqual(moved.check_in, utc(TUESDAY, "07:30"))

    def test_late_grace(self):
        self._windows(in_after=5)
        moved = self._attend(self.day_worker, MONDAY, "07:33", "17:00")
        kept = self._attend(self.day_worker, TUESDAY, "07:40", "17:00")
        self.assertEqual(moved.check_in, utc(MONDAY, "07:30"))
        self.assertEqual(kept.check_in, utc(TUESDAY, "07:40"))

    def test_after_lunch(self):
        self._windows(in_before=1440)
        back = self._attend(self.day_worker, MONDAY, "12:50", "17:00")
        # In the lunch gap: early for the afternoon shift (D15); the lunch line is not a shift
        gap = self._attend(self.day_worker, TUESDAY, "11:40", "17:00")
        # Inside the morning shift: a late morning start, not an early afternoon (D15)
        morning = self._attend(self.day_worker, WEDNESDAY, "11:20", "17:00")
        self.assertEqual(back.check_in, utc(MONDAY, "13:00"))
        self.assertEqual(gap.check_in, utc(TUESDAY, "13:00"))
        self.assertEqual(morning.check_in, utc(WEDNESDAY, "11:20"))

    def test_second_shift(self):
        self._windows(in_before=1440)
        late = self._attend(self.shift_worker, MONDAY, "13:30", "22:00")
        early = self._attend(self.shift_worker, TUESDAY, "05:40", "14:00")
        # The lines, not Odoo's merged 06:00-22:00 interval (D3)
        self.assertEqual(late.check_in, utc(MONDAY, "14:00"))
        self.assertEqual(early.check_in, utc(TUESDAY, "06:00"))

    def test_check_out_windows(self):
        self._windows(out_before=10, out_after=48)
        late = self._attend(self.day_worker, MONDAY, "07:30", "17:30")
        overtime = self._attend(self.day_worker, TUESDAY, "07:30", "17:50")
        early = self._attend(self.day_worker, WEDNESDAY, "07:30", "16:55")
        left = self._attend(self.day_worker, THURSDAY, "07:30", "16:40")
        self.assertEqual(late.check_out, utc(MONDAY, "17:00"))
        self.assertEqual(late.check_out_original, utc(MONDAY, "17:30"))
        self.assertEqual(overtime.check_out, utc(TUESDAY, "17:50"))
        self.assertEqual(early.check_out, utc(WEDNESDAY, "17:00"))
        self.assertEqual(left.check_out, utc(THURSDAY, "16:40"))

    def test_no_inversion(self):
        self._windows(in_before=1440)
        attendance = self._attend(self.day_worker, MONDAY, "06:00", "07:00")
        self.assertEqual(attendance.check_in, utc(MONDAY, "06:00"))
        self.assertEqual(attendance.check_out, utc(MONDAY, "07:00"))
        self.assertFalse(attendance.check_in_original)

    def test_rest_day_and_holiday(self):
        self._windows(in_before=1440)
        self.env["resource.calendar.leaves"].create(
            {
                "name": "Public holiday",
                "company_id": self.company.id,
                "calendar_id": False,
                "date_from": utc(TUESDAY, "00:00"),
                "date_to": utc(TUESDAY, "23:59"),
            }
        )
        sunday = self._attend(self.day_worker, SUNDAY, "07:05", "17:00")
        holiday = self._attend(self.day_worker, TUESDAY, "07:05", "17:00")
        self.assertEqual(sunday.check_in, utc(SUNDAY, "07:05"))
        self.assertEqual(holiday.check_in, utc(TUESDAY, "07:05"))

    def test_flexible_calendar(self):
        self._windows(in_before=1440)
        flexible = self.env["resource.calendar"].create(
            {
                "name": "Flexible",
                "tz": TZ_NAME,
                "company_id": self.company.id,
                "flexible_hours": True,
                "hours_per_day": 8,
                "full_time_required_hours": 48,
            }
        )
        employee = self.env["hr.employee"].create(
            {
                "name": "Flexible worker",
                "company_id": self.company.id,
                "resource_calendar_id": flexible.id,
                "tz": TZ_NAME,
            }
        )
        attendance = self._attend(employee, MONDAY, "07:05", "17:00")
        self.assertEqual(attendance.check_in, utc(MONDAY, "07:05"))

    def test_kiosk_check_out(self):
        self._windows(in_before=1440, out_after=48)
        attendance = self._attend(self.day_worker, MONDAY, "07:30")
        attendance.write({"check_out": utc(MONDAY, "17:20")})
        self.assertEqual(attendance.check_out, utc(MONDAY, "17:00"))
        self.assertEqual(attendance.check_out_original, utc(MONDAY, "17:20"))
        # A check-out already set is a correction: kept (D16)
        attendance.write({"check_out": utc(MONDAY, "17:25")})
        self.assertEqual(attendance.check_out, utc(MONDAY, "17:25"))
        self.assertEqual(attendance.check_out_original, utc(MONDAY, "17:20"))
        # The check-in waits while open, then is normalized with the check-out (D16)
        early = self._attend(self.day_worker, TUESDAY, "07:05")
        self.assertEqual(early.check_in, utc(TUESDAY, "07:05"))
        early.write({"check_out": utc(TUESDAY, "17:00")})
        self.assertEqual(early.check_in, utc(TUESDAY, "07:30"))
        self.assertEqual(early.check_in_original, utc(TUESDAY, "07:05"))
        self.assertEqual(early.check_out, utc(TUESDAY, "17:00"))
        self.assertFalse(early.check_out_original)

    def test_hand_edit_kept(self):
        self._windows(in_before=1440)
        attendance = self._attend(self.day_worker, MONDAY, "07:30", "17:00")
        attendance.write({"check_in": utc(MONDAY, "07:05")})
        self.assertEqual(attendance.check_in, utc(MONDAY, "07:05"))
        self.assertFalse(attendance.check_in_original)

    def test_batch(self):
        self._windows(in_before=1440)
        attendances = self.env["hr.attendance"].create(
            [
                {
                    "employee_id": self.day_worker.id,
                    "check_in": utc(MONDAY, "07:05"),
                    "check_out": utc(MONDAY, "17:00"),
                },
                {
                    "employee_id": self.day_worker.id,
                    "check_in": utc(TUESDAY, "07:10"),
                    "check_out": utc(TUESDAY, "17:00"),
                },
                {
                    "employee_id": self.shift_worker.id,
                    "check_in": utc(MONDAY, "05:40"),
                    "check_out": utc(MONDAY, "14:00"),
                },
                {
                    "employee_id": self.shift_worker.id,
                    "check_in": utc(TUESDAY, "13:30"),
                    "check_out": utc(TUESDAY, "22:00"),
                },
            ]
        )
        self.assertEqual(
            attendances.mapped("check_in"),
            [
                utc(MONDAY, "07:30"),
                utc(TUESDAY, "07:30"),
                utc(MONDAY, "06:00"),
                utc(TUESDAY, "14:00"),
            ],
        )

    def test_skip_context(self):
        self._windows(in_before=1440)
        attendance = (
            self.env["hr.attendance"]
            .with_context(attendance_normalize_skip=True)
            .create(
                {
                    "employee_id": self.day_worker.id,
                    "check_in": utc(MONDAY, "07:05"),
                    "check_out": utc(MONDAY, "17:00"),
                }
            )
        )
        self.assertEqual(attendance.check_in, utc(MONDAY, "07:05"))

    def test_overtime_once(self):
        self._windows(in_before=1440)
        normalized = self._attend(self.day_worker, MONDAY, "06:30", "17:00")
        control = (
            self.env["hr.attendance"]
            .with_context(attendance_normalize_skip=True)
            .create(
                {
                    "employee_id": self.day_worker.id,
                    "check_in": utc(TUESDAY, "06:30"),
                    "check_out": utc(TUESDAY, "17:00"),
                }
            )
        )
        self.assertEqual(normalized.check_in, utc(MONDAY, "07:30"))
        self.assertAlmostEqual(normalized.overtime_hours, 0.0, places=2)
        # The hour before the shift is beyond the 48-minute tolerance: overtime
        self.assertGreater(control.overtime_hours, 0.0)

    def test_contract_calendar(self):
        if "hr.contract" not in self.env:
            self.skipTest("hr_contract is not installed")
        self.env["hr.contract"].create(
            {
                "name": "Normalize test contract",
                "employee_id": self.day_worker.id,
                "company_id": self.company.id,
                "date_start": MONDAY,
                "date_end": TUESDAY,
                "wage": 0,
                "resource_calendar_id": self.shift_calendar.id,
                "state": "close",
            }
        )
        self._windows(in_before=1440)
        under_contract = self._attend(self.day_worker, MONDAY, "05:40", "14:00")
        after_contract = self._attend(self.day_worker, WEDNESDAY, "05:40", "17:00")
        self.assertEqual(under_contract.check_in, utc(MONDAY, "06:00"))
        self.assertEqual(after_contract.check_in, utc(WEDNESDAY, "07:30"))

    def test_late_start_two_shifts(self):
        # The 26 November 2026 case: a late start of the early shift, not an early late shift (D17)
        self._windows(in_before=1440)
        attendance = self._attend(self.shift_worker, MONDAY, "10:36", "14:02")
        self.assertEqual(attendance.check_in, utc(MONDAY, "10:36"))
        self.assertFalse(attendance.check_in_original)

    def test_late_morning_kept(self):
        self._windows(in_before=1440)
        attendance = self._attend(self.day_worker, MONDAY, "10:30", "17:00")
        self.assertEqual(attendance.check_in, utc(MONDAY, "10:30"))

    def test_touching_check_out(self):
        self._windows(out_after=48)
        early_shift = self._attend(self.shift_worker, MONDAY, "06:00", "14:20")
        late_shift = self._attend(self.shift_worker, TUESDAY, "14:00", "22:20")
        self.assertEqual(early_shift.check_out, utc(MONDAY, "14:00"))
        self.assertEqual(early_shift.check_out_original, utc(MONDAY, "14:20"))
        self.assertEqual(late_shift.check_out, utc(TUESDAY, "22:00"))

    def test_open_attendance_waits(self):
        self._windows(in_before=1440)
        attendance = self._attend(self.day_worker, MONDAY, "07:05")
        self.assertEqual(attendance.check_in, utc(MONDAY, "07:05"))
        self.assertFalse(attendance.check_in_original)

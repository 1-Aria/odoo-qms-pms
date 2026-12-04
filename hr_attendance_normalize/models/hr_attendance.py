# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from collections import defaultdict
from datetime import datetime, time, timedelta

import pytz

from odoo import api, fields, models

SKIP = "attendance_normalize_skip"
ZERO = timedelta(0)


class HrAttendance(models.Model):
    _inherit = "hr.attendance"

    check_in_original = fields.Datetime(
        string="Original Check In",
        readonly=True,
        copy=False,
        help="The check-in as recorded, when it was moved to the shift start.",
    )
    check_out_original = fields.Datetime(
        string="Original Check Out",
        readonly=True,
        copy=False,
        help="The check-out as recorded, when it was moved to the shift end.",
    )

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.context.get(SKIP):
            self._normalize_vals_list(vals_list)
        return super().create(vals_list)

    def write(self, vals):
        if self.env.context.get(SKIP) or not vals.get("check_out"):
            return super().write(vals)
        # The write that completes an open attendance (kiosk, systray, closing by hand)
        # normalizes both its ends; a complete attendance is left alone (D16).
        check_out = fields.Datetime.to_datetime(vals["check_out"])
        given_in = fields.Datetime.to_datetime(vals.get("check_in")) or None
        moved = self.browse()
        for attendance in self.filtered(lambda a: not a.check_out and a.employee_id):
            check_in = given_in or attendance.check_in
            new_in, new_out = attendance._normalize_complete(check_in, check_out)
            if (new_in, new_out) == (check_in, check_out):
                continue
            own_vals = dict(vals, check_out=new_out)
            if new_in != check_in:
                own_vals.update(check_in=new_in, check_in_original=check_in)
            if new_out != check_out:
                own_vals["check_out_original"] = check_out
            super(HrAttendance, attendance).write(own_vals)
            moved |= attendance
        rest = self - moved
        if rest:
            return super(HrAttendance, rest).write(vals)
        return True

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @api.model
    def _normalize_windows(self, company):
        """The company's four windows as timedeltas: in before/after, out before/after (D1)."""
        return (
            timedelta(minutes=company.attendance_normalize_in_before),
            timedelta(minutes=company.attendance_normalize_in_after),
            timedelta(minutes=company.attendance_normalize_out_before),
            timedelta(minutes=company.attendance_normalize_out_after),
        )

    @api.model
    def _normalize_tz(self, employee):
        """The employee's time zone, as Odoo's overtime reads the schedule (D6)."""
        return pytz.timezone(employee.tz or employee.resource_calendar_id.tz or "UTC")

    @api.model
    def _normalize_local_day(self, tz, value):
        return pytz.utc.localize(value).astimezone(tz).date()

    @api.model
    def _normalize_utc(self, tz, day, hour):
        """Naive UTC datetime of a calendar hour on a local day; 24.0 is the next midnight."""
        local = datetime.combine(day, time.min) + timedelta(minutes=round(hour * 60))
        return tz.localize(local).astimezone(pytz.utc).replace(tzinfo=None)

    @api.model
    def _normalize_vals_list(self, vals_list):
        """Normalize new complete attendances in place, in one pass for the batch (D11, D16)."""
        Employee = self.env["hr.employee"]
        todo = []
        employee_days = defaultdict(set)
        for vals in vals_list:
            if not vals.get("check_in") or not vals.get("check_out"):
                continue  # an open attendance waits for its check-out (D16)
            if vals.get("employee_id"):
                employee = Employee.browse(vals["employee_id"])
            else:
                employee = self._default_employee()
            if not employee:
                continue
            windows = self._normalize_windows(employee.company_id)
            if not any(windows):
                continue
            tz = self._normalize_tz(employee)
            check_in = fields.Datetime.to_datetime(vals["check_in"])
            check_out = fields.Datetime.to_datetime(vals["check_out"])
            days = {self._normalize_local_day(tz, check_in), self._normalize_local_day(tz, check_out)}
            employee_days[employee] |= days
            todo.append((vals, employee, windows, check_in, check_out, days))
        if not todo:
            return
        shifts_by_day = self._normalize_shifts(employee_days)
        for vals, employee, windows, check_in, check_out, days in todo:
            shifts = [s for day in days for s in shifts_by_day.get((employee.id, day), [])]
            new_in, new_out = self._normalize_pair(windows, check_in, check_out, shifts)
            if new_in != check_in:
                vals["check_in"] = new_in
                vals["check_in_original"] = check_in
            if new_out != check_out:
                vals["check_out"] = new_out
                vals["check_out_original"] = check_out

    def _normalize_complete(self, check_in, check_out):
        """Both ends of this attendance as it becomes complete, normalized (D16)."""
        self.ensure_one()
        employee = self.employee_id
        windows = self._normalize_windows(employee.company_id)
        if not any(windows) or not check_in:
            return check_in, check_out
        tz = self._normalize_tz(employee)
        days = {self._normalize_local_day(tz, check_in), self._normalize_local_day(tz, check_out)}
        shifts_by_day = self._normalize_shifts({employee: days})
        shifts = [s for day in days for s in shifts_by_day.get((employee.id, day), [])]
        return self._normalize_pair(windows, check_in, check_out, shifts)

    @api.model
    def _normalize_shifts(self, employee_days):
        """{(employee id, local day): [(start, end)]} in naive UTC, from the calendar lines
        in force that day (D3–D5, D8)."""
        result = {}
        employees_by_day = defaultdict(lambda: self.env["hr.employee"])
        for employee, days in employee_days.items():
            for day in days:
                employees_by_day[day] |= employee
        if not employees_by_day:
            return result
        span_from = datetime.combine(min(employees_by_day) - timedelta(days=1), time.min)
        span_to = datetime.combine(max(employees_by_day) + timedelta(days=2), time.min)
        holidays = (
            self.env["resource.calendar.leaves"]
            .sudo()
            .search(
                [
                    ("resource_id", "=", False),
                    ("date_from", "<", span_to),
                    ("date_to", ">", span_from),
                ]
            )
        )
        CalendarLine = self.env["resource.calendar.attendance"]
        for day, employees in employees_by_day.items():
            calendars = employees._get_calendars(day)
            weekday = str(day.weekday())
            week_type = str(CalendarLine.get_week_type(day))
            for employee in employees:
                shifts = []
                calendar = calendars.get(employee.id)
                if calendar and not calendar.flexible_hours:
                    tz = self._normalize_tz(employee)
                    day_holidays = holidays.filtered(
                        lambda h, c=calendar, e=employee: (
                            not h.calendar_id or h.calendar_id == c
                        )
                        and (not h.company_id or h.company_id == e.company_id)
                    )
                    for line in calendar.attendance_ids:
                        if (
                            line.dayofweek != weekday
                            or line.day_period == "lunch"
                            or line.display_type
                            or (calendar.two_weeks_calendar and line.week_type != week_type)
                            or (line.date_from and line.date_from > day)
                            or (line.date_to and line.date_to < day)
                            or (line.resource_id and line.resource_id != employee.resource_id)
                        ):
                            continue
                        start = self._normalize_utc(tz, day, line.hour_from)
                        end = self._normalize_utc(tz, day, line.hour_to)
                        if any(h.date_from < end and h.date_to > start for h in day_holidays):
                            continue  # a public holiday is not a shift (D8)
                        shifts.append((start, end))
                result[(employee.id, day)] = shifts
        return result

    @api.model
    def _normalize_pair(self, windows, check_in, check_out, shifts):
        """Both ends moved to the start or end of their own shift within the windows (D1, D15)."""
        shifts = sorted(set(shifts))
        new_in, new_out = check_in, check_out
        in_shift = self._normalize_in_shift(check_in, check_out, shifts)
        if in_shift:
            start = in_shift[0]
            if check_in < start and start - check_in <= windows[0]:
                new_in = start
            elif check_in > start and check_in - start <= windows[1]:
                new_in = start
        out_shift = self._normalize_out_shift(check_in, check_out, shifts)
        if out_shift:
            end = out_shift[1]
            if check_out > end and check_out - end <= windows[3]:
                new_out = end
            elif check_out < end and end - check_out <= windows[2]:
                new_out = end
        if new_in >= new_out:
            return check_in, check_out  # never invert an attendance (D9)
        return new_in, new_out

    @api.model
    def _normalize_in_shift(self, check_in, check_out, shifts):
        """The check-in's shift (D15, D17): the one it falls in, else the next one."""
        for index, shift in enumerate(shifts):
            if shift[0] <= check_in < shift[1]:
                following = shifts[index + 1] if index + 1 < len(shifts) else None
                if (
                    following
                    and following[0] == shift[1]
                    and self._normalize_overlap(check_in, check_out, following)
                    > self._normalize_overlap(check_in, check_out, shift)
                ):
                    return following  # touching shifts: the one it covers longer
                return shift
        for shift in shifts:
            if shift[0] > check_in:
                return shift
        return None

    @api.model
    def _normalize_out_shift(self, check_in, check_out, shifts):
        """The check-out's shift (D15, D17): the one it falls in, else the last one before it."""
        for index, shift in enumerate(shifts):
            if shift[0] < check_out <= shift[1]:
                previous = shifts[index - 1] if index > 0 else None
                if (
                    previous
                    and previous[1] == shift[0]
                    and self._normalize_overlap(check_in, check_out, previous)
                    > self._normalize_overlap(check_in, check_out, shift)
                ):
                    return previous  # touching shifts: the one it covers longer
                return shift
        for shift in reversed(shifts):
            if shift[1] < check_out:
                return shift
        return None

    @api.model
    def _normalize_overlap(self, check_in, check_out, shift):
        """How long the attendance overlaps the shift."""
        return max(ZERO, min(check_out, shift[1]) - max(check_in, shift[0]))

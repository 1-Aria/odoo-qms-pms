# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime

import pytz

from odoo import Command

from odoo.addons.ie_base.tests.common import D, IeBaseCommon

TZ = "Asia/Ho_Chi_Minh"


def _lines(days, ranges):
    return [
        Command.create(
            {
                "name": f"{day} {hour_from}",
                "dayofweek": str(day),
                "hour_from": hour_from,
                "hour_to": hour_to,
                "day_period": period,
            }
        )
        for day in days
        for hour_from, hour_to, period in ranges
    ]


class IeTimeCommon(IeBaseCommon):
    """IE time fixtures: an 8-hour calendar with lunch 12:00-13:00, contracts for the workers, two line
    leaders, a grant approver, and a production manager who is not an approver."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.calendar = cls.env["resource.calendar"].create(
            {
                "name": "IE Time Calendar",
                "tz": TZ,
                "company_id": cls.company.id,
                "attendance_ids": _lines(
                    range(6),
                    [(8.0, 12.0, "morning"), (12.0, 13.0, "lunch"), (13.0, 17.0, "afternoon")],
                ),
            }
        )
        for worker in (cls.worker_a, cls.worker_b, cls.worker_x, cls.worker_y, cls.worker_z):
            worker.write({"resource_calendar_id": cls.calendar.id, "tz": TZ})
            cls.env["hr.contract"].create(
                {
                    "name": f"{worker.name} 2026",
                    "employee_id": worker.id,
                    "company_id": cls.company.id,
                    "resource_calendar_id": cls.calendar.id,
                    "date_start": D(2026, 1, 1),
                    "wage": 1,
                    "state": "open",
                }
            )
        cls.ie_leader = cls._user("test.ie.leader", ["ie_base.group_ie_line_leader"])
        cls.ie_leader_2 = cls._user("test.ie.leader2", ["ie_base.group_ie_line_leader"])
        cls.approver = cls._user("test.ie.approver", ["ie_time.group_ie_grant_approver"])
        cls.mrp_manager = cls._user(
            "test.ie.mrpmanager", ["ie_base.group_ie_line_leader", "mrp.group_mrp_manager"]
        )

    def _code(self, code):
        return self.env["ie.offstandard.code"].search([("code", "=", code)])

    def _request(self, worker, date, minutes, code="OS-01", user=None, note=False):
        """A grant requested by ``user`` (a line leader by default), returned in the test's environment."""
        env = self._as(user or self.ie_leader)
        grant = env["ie.offstandard"].create(
            {
                "employee_id": worker.id,
                "date": date,
                "code_id": self._code(code).id,
                "minutes": minutes,
                "note": note,
            }
        )
        return grant.with_env(self.env)

    def _approve(self, grants, user=None):
        self._as(user or self.approver)["ie.offstandard"].browse(grants.ids).action_ie_approve()
        return grants

    def _grant(self, worker, date, minutes, code="OS-01", user=None, note=False, approve=True):
        """A grant requested, then approved by the grant approver unless ``approve`` is False."""
        grant = self._request(worker, date, minutes, code, user, note)
        return self._approve(grant) if approve else grant

    def _attend(self, worker, day, start, end, approved=0.0):
        """An attendance from ``start`` to ``end`` hours after local midnight, as the import creates it."""
        tz = pytz.timezone(TZ)

        def utc(hours):
            moment = tz.localize(datetime.datetime.combine(day, datetime.time.min))
            moment += datetime.timedelta(hours=hours)
            return moment.astimezone(pytz.utc).replace(tzinfo=None)

        attendance = self.env["hr.attendance"].with_context(import_file=True).create(
            {"employee_id": worker.id, "check_in": utc(start), "check_out": utc(end)}
        )
        if approved:
            attendance.validated_overtime_hours = approved
        return attendance

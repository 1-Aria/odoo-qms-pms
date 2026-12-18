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
        # The instance's codes may carry caps set by the IE: neutralise them (rolled back with the test).
        cls.env["ie.offstandard.code"].with_context(active_test=False).search([]).max_minutes = 0
        # Methods of the acceptance cases (fixture F1): side seam 1.20, sleeve hem 0.90, bottom hem 0.80,
        # as operations of the style's BoM beside ie_base's placket (1.40) and shoulder join (0.60).
        prefix = cls.prefix
        cls.fam_hem = cls.env["ie.family"].create(
            {"code": f"{prefix}-HEM", "name": "Hemming", "machine_type_id": cls.mt_lock.id, "grade": "C"}
        )
        Method = cls.env["ie.method"]
        Version = cls.env["ie.sam.version"]
        Routing = cls.env["mrp.routing.workcenter"]
        for attr, code, name, family, sam, sequence in (
            ("side", "M3", "Side seam", cls.fam_seam, 1.20, 40),
            ("hem_s", "M4", "Sleeve hem", cls.fam_hem, 0.90, 50),
            ("hem_b", "M5", "Bottom hem", cls.fam_hem, 0.80, 60),
        ):
            method = Method.create({"code": f"{prefix}-{code}", "name": name, "family_id": family.id})
            Version.create({"method_id": method.id, "date_from": D(2026, 1, 1), "sam": sam})
            operation = Routing.create(
                {
                    "name": name,
                    "bom_id": cls.bom.id,
                    "workcenter_id": cls.line_1.id,
                    "sequence": sequence,
                    "ie_method_id": method.id,
                }
            )
            setattr(cls, f"m_{attr}", method)
            setattr(cls, f"op_{attr}", operation)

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

    # ------------------------------------------------------------------
    # Step 2: scans, attendance and the rebuild
    # ------------------------------------------------------------------

    @staticmethod
    def _local(day, hour, minute=0, second=0):
        return datetime.datetime.combine(day, datetime.time(hour, minute, second))

    def _bundle(self, line=None):
        vals = {"line_id": line.id} if line else {}
        return self._generate(self._mo(), mode="list", qty_list="20", **vals)

    def _begin(self, worker, operation, bundle, at):
        """A start scan; returns the credit."""
        return self._scan_credit(worker, operation, at, bundle=bundle)

    def _finish(self, worker, operation, bundle, at):
        self._send(self.terminal_1, self._event(worker, operation, at, bundle=bundle))

    def _full_day(self, worker, day):
        self._attend(worker, day, 8, 12)
        self._attend(worker, day, 13, 17)

    def _complete_through(self, day):
        self._period(day).sudo().attendance_through = day

    def _rebuild(self, periods=None, isolate=False):
        """Enrich, then rebuild the given periods, else the test company's open periods.

        Never every company's: the instance's own companies have real credits and workers."""
        self._enrich()
        if periods is None:
            periods = self.env["ie.period"].search(
                [("company_id", "=", self.company.id), ("state", "=", "open")]
            )
        return self.env["ie.worker.day"]._ie_rebuild(periods=periods, isolate=isolate)

    def _day(self, worker, date):
        return self.env["ie.worker.day"].search([("employee_id", "=", worker.id), ("date", "=", date)])


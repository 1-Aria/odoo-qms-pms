# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime
from unittest.mock import patch

import pytz

from odoo import fields
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import TZ, D, IeTimeCommon

D2 = D(2026, 11, 2)  # Monday
D3 = D(2026, 11, 3)
D4 = D(2026, 11, 4)
D5 = D(2026, 11, 5)  # Thursday
D6 = D(2026, 11, 6)
SEPT_7 = D(2026, 9, 7)  # Monday


@tagged("post_install", "-at_install")
class TestWorkerDays(IeTimeCommon):
    def setUp(self):
        super().setUp()
        self._start(D(2026, 9, 1))
        self.november = self._period(D2)

    def _in_scope(self, worker, day=D6, hour=9):
        """A credit with a method in November, so the worker is in scope."""
        return self._begin(worker, self.op_side, self._bundle(), self._local(day, hour, 0))

    def _failing_for(self, worker):
        Day = self.registry["ie.worker.day"]
        original = Day._ie_rebuild_worker

        def failing(model, employee, periods):
            if employee == worker:
                raise ValueError("rebuild failed on purpose")
            return original(model, employee, periods)

        return patch.object(Day, "_ie_rebuild_worker", failing)

    def _earning(self, worker, day, earned):
        """The worker's day gets further earned minutes, as a later module would add them (D13)."""

        def extras(model, employee, period, first, last):
            if employee == worker and first <= day <= last:
                return {day: {"earned": earned}}
            return {}

        return patch.object(self.registry["ie.worker.day"], "_ie_day_extras", extras)

    def test_normal_day(self):
        # TC-TA-01
        a = self.worker_a
        self._full_day(a, D5)
        self._complete_through(D5)
        self._in_scope(a, D5)
        self._grant(a, D5, 25, "OS-01")
        self._grant(a, D5, 20, "OS-03")
        self._rebuild(self.november)
        day = self._day(a, D5)
        self.assertFalse(day.provisional)
        self.assertAlmostEqual(day.paid_minutes, 480)
        self.assertAlmostEqual(day.os_minutes, 45)
        self.assertAlmostEqual(day.nam, 435)
        self.assertEqual(
            {line.code_id.code: line.minutes for line in day.os_line_ids}, {"OS-01": 25, "OS-03": 20}
        )

    def test_downtime(self):
        # TC-TA-02
        a = self.worker_a
        self._full_day(a, D5)
        self._complete_through(D5)
        self._in_scope(a)
        self._grant(a, D5, 480, "OS-04")
        self._rebuild(self.november)
        day = self._day(a, D5)
        self.assertAlmostEqual(day.nam, 0)
        self.assertAlmostEqual(day.idle_minutes, 0)

    def test_grants_above_paid(self):
        # TC-TA-04: approved on the calendar's 480, then attendance of 300 arrives
        a = self.worker_a
        self._in_scope(a)
        self._grant(a, D5, 360, "OS-06")
        self._attend(a, D5, 8, 12)
        self._attend(a, D5, 13, 14)
        self._complete_through(D5)
        self._rebuild(self.november)
        day = self._day(a, D5)
        self.assertAlmostEqual(day.paid_minutes, 300)
        self.assertAlmostEqual(day.nam, 0)
        self.assertTrue(day.os_over_paid)

    def test_requests_not_counted(self):
        # TC-TA-03: a waiting and a refused request count nothing
        a = self.worker_a
        self._in_scope(a)
        waiting = self._grant(a, D5, 30, "OS-02", approve=False)
        refused = self._grant(a, D5, 20, "OS-03", approve=False)
        self._as(self.approver)["ie.offstandard"].browse(refused.id)._ie_refuse("Not a stop")
        self._rebuild(self.november)
        day = self._day(a, D5)
        self.assertAlmostEqual(day.os_minutes, 0)
        self.assertAlmostEqual(day.nam, 480)
        self._approve(waiting)
        self._rebuild(self.november)
        self.assertAlmostEqual(day.os_minutes, 30)
        self.assertAlmostEqual(day.nam, 450)

    def test_paid_from_attendance(self):
        # TC-TA-05: in 07:10, out 18:20, 60 minutes of overtime approved
        a = self.worker_a
        self.company.attendance_overtime_validation = "by_manager"
        self._in_scope(a)
        # approve after both are created: a new attendance makes Odoo recompute the worker's
        # validated overtime of the attendances awaiting approval (hr_attendance.py:498-510)
        attendances = self._attend(a, D5, 7 + 10 / 60, 18 + 20 / 60) | self._attend(
            a, D6, 7 + 10 / 60, 18 + 20 / 60
        )
        attendances.write({"validated_overtime_hours": 1.0})
        self._complete_through(D5)
        self._rebuild(self.november)
        final = self._day(a, D5)
        self.assertFalse(final.provisional)
        self.assertAlmostEqual(final.paid_minutes, 540)
        provisional = self._day(a, D6)
        self.assertTrue(provisional.provisional)
        self.assertAlmostEqual(provisional.paid_minutes, 480)

    def _idle_day(self, worker, day, finishes):
        """TC-TA-06's scans: nine groups from 08:00 to 16:15; with finishes, 45 minutes of gaps."""
        first, second = self._bundle(), self._bundle()
        plan = [
            (first, self.op_1, (8, 0), (9, 5)),
            (first, self.op_side, (9, 20), (10, 15)),
            (first, self.op_hem_s, (10, 30), (11, 5)),
            (first, self.op_hem_b, (11, 20), None),
            (first, self.op_2, (13, 5), None),
            (second, self.op_1, (13, 40), None),
            (second, self.op_side, (15, 0), None),
            (second, self.op_hem_s, (16, 10), None),
            (second, self.op_hem_b, (16, 15), None),
        ]
        for bundle, operation, start, finish in plan:
            self._begin(worker, operation, bundle, self._local(day, *start))
            if finishes and finish:
                self._finish(worker, operation, bundle, self._local(day, *finish))

    def test_idle(self):
        # TC-TA-06: paid 480, granted 45, bundle minutes 390: idle 45; without finishes 435 and 0
        a, b = self.worker_a, self.worker_b
        for worker in (a, b):
            self._full_day(worker, D5)
            self._grant(worker, D5, 25, "OS-01")
            self._grant(worker, D5, 20, "OS-03")
        self._complete_through(D5)
        self._idle_day(a, D5, finishes=True)
        self._idle_day(b, D5, finishes=False)
        self._rebuild(self.november)
        with_finishes = self._day(a, D5)
        self.assertAlmostEqual(with_finishes.bundle_minutes, 390)
        self.assertAlmostEqual(with_finishes.idle_minutes, 45)
        without = self._day(b, D5)
        self.assertAlmostEqual(without.bundle_minutes, 435)
        self.assertAlmostEqual(without.idle_minutes, 0)

    def test_family_shares(self):
        # NAM 435 shared by bundle minutes: placket 60, hemming 40
        a, b = self.worker_a, self.worker_b
        self._full_day(a, D5)
        self._complete_through(D5)
        self._grant(a, D5, 45, "OS-01")
        bundle = self._bundle()
        self._begin(a, self.op_1, bundle, self._local(D5, 8, 0))
        self._finish(a, self.op_1, bundle, self._local(D5, 9, 0))
        self._begin(a, self.op_hem_s, bundle, self._local(D5, 9, 0))
        self._finish(a, self.op_hem_s, bundle, self._local(D5, 9, 40))
        # B on 6 November: two credits started together and never ended, so no bundle minutes:
        # the day's NAM (480) is shared by earned minutes, placket 28.0 and sleeve hem 18.0
        other = self._bundle()
        self._begin(b, self.op_1, other, self._local(D6, 15, 0))
        self._begin(b, self.op_hem_s, other, self._local(D6, 15, 1))
        self._rebuild(self.november)
        shares = {line.family_id: line for line in self._day(a, D5).family_line_ids}
        self.assertAlmostEqual(shares[self.fam_placket].bundle_minutes, 60)
        self.assertAlmostEqual(shares[self.fam_placket].nam_share, 435 * 60 / 100, places=3)
        self.assertAlmostEqual(shares[self.fam_hem].nam_share, 435 * 40 / 100, places=3)
        by_earned = {line.family_id: line for line in self._day(b, D6).family_line_ids}
        self.assertAlmostEqual(self._day(b, D6).bundle_minutes, 0)
        self.assertAlmostEqual(by_earned[self.fam_placket].nam_share, 480 * 28 / 46, places=3)
        self.assertAlmostEqual(by_earned[self.fam_hem].nam_share, 480 * 18 / 46, places=3)

    def test_earned_extras_shares(self):
        # placket 28.0 and sleeve hem 18.0 on line 1, started together and never ended: no bundle minutes.
        # With 54.0 more in seams on line 2, the NAM (480) is shared by all 100.0 earned minutes
        b = self.worker_b
        bundle = self._bundle(self.line_1)
        self._begin(b, self.op_1, bundle, self._local(D6, 15, 0))
        self._begin(b, self.op_hem_s, bundle, self._local(D6, 15, 1))
        self._rebuild(self.november)
        before = self._day(b, D6)
        self.assertAlmostEqual(before.em_gross, 46.0)
        self.assertEqual(before.line_id, self.line_1)
        with self._earning(b, D6, {(self.fam_seam.id, self.line_2.id): 54.0}):
            self._rebuild(self.november)
        day = self._day(b, D6)
        self.assertAlmostEqual(day.bundle_minutes, 0)
        self.assertAlmostEqual(day.em_production, 46.0)
        self.assertAlmostEqual(day.em_gross, 100.0)
        self.assertAlmostEqual(day.qty, 40)
        self.assertEqual(day.line_id, self.line_2)
        lines = {line.family_id: line for line in day.family_line_ids}
        self.assertAlmostEqual(lines[self.fam_placket].nam_share, 134.4, places=3)
        self.assertAlmostEqual(lines[self.fam_hem].nam_share, 86.4, places=3)
        self.assertAlmostEqual(lines[self.fam_seam].nam_share, 259.2, places=3)
        self.assertAlmostEqual(lines[self.fam_seam].em_gross, 54.0)
        self.assertAlmostEqual(lines[self.fam_seam].qty, 0)

    def test_earned_extras_bundle_minutes(self):
        # the shares follow bundle minutes: the further family has earned minutes and no share
        a = self.worker_a
        bundle = self._bundle(self.line_1)
        self._begin(a, self.op_1, bundle, self._local(D5, 8, 0))
        self._finish(a, self.op_1, bundle, self._local(D5, 9, 0))
        earned = {
            (self.fam_hem.id, self.line_1.id): 10.0,
            (self.fam_placket.id, self.line_1.id): 2.0,
        }
        with self._earning(a, D5, earned):
            self._rebuild(self.november)
        day = self._day(a, D5)
        self.assertAlmostEqual(day.em_production, 28.0)
        self.assertAlmostEqual(day.em_gross, 40.0)
        self.assertAlmostEqual(day.bundle_minutes, 60)
        self.assertAlmostEqual(day.idle_minutes, 420)
        lines = {line.family_id: line for line in day.family_line_ids}
        # added to the credits' minutes of the same family, not in their place
        self.assertAlmostEqual(lines[self.fam_placket].em_gross, 30.0)
        self.assertAlmostEqual(lines[self.fam_placket].nam_share, 480, places=3)
        self.assertAlmostEqual(lines[self.fam_hem].em_gross, 10.0)
        self.assertAlmostEqual(lines[self.fam_hem].nam_share, 0)

    def test_earned_extras_only(self):
        # a day without credits: its line is the further minutes' line, not the nearest credit's
        a = self.worker_a
        self._begin(a, self.op_side, self._bundle(self.line_1), self._local(D4, 9, 0))
        with self._earning(a, D5, {(self.fam_hem.id, self.line_2.id): 12.0}):
            self._rebuild(self.november)
        self.assertEqual(self._day(a, D4).line_id, self.line_1)
        day = self._day(a, D5)
        self.assertEqual(day.line_id, self.line_2)
        self.assertAlmostEqual(day.em_production, 0)
        self.assertAlmostEqual(day.em_gross, 12.0)
        self.assertEqual(day.family_line_ids.family_id, self.fam_hem)
        self.assertAlmostEqual(day.family_line_ids.nam_share, 480, places=3)

    def _repair_credit(self, worker, operation, bundle, start, finish, em, booked):
        """A scanned repair credit (MES-26), its figures set as IE would set them once QC passes it."""
        Credit = self.registry["mes.credit"]
        with patch.object(Credit, "_mes_repair_clearance", lambda model, bundle, operation, ignore: 2.0):
            self._send(self.terminal_1, self._event(worker, operation, start, bundle=bundle, type="repair"))
            self._send(self.terminal_1, self._event(worker, operation, finish, bundle=bundle))
        credit = self.env["mes.credit"].search(
            [("bundle_id", "=", bundle.id), ("operation_id", "=", operation.id), ("kind", "=", "repair")]
        )
        self.assertEqual(credit.employee_id, worker)
        method = operation.ie_method_id
        version = method._ie_sam_at(credit.credit_date)
        credit.sudo().write(
            {
                "ie_method_id": method.id,
                "ie_family_id": method.family_id.id,
                "ie_sam_version_id": version.id,
                "ie_sam": version.sam,
                "ie_em_gross": em,
                "ie_date": booked,
                "ie_period_id": self._period(booked).id if booked else False,
                "ie_to_enrich": False,
            }
        )
        return credit

    def test_repair_credit_figures(self):
        # D14: production and repair credits earn; only production pieces are credited pieces
        b = self.worker_b
        sewn = self._bundle()
        self._begin(b, self.op_side, sewn, self._local(D5, 8))
        self._finish(b, self.op_side, sewn, self._local(D5, 9))
        other = self._bundle()
        self._repair_credit(b, self.op_hem_s, other, self._local(D5, 10), self._local(D5, 10, 5), 1.8, D5)
        self._rebuild(self.november)
        day = self._day(b, D5)
        self.assertAlmostEqual(day.em_production, 24.0)
        self.assertAlmostEqual(day.em_repair, 1.8)
        self.assertAlmostEqual(day.em_gross, 25.8)
        self.assertAlmostEqual(day.qty, 20)
        hem = day.family_line_ids.filtered(lambda line: line.family_id == self.fam_hem)
        self.assertAlmostEqual(hem.em_gross, 1.8)
        self.assertAlmostEqual(hem.em_repair, 1.8)
        self.assertAlmostEqual(hem.qty, 0)

    def test_repair_bundle_minutes(self):
        # D14: a scanned repair is in the worker's bundle time like any bundle
        b = self.worker_b
        first, after = self._bundle(), self._bundle()
        self._begin(b, self.op_side, first, self._local(D5, 9, 30))
        repair = self._repair_credit(
            b, self.op_hem_s, self._bundle(), self._local(D5, 10), self._local(D5, 10, 5), 1.8, D5
        )
        self._begin(b, self.op_side, after, self._local(D5, 10, 30))
        self._rebuild(self.november)
        # 5 minutes, within the cap of 3 × 2 pieces × 0.90
        self.assertAlmostEqual(repair.ie_bundle_minutes, 5)
        self.assertAlmostEqual(self._credit(self.op_side, first).ie_bundle_minutes, 30)
        hem = self._day(b, D5).family_line_ids.filtered(lambda line: line.family_id == self.fam_hem)
        self.assertAlmostEqual(hem.bundle_minutes, 5)

    def test_repair_booked_later(self):
        # D14: time on the day it was scanned, earned minutes on the day QC passed it
        b = self.worker_b
        self._in_scope(b)  # a production credit on 6 November, after the repair
        repair = self._repair_credit(
            b, self.op_hem_s, self._bundle(), self._local(D5, 10), self._local(D5, 10, 5), 1.8, D6
        )
        self._rebuild(self.november)
        self.assertAlmostEqual(repair.ie_bundle_minutes, 5)
        self.assertAlmostEqual(self._day(b, D5).bundle_minutes, 5)
        self.assertAlmostEqual(self._day(b, D5).em_repair, 0)
        self.assertAlmostEqual(self._day(b, D6).em_repair, 1.8)

    def test_scope(self):
        b = self.worker_b
        self._rebuild(self.november)
        self.assertFalse(self.env["ie.worker.day"].search([("employee_id", "=", b.id)]))
        credit = self._in_scope(b, D(2026, 11, 10))
        self._rebuild(self.november)
        days = self.env["ie.worker.day"].search(
            [("employee_id", "=", b.id), ("period_id", "=", self.november.id)]
        )
        yesterday = self.company._ie_today() - datetime.timedelta(days=1)
        expected = [
            D(2026, 11, n)
            for n in range(1, 31)
            if D(2026, 11, n) <= yesterday and D(2026, 11, n).weekday() < 6
        ]
        self.assertEqual(sorted(days.mapped("date")), expected)
        self.assertTrue(all(day.paid_minutes == 480 for day in days))
        self.assertAlmostEqual(self._day(b, credit.credit_date).em_gross, 24.0)

    def test_line_of_day(self):
        a = self.worker_a
        self._begin(a, self.op_1, self._bundle(), self._local(D2, 8, 0))  # line 1, 28.0
        self._begin(a, self.op_side, self._bundle(self.line_2), self._local(D2, 10, 0))  # line 2, 24.0
        self._begin(a, self.op_side, self._bundle(self.line_2), self._local(D4, 8, 0))
        self._rebuild(self.november)
        self.assertEqual(self._day(a, D2).line_id, self.line_1)
        self.assertEqual(self._day(a, D4).line_id, self.line_2)
        # without credits: the nearest credit day's line, the earlier one on a tie
        self.assertEqual(self._day(a, D3).line_id, self.line_1)
        self.assertEqual(self._day(a, D5).line_id, self.line_2)

    def test_rebuild_corrects(self):
        a, b = self.worker_a, self.worker_b
        self._full_day(a, D2)
        self._full_day(a, D4)
        moved_bundle, open_bundle = self._bundle(), self._bundle()
        moved = self._begin(a, self.op_side, moved_bundle, self._local(D2, 9, 0))
        self._finish(a, self.op_side, moved_bundle, self._local(D2, 9, 30))
        still_open = self._begin(a, self.op_1, open_bundle, self._local(D2, 16, 0))
        self._rebuild(self.november)
        day = self._day(a, D2)
        self.assertTrue(day.provisional)
        self.assertAlmostEqual(day.bundle_minutes, 30)
        self.assertTrue(still_open.ie_open)
        self.assertTrue(self._day(a, D4))
        # the changes
        self._change("move", credit_id=moved.id, employee_id=b.id)
        self._begin(a, self.op_1, self._bundle(), self._local(D3, 8, 0))
        self.env["hr.attendance"].search(
            [("employee_id", "=", a.id), ("check_in", ">=", "2026-11-04"), ("check_in", "<", "2026-11-05")]
        ).unlink()
        self.november.sudo().attendance_through = D(2026, 11, 30)
        self._rebuild(self.november)
        day = self._day(a, D2)
        self.assertFalse(day.provisional)
        self.assertAlmostEqual(day.paid_minutes, 480)
        self.assertAlmostEqual(day.bundle_minutes, 84)  # 16:00 to 08:00, capped at 3 x 28
        self.assertAlmostEqual(day.em_gross, 28)
        self.assertAlmostEqual(self._day(b, D2).em_gross, 24)
        self.assertFalse(self._day(a, D4))

    def test_unchanged_not_written(self):
        a = self.worker_a
        self._full_day(a, D5)
        self._complete_through(D5)
        bundle = self._bundle()
        self._begin(a, self.op_1, bundle, self._local(D5, 8, 0))
        self._finish(a, self.op_1, bundle, self._local(D5, 9, 0))
        self._grant(a, D5, 25, "OS-01")
        self._rebuild(self.november)
        days = self.env["ie.worker.day"].search([("employee_id", "=", a.id)])
        self.assertTrue(days.os_line_ids and days.family_line_ids)
        self.env.flush_all()
        old = "2000-01-01 00:00:00"
        for table in ("ie_worker_day", "ie_worker_day_os", "ie_worker_day_family"):
            self.env.cr.execute(f"UPDATE {table} SET write_date = %s", [old])
        self.env.invalidate_all()
        ids = (days.ids, days.os_line_ids.ids, days.family_line_ids.ids)
        self._rebuild(self.november)
        self.env.flush_all()
        for table in ("ie_worker_day", "ie_worker_day_os", "ie_worker_day_family"):
            self.env.cr.execute(f"SELECT count(*) FROM {table} WHERE write_date <> %s", [old])
            self.assertEqual(self.env.cr.fetchone()[0], 0, table)
        days = self.env["ie.worker.day"].search([("employee_id", "=", a.id)])
        self.assertEqual((days.ids, days.os_line_ids.ids, days.family_line_ids.ids), ids)

    def test_closed_skipped(self):
        a = self.worker_a
        september = self._period(SEPT_7)
        self._begin(a, self.op_side, self._bundle(), self._local(SEPT_7, 9, 0))
        self._close(september)
        self.assertEqual(september.state, "closed")
        before = [(day.date, day.paid_minutes) for day in self._days(a, september)]
        self.assertTrue(before)
        self._full_day(a, SEPT_7)
        self._full_day(a, D(2026, 9, 8))
        self._rebuild()
        self.assertEqual([(day.date, day.paid_minutes) for day in self._days(a, september)], before)

    def _days(self, worker, period):
        return self.env["ie.worker.day"].search(
            [("employee_id", "=", worker.id), ("period_id", "=", period.id)], order="date"
        )

    def test_stops_yesterday(self):
        a = self.worker_a
        tz = pytz.timezone(TZ)
        now = pytz.utc.localize(fields.Datetime.now()).astimezone(tz).replace(tzinfo=None)
        moment = now - datetime.timedelta(minutes=1)
        today = self.company._ie_today()
        credit = self._begin(a, self.op_side, self._bundle(), moment)
        self.assertTrue(credit.ie_period_id)
        self._rebuild()
        self.assertFalse(self._day(a, today))
        self.assertFalse(
            self.env["ie.worker.day"].search([("employee_id", "=", a.id), ("date", ">=", today)])
        )

    def test_worker_failure_isolated(self):
        a, b = self.worker_a, self.worker_b
        self._in_scope(a, D2)
        self._in_scope(b, D2)
        with self._failing_for(a), mute_logger("odoo.addons.ie_time.models.ie_worker_day"):
            self._rebuild(self.november, isolate=True)
            self.assertTrue(self._day(b, D2))
            self.assertFalse(self._day(a, D2))
            with self.assertRaises(ValueError):
                self._rebuild(self.november)

    def test_close_failure_reopens(self):
        a = self.worker_a
        september = self._period(SEPT_7)
        self._begin(a, self.op_side, self._bundle(), self._local(SEPT_7, 9, 0))
        with self._failing_for(a), mute_logger("odoo.addons.ie_base.models.ie_period"):
            self._close(september)
        self.assertEqual(september.state, "open")
        self.assertIn("rebuild failed on purpose", september.close_message)

    def test_completeness_triggers(self):
        cron = self.env.ref("ie_time.ir_cron_ie_worker_days")
        Trigger = self.env["ir.cron.trigger"]
        before = Trigger.search_count([("cron_id", "=", cron.id)])
        self.november.sudo().attendance_through = D(2026, 11, 10)
        after_date = Trigger.search_count([("cron_id", "=", cron.id)])
        self.assertGreater(after_date, before)
        self._as(self.ie_manager)["ie.period"].browse(self.november.id).action_ie_recompute()
        self.assertGreater(Trigger.search_count([("cron_id", "=", cron.id)]), after_date)

    def test_close_builds(self):
        # the close rebuilds its own period and keeps its bundle minutes
        a = self.worker_a
        september = self._period(SEPT_7)
        first, second = self._bundle(), self._bundle()
        timed = self._begin(a, self.op_side, first, self._local(SEPT_7, 8, 0))
        self._begin(a, self.op_side, second, self._local(SEPT_7, 8, 30))
        self._rebuild(september)
        self.assertAlmostEqual(timed.ie_bundle_minutes, 30)
        self._full_day(a, SEPT_7)
        self._close(september)
        self.assertEqual(september.state, "closed")
        self.assertAlmostEqual(timed.ie_bundle_minutes, 30)
        day = self._day(a, SEPT_7)
        self.assertFalse(day.provisional)
        self.assertAlmostEqual(day.paid_minutes, 480)

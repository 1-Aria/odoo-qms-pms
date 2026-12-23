# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tests import tagged

from .common import D, IeIncentiveCommon

DEC1 = D(2026, 12, 1)
DEC2 = D(2026, 12, 2)


@tagged("post_install", "-at_install")
class TestThreshold(IeIncentiveCommon):
    def test_theta_formula(self):
        # TC-INC-07
        for shares, expected in (
            ([(1, 0.5)], 35.0),
            ([(1, 0.6875)], 48.125),
            ([(1, 0.875)], 61.25),
            ([], 70.0),
            ([(0.5, 0.5)], 52.5),
            ([(1, 0.4)], 30.0),
            ([(0.3, 0.5), (0.2, 0.9)], 58.1),
        ):
            with self.subTest(shares=shares):
                factor = self.env["ie.worker.day"]._ie_theta(0.70, 0.30, shares)
                self.assertAlmostEqual(factor * 100, expected)

    def test_ramp_day(self):
        a, b = self.worker_a, self.worker_b
        self._credited(a, DEC1, line=self.line_1)
        self._credited(b, DEC1, line=self.line_2)
        self._enrich()
        self._override(self._run(self.line_2), "R0")
        for worker in (a, b):
            self._full_day(worker, DEC1)
        self._complete_through(DEC1)
        self._rebuild(self._period(DEC1))
        ramp, normal = self._day(a, DEC1), self._day(b, DEC1)
        self.assertAlmostEqual(ramp.nam, 480)
        self.assertAlmostEqual(ramp.theta_day, 35.0)
        self.assertAlmostEqual(ramp.tm, 168)
        self.assertEqual(self._ramp(ramp), [(1, 0.5, 100.0, 168.0)])
        self.assertEqual(ramp.ramp_line_ids.run_id, self._run(self.line_1))
        self.assertAlmostEqual(normal.theta_day, 70.0)
        self.assertAlmostEqual(normal.tm, 336)
        self.assertFalse(normal.ramp_line_ids)
        # grouped: threshold minutes ÷ NAM
        [(theta,)] = self.env["ie.worker.day"]._read_group(
            [("id", "in", (ramp | normal).ids)], [], ["theta_day:avg"]
        )
        self.assertAlmostEqual(theta, 52.5)

    def test_mixed_day(self):
        a, b = self.worker_a, self.worker_b
        # the style on line 2 since November: a run without a ramp
        attribution = self._found(worker=b, line=self.line_2)
        self._credited(a, DEC1, hour=8, line=self.line_1)
        self._credited(a, DEC1, hour=9, line=self.line_2)
        self._complete_through(DEC1)
        self._rebuild()
        day = self._day(a, DEC1)
        self.assertAlmostEqual(day.em_gross, 48)
        self.assertAlmostEqual(day.theta_day, 52.5)
        # a passed repair counts at r = 1
        repair = self._repair(attribution, a, day=DEC1)
        self._decide(repair, "pass", day=DEC1)
        self._rebuild()
        day = self._day(a, DEC1)
        self.assertAlmostEqual(day.em_gross, 51.6)
        self.assertAlmostEqual(day.theta_day, 70 * (1 - 24 / 51.6 * 0.5), places=3)

    def test_day_without_output(self):
        a = self.worker_a
        self._credited(a, DEC1, line=self.line_1)
        self._full_day(a, DEC1)
        self._full_day(a, DEC2)
        self._complete_through(DEC2)
        self._rebuild(self._period(DEC1))
        day = self._day(a, DEC2)
        self.assertAlmostEqual(day.em_gross, 0)
        self.assertAlmostEqual(day.theta_day, 70.0)
        self.assertAlmostEqual(day.tm, 336)

    def test_late_credits(self):
        # TC-CO-07: a run on 30 and 31 October, then October closes
        a, b, x, y = self.worker_a, self.worker_b, self.worker_x, self.worker_y
        self._credited(a, D(2026, 10, 30), line=self.line_1)
        self._credited(a, D(2026, 10, 31), line=self.line_1)
        self._enrich()
        self._override(self._run(self.line_1), "R3")
        self._set_state(D(2026, 9, 1), "closed")
        self._set_state(D(2026, 10, 1), "closed")
        self._credited(x, D(2026, 10, 31), line=self.line_1)
        self._credited(y, D(2026, 10, 29), line=self.line_1)
        self._credited(b, D(2026, 10, 30), line=self.line_1)
        self._credited(b, D(2026, 10, 31), line=self.line_1)
        sunday = D(2026, 11, 1)
        self._complete_through(sunday)
        self._rebuild(self._period(sunday))
        late = self._day(x, sunday)
        self.assertAlmostEqual(late.em_gross, 24)
        self.assertAlmostEqual(late.theta_day, 38.5)
        # late work has no paid minutes on its booking date by nature
        self.assertAlmostEqual(late.em_unpaid, 0)
        # not one of the run's days
        self.assertAlmostEqual(self._day(y, sunday).theta_day, 70.0)
        # two days of one run booked on one date
        both = self._day(b, sunday)
        self.assertEqual([line[:3] for line in self._ramp(both)], [(1, 0.4, 50.0), (2, 0.55, 50.0)])
        self.assertAlmostEqual(both.theta_day, 33.25)

    def test_allowance(self):
        a, b = self.worker_a, self.worker_b
        self._credited(a, DEC1, hour=8, line=self.line_1)
        self._credited(a, DEC1, hour=9, line=self.line_2)
        self._credited(b, DEC1, line=self.line_1)
        self._enrich()
        self._override(self._run(self.line_2), "R1")
        for worker in (a, b):
            self._full_day(worker, DEC1)
        self._complete_through(DEC1)
        period = self._period(DEC1)
        self._rebuild(period)
        # two runs, at 0.5 and 0.75: θ 43.75%, 126 minutes given away
        day = self._day(a, DEC1)
        self.assertAlmostEqual(day.theta_day, 43.75)
        self.assertEqual(self._ramp(day), [(1, 0.5, 50.0, 84.0), (1, 0.75, 50.0, 42.0)])
        self.assertEqual(self._ramp(self._day(b, DEC1)), [(1, 0.5, 100.0, 168.0)])
        # the floor: 28% raised to 30%
        self._override(self._run(self.line_1), "R3")
        self._rebuild(period)
        day = self._day(b, DEC1)
        self.assertAlmostEqual(day.theta_day, 30.0)
        self.assertEqual(self._ramp(day), [(1, 0.4, 100.0, 192.0)])

    def test_override(self):
        a = self.worker_a
        self._credited(a, DEC1, line=self.line_1)
        period = self._period(DEC1)
        self._rebuild(period)
        day = self._day(a, DEC1)
        self.assertAlmostEqual(day.theta_day, 35.0)
        cron = self.env.ref("ie_time.ir_cron_ie_worker_days")
        triggers = [("cron_id", "=", cron.id)]
        before = self.env["ir.cron.trigger"].search_count(triggers)
        self._override(self._run(self.line_1), "R0")
        self.assertGreater(self.env["ir.cron.trigger"].search_count(triggers), before)
        self._rebuild(period)
        self.assertAlmostEqual(day.theta_day, 70.0)
        self.assertFalse(day.ramp_line_ids)

    def test_parameter_dates(self):
        # TC-INC-10: read on the period's first day
        a = self.worker_a
        theta = self._parameter("ie.theta")
        theta.version_ids = [
            Command.create({"date_from": DEC1, "value": "0.72"}),
            Command.create({"date_from": D(2026, 12, 15), "value": "0.80"}),
        ]
        november, late_december = D(2026, 11, 4), D(2026, 12, 16)
        for date in (november, late_december):
            self._credited(a, date, line=self.line_1)
        self._enrich()
        self._override(self._run(self.line_1), "R0")
        self._rebuild()
        self.assertAlmostEqual(self._day(a, november).theta_day, 70.0)
        self.assertAlmostEqual(self._day(a, late_december).theta_day, 72.0)
        value = self.env["base.time.parameter"]._strict_get("ie.theta", D(2027, 1, 1), self.company)
        self.assertAlmostEqual(value, 0.80)

    def test_unpaid(self):
        # TC-INC-13
        a, b, x = self.worker_a, self.worker_b, self.worker_x
        attribution = self._found(worker=b, line=self.line_2)
        self._credited(a, DEC1, line=self.line_1)
        self._credited(x, DEC1, line=self.line_1)
        self._attend(x, DEC1, 8, 8.2)
        repair = self._repair(attribution, b, day=DEC1)
        self._decide(repair, "pass", day=DEC1)
        period = self._period(DEC1)
        self._rebuild()
        day = self._day(a, DEC1)
        self.assertTrue(day.provisional)
        self.assertAlmostEqual(day.em_unpaid, 0)
        self._complete_through(DEC1)
        self._rebuild()
        # no attendance: all of the output; too little: the difference
        self.assertAlmostEqual(day.em_unpaid, 24)
        self.assertAlmostEqual(day.tm, 0)
        short = self._day(x, DEC1)
        self.assertGreater(short.paid_minutes, 0)
        self.assertLess(short.paid_minutes, 24)
        self.assertAlmostEqual(short.em_unpaid, 24 - short.paid_minutes)
        # a repair alone, passed on a day the worker was away
        repaired = self._day(b, DEC1)
        self.assertAlmostEqual(repaired.em_repair, 3.6)
        self.assertAlmostEqual(repaired.em_unpaid, 0)
        period.invalidate_recordset(["ie_unpaid_count"])
        self.assertEqual(period.ie_unpaid_count, 2)
        action = self._as(self.ie_user)["ie.period"].browse(period.id).action_ie_unpaid()
        self.assertEqual(self.env["ie.worker.day"].search(action["domain"]), day | short)
        # corrected, then rebuilt
        self._full_day(a, DEC1)
        self._rebuild()
        self.assertAlmostEqual(day.em_unpaid, 0)
        self.assertAlmostEqual(day.nam, 480)
        self.assertAlmostEqual(day.tm, 168)
        period.invalidate_recordset(["ie_unpaid_count"])
        self.assertEqual(period.ie_unpaid_count, 1)

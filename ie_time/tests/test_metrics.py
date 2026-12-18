# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import tagged

from .common import D, IeTimeCommon

D5 = D(2026, 11, 5)  # Thursday
D6 = D(2026, 11, 6)
SEPT_7 = D(2026, 9, 7)


@tagged("post_install", "-at_install")
class TestMetrics(IeTimeCommon):
    """The ratios and their grouping (D11). Days and credit figures are set directly with the cases'
    numbers; step 2's tests cover how those figures arise."""

    def setUp(self):
        super().setUp()
        self._start(D(2026, 9, 1))
        self.november = self._period(D5)

    def _day_with(self, worker, date, **figures):
        return self.env["ie.worker.day"].sudo().create(
            dict(
                {
                    "employee_id": worker.id,
                    "date": date,
                    "period_id": self._period(date).id,
                    "company_id": self.company.id,
                },
                **figures,
            )
        )

    def _timed(self, worker, earned, minutes, hour):
        credit = self._begin(worker, self.op_side, self._bundle(), self._local(D5, hour))
        credit.sudo().write({"ie_em_gross": earned, "ie_bundle_minutes": minutes})
        return credit

    def _pace(self, credits):
        [(pace,)] = self.env["mes.credit"]._read_group([("id", "in", credits.ids)], [], ["ie_pace:avg"])
        return pace

    def test_day_metrics(self):
        # TC-MET-01's day; M1 = gross until ie_quality subtracts deductions (the case's 76.4%)
        day = self._day_with(
            self.worker_a, D5, paid_minutes=480, os_minutes=45, nam=435, em_production=336,
            em_gross=336, em_net=336, bundle_minutes=390, idle_minutes=45,
        )
        self.assertAlmostEqual(round(day.m1, 1), 77.2)
        self.assertAlmostEqual(round(day.gross_on_nam, 1), 77.2)
        self.assertAlmostEqual(round(day.m3, 1), 70.0)
        self.assertAlmostEqual(round(day.m5, 1), 9.4)
        self.assertAlmostEqual(round(day.m7, 1), 89.7)
        self.assertAlmostEqual(round(day.m8, 1), 9.4)
        self.assertAlmostEqual(day.gross_on_nam * (1 - day.m5 / 100), day.m3, places=3)
        credits = self._timed(self.worker_a, 200, 230, 8) | self._timed(self.worker_a, 136, 160, 9)
        self.assertAlmostEqual(round(self._pace(credits), 1), 86.2)

    def test_no_finishes(self):
        # TC-MET-02: bundle minutes fill to 435; only the diagnostics move
        day = self._day_with(
            self.worker_a, D5, paid_minutes=480, os_minutes=45, nam=435, em_production=336,
            em_gross=336, em_net=336, bundle_minutes=435, idle_minutes=0,
        )
        self.assertAlmostEqual(round(day.m7, 1), 100.0)
        self.assertAlmostEqual(round(day.m8, 1), 0.0)
        self.assertAlmostEqual(round(day.m1, 1), 77.2)
        self.assertAlmostEqual(round(self._pace(self._timed(self.worker_a, 336, 435, 8)), 1), 77.2)

    def test_ratio_of_sums(self):
        a = self.worker_a
        first = self._day_with(a, D5, nam=480, em_gross=250, em_net=250)
        second = self._day_with(a, D6, nam=240, em_gross=450, em_net=450)
        self.assertAlmostEqual((first.m1 + second.m1) / 2, (250 / 480 + 450 / 240) / 2 * 100, places=3)
        [(employee, m1)] = self.env["ie.worker.day"]._read_group(
            [("employee_id", "=", a.id)], ["employee_id"], ["m1:avg"]
        )
        self.assertEqual(employee, a)
        self.assertAlmostEqual(m1, 700 / 720 * 100, places=3)
        metrics = self.env["ie.worker.day"]._ie_metrics([("employee_id", "=", a.id)])
        self.assertAlmostEqual(metrics["m1"], 700 / 720 * 100, places=3)

    def test_zero_denominator(self):
        day = self._day_with(self.worker_a, D5, paid_minutes=480, os_minutes=480, nam=0)
        self.assertEqual(day.m1, 0.0)
        [(m1,)] = self.env["ie.worker.day"]._read_group([("id", "=", day.id)], [], ["m1:avg"])
        self.assertIs(m1, False)

    def test_pace_timed_only(self):
        timed = self._timed(self.worker_a, 24, 30, 8)
        untimed = self._timed(self.worker_a, 28, 0, 9)
        self.assertAlmostEqual(self._pace(timed | untimed), 80.0, places=3)

    def test_grant_line(self):
        a = self.worker_a
        self._begin(a, self.op_side, self._bundle(self.line_2), self._local(D5, 9))
        grant = self._grant(a, D5, 25, "OS-01")
        self._rebuild(self.november)
        day = self._day(a, D5)
        self.assertEqual(grant.day_id, day)
        self.assertEqual(grant.line_id, self.line_2)
        self.assertAlmostEqual(day.em_net, day.em_gross)
        self.assertAlmostEqual(day.em_net, 24.0)
        # a September grant gets its day through the close
        september = self._period(SEPT_7)
        self._begin(a, self.op_side, self._bundle(self.line_2), self._local(SEPT_7, 9))
        self._full_day(a, SEPT_7)
        early = self._grant(a, SEPT_7, 30, "OS-02")
        self.assertFalse(early.day_id)
        self._close(september)
        self.assertEqual(september.state, "closed")
        self.assertEqual(early.day_id, self._day(a, SEPT_7))
        self.assertEqual(early.line_id, self.line_2)

    def test_lost_time_lines(self):
        a = self.worker_a
        self._begin(a, self.op_side, self._bundle(self.line_2), self._local(D5, 9))
        self._grant(a, D5, 25, "OS-01")
        self._grant(a, D5, 20, "OS-03")
        self._rebuild(self.november)
        lines = self._day(a, D5).os_line_ids
        self.assertEqual(len(lines), 2)
        for line in lines:
            self.assertEqual(line.employee_id, a)
            self.assertEqual(line.date, D5)
            self.assertEqual(line.line_id, self.line_2)
            self.assertEqual(line.period_id, self.november)

# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import tagged

from .common import D, IeIncentiveCommon

OCT = D(2026, 10, 1)
DEC1 = D(2026, 12, 1)
DEC2 = D(2026, 12, 2)


@tagged("post_install", "-at_install")
class TestReports(IeIncentiveCommon):
    def test_grouped_ratios(self):
        a, b = self.worker_a, self.worker_b
        days = self._month_day(a, OCT, 480, {self.fam_seam: 360})
        days |= self._month_day(b, OCT, 240, {self.fam_seam: 100}, theta=35.0)
        self.assertAlmostEqual(days[0].on_threshold, 360 / 336 * 100, places=3)
        [(theta, against)] = self.env["ie.worker.day"]._read_group(
            [("id", "in", days.ids)], [], ["theta_day:avg", "on_threshold:avg"]
        )
        self.assertAlmostEqual(theta, 420 / 720 * 100)
        self.assertAlmostEqual(against, 460 / 420 * 100)

    def test_above_threshold(self):
        a, b, x = self.worker_a, self.worker_b, self.worker_x
        for worker, minutes, grade in ((a, 450, "G2"), (b, 200, "G2"), (x, 450, "G1")):
            self._month_day(worker, OCT, 480, {self.fam_button: minutes})
            self._figures(worker, OCT, grade)
        records = [("period_id", "=", self._period(OCT).id)]
        Record = self.env["ie.worker.period"]
        [(excess, share)] = Record._read_group(records, [], ["excess:sum", "above_threshold:avg"])
        self.assertAlmostEqual(excess, 228)
        self.assertAlmostEqual(share, 200 / 3, places=3)
        [(share,)] = Record._read_group([*records, ("grade", "!=", "G1")], [], ["above_threshold:avg"])
        self.assertAlmostEqual(share, 50)

    def test_ramp_days(self):
        a, b = self.worker_a, self.worker_b
        self.style.ie_product_type_id = self.pt_shirt
        self._credited(a, DEC1, line=self.line_1)
        self._credited(b, DEC1, line=self.line_2)
        self._enrich()
        self._override(self._run(self.line_2), "R0")
        for worker in (a, b):
            self._full_day(worker, DEC1)
        self._complete_through(DEC1)
        period = self._period(DEC1)
        self._rebuild(period)
        days = self._day(a, DEC1) | self._day(b, DEC1)
        groups = dict(
            self.env["ie.worker.day"]._read_group(
                [("id", "in", days.ids)], ["ramp_day"], ["on_threshold:avg"]
            )
        )
        self.assertAlmostEqual(groups[True], 24 / 168 * 100)
        self.assertAlmostEqual(groups[False], 24 / 336 * 100)
        Ramp = self.env["ie.worker.day.ramp"]
        [(product_type, line, allowance)] = Ramp._read_group(
            [("day_id", "in", days.ids)], ["product_type_id", "line_id"], ["allowance:sum"]
        )
        self.assertEqual((product_type, line), (self.pt_shirt, self.line_1))
        self.assertAlmostEqual(allowance, 168)
        # the flag follows an override
        self._override(self._run(self.line_1), "R0")
        self._rebuild(period)
        self.assertFalse(self._day(a, DEC1).ramp_day)

    def test_run_observation(self):
        a, b, x = self.worker_a, self.worker_b, self.worker_x
        self.style.ie_product_type_id = self.pt_shirt
        self._prove(b, self.fam_seam)
        self._credited(a, DEC1, hour=8, line=self.line_1)
        self._credited(a, DEC1, hour=9, line=self.line_2)
        self._credited(b, DEC1, line=self.line_1)
        self._credited(b, DEC2, line=self.line_1)
        self._credited(x, DEC1, line=self.line_1)
        self._enrich()
        self._override(self._run(self.line_2), "R1")
        self._full_day(a, DEC1)
        self._full_day(b, DEC1)
        self._full_day(b, DEC2)
        self._complete_through(DEC2)
        self._rebuild(self._period(DEC1))
        Observation = self._as(self.ie_user)["ie.run.observation"]
        measures = ["em:sum", "nam:sum", "efficiency:avg", "curve:avg"]

        def figures(*domain):
            [row] = Observation._read_group([("company_id", "=", self.company.id), *domain], [], measures)
            return row

        first = [("line_id", "=", self.line_1.id), ("date", "=", DEC1)]
        # line 1, day 1: a for half their day, b for all of it, x without attendance
        em, nam, efficiency, curve = figures(*first)
        self.assertAlmostEqual(em, 72)
        self.assertAlmostEqual(nam, 720)
        self.assertAlmostEqual(efficiency, 48 / 720 * 100)
        self.assertAlmostEqual(curve, 50)
        # line 2: the other half of a's day
        em, nam, efficiency, curve = figures(("line_id", "=", self.line_2.id))
        self.assertAlmostEqual(nam, 240)
        self.assertAlmostEqual(efficiency, 10)
        self.assertAlmostEqual(curve, 75)
        # learners left out
        self.assertAlmostEqual(figures(*first, ("proven", "=", True))[2], 5)
        by_day = Observation._read_group(
            [("line_id", "=", self.line_1.id)], ["day_number"], ["curve:avg"]
        )
        self.assertEqual([(number, round(curve, 2)) for number, curve in by_day], [(1, 50.0), (2, 68.75)])
        [(product_type, em)] = Observation._read_group(
            [("company_id", "=", self.company.id)], ["product_type_id"], ["em:sum"]
        )
        self.assertEqual(product_type.id, self.pt_shirt.id)
        self.assertAlmostEqual(em, 120)
        rows = Observation.search_read([("line_id", "=", self.line_1.id)], ["employee_id", "efficiency"])
        self.assertEqual(len(rows), 4)

# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime
from unittest.mock import patch

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import tagged

from .common import D, IeIncentiveCommon

SEPT = D(2026, 9, 1)
SEPT7 = D(2026, 9, 7)
OCT = D(2026, 10, 1)
NOV = D(2026, 11, 1)


@tagged("post_install", "-at_install")
class TestMonthlyRecord(IeIncentiveCommon):
    # ------------------------------------------------------------------
    # Calculated cases
    # ------------------------------------------------------------------

    def _month_a(self):
        """TC-INC-02: worker A's month with overtime."""
        a = self.worker_a
        self._prove(a, self.fam_seam, self.fam_hem)
        self._month_day(a, OCT, 13680, {self.fam_seam: 10500}, {"OS-03": 150, "OS-01": 250}, dd=36)
        return self._figures(a, OCT, "G2")

    def _month_b(self):
        """TC-INC-03: the learner."""
        b = self.worker_b
        self._prove(b, self.fam_hem)
        self._month_day(
            b, OCT, 12480, {self.fam_hem: 6300, self.fam_sleeve: 2660}, {"OS-03": 200, "OS-01": 100}, dd=56
        )
        return self._figures(b, OCT)

    def _month_c(self):
        """TC-INC-04: the floater."""
        c = self.worker_x
        self._prove(
            c,
            self.fam_placket,
            self.fam_collar,
            self.fam_sleeve,
            self.fam_pocket,
            self.fam_cuff,
            self.fam_hem,
        )
        families = {
            self.fam_collar: 2700,
            self.fam_placket: 2560,
            self.fam_button: 2040,
            self.fam_sleeve: 980,
        }
        self._month_day(c, OCT, 12480, families, {"OS-01": 250}, dd=18)
        return self._figures(c, OCT, "G4")

    def test_worked_example(self):
        # TC-INC-01
        a = self.worker_a
        self._prove(a, self.fam_seam)
        self._month_day(
            a, OCT, 12480, {self.fam_seam: 7200, self.fam_hem: 1800}, {"OS-03": 300, "OS-01": 150}, dd=40
        )
        record = self._figures(a, OCT)
        self.assertFigures(
            record,
            paid_minutes=12480,
            os_minutes=450,
            nam=12030,
            em_gross=9000,
            dd=40,
            em_net=8960,
            leeway=360,
            im=9320,
            tm=8421,
            excess=899,
        )
        self.assertFigures(record, places=1, m1=74.5, m2=77.5, m3=72.1)

    def test_overtime_month(self):
        # TC-INC-02, TC-PAY-01
        record = self._month_a()
        self.assertFigures(
            record,
            paid_minutes=13680,
            nam=13280,
            em_gross=10500,
            dd=36,
            em_net=10464,
            leeway=0,
            im=10464,
            tm=9296,
            excess=1168,
        )
        self.assertFigures(record, places=1, m1=78.8, m2=78.8)
        self.assertEqual(record.os_by_code, {"OS-01": 250, "OS-03": 150})
        self.assertEqual(record.os_summary, "OS-01 250 · OS-03 150")
        self.assertEqual(record.proven_family_ids, self.fam_seam | self.fam_hem)
        self.assertEqual(record.grade, "G2")

    def test_learner(self):
        # TC-INC-03
        record = self._month_b()
        self.assertFigures(
            record, nam=12180, em_gross=8960, em_net=8904, leeway=480, im=9384, tm=8526, excess=858
        )
        self.assertFigures(record, places=1, m1=73.1, m2=77.0)

    def test_below_threshold(self):
        # TC-INC-04
        record = self._month_c()
        self.assertFigures(record, nam=12230, em_gross=8280, leeway=0, im=8262, tm=8561, excess=0)
        self.assertEqual(record.grade, "G4")

    def test_leeway_carries(self):
        # TC-INC-05
        a, b = self.worker_a, self.worker_b
        for worker, before in ((a, 2000), (b, 2400)):
            self._month_day(worker, SEPT, 12480, {self.fam_sleeve: before})
            self._month_day(worker, OCT, 12480, {self.fam_sleeve: 1500})
        record = self._figures(a, OCT)
        self.assertFigures(record, leeway=80, im=1580)
        line = record.family_figure_ids
        self.assertFigures(line, em_before=2000, em_period=1500, leeway=80)
        # the limit is used up, and inactivity does not give it back
        self.assertFigures(self._figures(b, OCT), leeway=0)
        self.env["ie.skill.family"]._ie_reset(b, self._period(SEPT))
        self.assertFigures(self._figures(b, OCT), leeway=0)

    def test_who_gets_leeway(self):
        # TC-INC-12
        a, b = self.worker_a, self.worker_b
        self._prove(a, self.fam_seam)
        self._month_day(
            a, OCT, 12480, {self.fam_seam: 1000, self.fam_button: 1000, self.fam_sleeve: 1000}
        )
        record = self._figures(a, OCT)
        flags = {
            line.family_id: (line.skill_evaluated, line.proven, line.leeway)
            for line in record.family_figure_ids
        }
        self.assertEqual(flags[self.fam_seam], (True, True, 0))
        self.assertEqual(flags[self.fam_button], (False, False, 0))
        self.assertEqual(flags[self.fam_sleeve][:2], (True, False))
        self.assertAlmostEqual(flags[self.fam_sleeve][2], 200)
        self.assertFigures(record, leeway=200)
        # proven at October's close: no leeway from November
        self._credited(b, D(2026, 10, 15))
        self._skill_day(b, D(2026, 10, 15), {self.fam_sleeve: (1200, 1445, 1000, 0, 10)})
        self.assertFigures(self._figures(b, OCT), leeway=240)
        self._skill_close(OCT)
        self._month_day(b, D(2026, 11, 3), 480, {self.fam_sleeve: 500})
        november = self._figures(b, NOV)
        self.assertTrue(november.family_figure_ids.proven)
        self.assertFigures(november, leeway=0)

    def test_changeovers(self):
        # TC-INC-08: 26 days, two R2 changeovers
        a = self.worker_a
        self._prove(a, self.fam_seam)
        ramp = [(0.40, 35.0), (0.55, 48.125), (0.70, 61.25)] * 2
        for index, (efficiency, theta) in enumerate(ramp + [(0.79, 70.0)] * 20):
            date = OCT + datetime.timedelta(days=index)
            self._month_day(a, date, 465, {self.fam_seam: 465 * efficiency}, theta=theta)
        self.assertFigures(self._figures(a, OCT), places=1, im=8881.5, tm=7852.7, excess=1028.8)

    def test_excess_is_monthly(self):
        # TC-INC-09
        a = self.worker_a
        self._prove(a, self.fam_seam)
        self._month_day(a, OCT, 480, {self.fam_seam: 250})
        self._month_day(a, D(2026, 10, 2), 480, {self.fam_seam: 450})
        self.assertFigures(self._figures(a, OCT), im=700, tm=672, excess=28)

    def test_line_reconciliation(self):
        # TC-MET-03
        records = self._month_a() | self._month_b() | self._month_c()
        Day = self.env["ie.worker.day"]
        days = [("employee_id", "in", records.employee_id.ids), ("line_id", "=", self.line_1.id)]
        metrics = Day._ie_metrics(days)
        for field, value in (("gross_on_nam", 73.6), ("m1", 73.3), ("m3", 71.8), ("m5", 2.46)):
            self.assertAlmostEqual(metrics[field], value, places=1, msg=field)
        self.assertAlmostEqual(metrics["gross_on_nam"] * (1 - metrics["m5"] / 100), metrics["m3"])
        [(nam, em_net, m1, m2, m3)] = self.env["ie.worker.period"]._read_group(
            [("id", "in", records.ids)], [], ["nam:sum", "em_net:sum", "m1:avg", "m2:avg", "m3:avg"]
        )
        self.assertAlmostEqual(nam, 37690)
        self.assertAlmostEqual(em_net, 27630)
        self.assertAlmostEqual(m1, metrics["m1"])
        self.assertAlmostEqual(m2, (10464 + 9384 + 8262) / 37690 * 100)
        self.assertAlmostEqual(m3, metrics["m3"])

    # ------------------------------------------------------------------
    # The rebuild, the close and payroll
    # ------------------------------------------------------------------

    def test_refresh(self):
        a, day = self.worker_a, D(2026, 11, 4)
        bundle = self._credited(a, day)
        self._full_day(a, day)
        self._complete_through(day)
        november = self._period(day)
        self._rebuild(november)
        record = self._record(a, NOV)
        paid = sum(self.env["ie.worker.day"].search([("employee_id", "=", a.id)]).mapped("paid_minutes"))
        self.assertGreaterEqual(paid, 480)
        self.assertFigures(
            record, paid_minutes=paid, nam=paid, em_gross=24, leeway=4.8, im=28.8, tm=paid * 0.7, excess=0
        )
        self.assertEqual(record.family_figure_ids.family_id, self.fam_seam)
        # nothing changed: nothing is written
        lines = record.family_figure_ids
        with patch.object(
            self.registry["ie.worker.period"], "write", side_effect=AssertionError("written again")
        ):
            self._rebuild(november)
        self.assertEqual(record.family_figure_ids, lines)
        # the credit goes to another worker
        self._credit(self.op_side, bundle).sudo().write({"employee_id": self.worker_b.id})
        self._rebuild(november)
        self.assertFigures(record, paid_minutes=0, nam=0, em_gross=0, leeway=0, im=0, tm=0, excess=0)
        self.assertFalse(record.family_figure_ids)
        self.assertFigures(self._record(self.worker_b, NOV), em_gross=24)

    def test_close_freezes(self):
        # TC-PER-01, TC-PER-02, TC-INC-11
        b = self.worker_b
        self._parameter("ie.mode").version_ids = [Command.create({"date_from": OCT, "value": "live"})]
        self._credited(b, SEPT7)
        self._full_day(b, SEPT7)
        september, october = self._period(SEPT), self._period(OCT)
        self._close(september)
        self.assertEqual(september.state, "closed", september.close_message)
        record = self._record(b, SEPT)
        self.assertFigures(record, paid_minutes=480, em_gross=24, leeway=4.8, tm=336, excess=0)
        self.assertEqual((record.mode, record.payable), ("shadow", False))
        # a closed record is never refreshed
        self._day(b, SEPT7).sudo().write({"em_net": 1000})
        record._ie_refresh_figures()
        self._rebuild()
        self.assertFigures(record, em_net=24, excess=0)
        self._credited(b, D(2026, 10, 7))
        self._full_day(b, D(2026, 10, 7))
        self._close(october)
        self.assertEqual(october.state, "closed", october.close_message)
        live = self._record(b, OCT)
        self.assertEqual((live.mode, live.payable), ("live", True))
        self.assertFigures(live, em_gross=24, leeway=4.8, tm=336)
        self.assertFalse(record.payable)

    def test_payroll_read(self):
        # TC-PAY-02
        a, y = self.worker_a, self.worker_y
        self._prove(a, self.fam_seam)
        self._month_day(a, SEPT7, 480, {self.fam_seam: 450})
        record = self._figures(a, SEPT)

        def read(worker, date, user=None):
            env = self._as(user or self.ie_user)
            return env["hr.employee"].browse(worker.id).ie_period_record(date)

        for state in ("open", "closing"):
            self._set_state(SEPT, state)
            with self.assertRefused("IE period 2026-09 is not closed"):
                read(a, SEPT7)
        self._set_state(SEPT, "closed")
        found = read(a, SEPT7)
        self.assertEqual(found.id, record.id)
        self.assertFigures(found, excess=114)
        self.assertFalse(found.payable)
        # no work in the month, or a date before IE started: figures read as 0
        for empty in (read(y, SEPT7), read(a, D(2026, 8, 15))):
            self.assertFalse(empty)
            self.assertEqual((empty.excess, empty.grade), (0.0, False))
        # a month without a period yet
        with self.assertRefused("is not closed"):
            read(a, D(2028, 6, 1))
        with self.assertRaises(AccessError):
            read(a, SEPT7, user=self.qc_user)

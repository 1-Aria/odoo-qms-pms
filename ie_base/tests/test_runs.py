# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime
import json

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import tagged

from .common import D, IeBaseCommon

DAYS = datetime.timedelta


@tagged("post_install", "-at_install")
class TestRuns(IeBaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Workcenter = cls.env["mrp.workcenter"]
        calendar = cls.company.resource_calendar_id
        for number in (3, 4, 5, 6):
            setattr(
                cls,
                f"line_{number}",
                Workcenter.create(
                    {
                        "name": f"IE Line {number}",
                        "company_id": cls.company.id,
                        "resource_calendar_id": calendar.id,
                    }
                ),
            )
        cls.style.ie_ramp_class = "R2"
        cls.style_h, cls.bom_h, cls.op_h = cls._ie_style("IE Style H", "R3", cls.m_placket)
        cls.style_t, cls.bom_t, cls.op_t = cls._ie_style("IE Style T", False, cls.m_seam)
        cls.styles = {
            "S": (cls.variant_s, cls.bom, cls.op_1),
            "SM": (cls.variant_m, cls.bom, cls.op_1),
            "H": (cls.style_h.product_variant_id, cls.bom_h, cls.op_h),
            "T": (cls.style_t.product_variant_id, cls.bom_t, cls.op_t),
        }

    @classmethod
    def _ie_style(cls, name, ramp_class, method):
        template = cls.env["product.template"].create(
            {"name": name, "is_storable": True, "ie_ramp_class": ramp_class}
        )
        bom = cls.env["mrp.bom"].create(
            {
                "product_tmpl_id": template.id,
                "product_qty": 1.0,
                "type": "normal",
                "company_id": cls.company.id,
                "active": True,
                "bom_line_ids": [Command.create({"product_id": cls.fabric.id, "product_qty": 1.0})],
                "operation_ids": [
                    Command.create(
                        {"name": f"{name} op", "workcenter_id": cls.line_1.id, "ie_method_id": method.id}
                    )
                ],
            }
        )
        return template, bom, bom.operation_ids

    def setUp(self):
        super().setUp()
        self._pool = {}

    def _begin(self, date=D(2024, 1, 1)):
        self._start(date)

    def _produce(self, key, line, day, **vals):
        """A credit of style key's operation on a line and day, on a fresh bundle."""
        product, bom, operation = self.styles[key]
        pool = self._pool.setdefault((key, line.id), [])
        if not pool:
            production = self._mo(product=product, bom=bom)
            pool.extend(
                self._generate(production, mode="list", qty_list=" ".join(["10"] * 30), line_id=line.id)
            )
        bundle = pool.pop()
        return (
            self.env["mes.credit"]
            .sudo()
            .create(
                {
                    "bundle_id": bundle.id,
                    "operation_id": operation.id,
                    "employee_id": self.worker_a.id,
                    "source": "manual",
                    "date_start": self._utc(datetime.datetime.combine(day, datetime.time(9, 0))),
                    "credit_date": day,
                    "line_id": line.id,
                    "qty": bundle.qty,
                    **vals,
                }
            )
        )

    def _sep(self, line, day):
        """Style T on the line's next three days: enough to end any other style's run."""
        for offset in (1, 2, 3):
            self._produce("T", line, day + DAYS(days=offset))

    def _runs(self, style, line):
        return self.env["ie.production.run"].search(
            [("product_tmpl_id", "=", style.id), ("line_id", "=", line.id)], order="date_start"
        )

    def _day(self, run, date):
        return run.day_ids.filtered(lambda day: day.date == date)

    # ------------------------------------------------------------------

    def test_class_style_s(self):
        # TC-CO-01, style S (R2)
        self._begin()
        d0 = D(2025, 1, 6)
        self._produce("S", self.line_1, d0)
        for line, gap in ((self.line_2, 60), (self.line_3, 120), (self.line_4, 400)):
            self._produce("S", line, d0)
            self._sep(line, d0)
            self._produce("S", line, d0 + DAYS(days=gap))
        self._produce("T", self.line_5, d0)
        self._enrich()
        first = self._runs(self.style, self.line_1)
        self.assertEqual(len(first), 1)
        self.assertEqual((first.ramp_class, first.familiarity, first.class_source), ("R2", "new", "style"))
        self.assertAlmostEqual(first.day_ids.r, 0.5)
        repeat = self._runs(self.style, self.line_2)[-1]
        self.assertEqual((repeat.ramp_class, repeat.familiarity), ("R0", "repeat"))
        back = self._runs(self.style, self.line_3)[-1]
        self.assertEqual((back.ramp_class, back.familiarity, back.earlier_runs), ("R1", "return", 1))
        self.assertAlmostEqual(back.day_ids.r, 0.75)
        late = self._runs(self.style, self.line_4)[-1]
        self.assertEqual((late.ramp_class, late.familiarity, late.earlier_runs), ("R2", "new", 0))
        unset = self._runs(self.style_t, self.line_5)
        self.assertEqual((unset.ramp_class, unset.class_source, unset.style_class), ("R1", "default", "R1"))

    def test_repair_credit_no_run(self):
        # step 3.3: a repair credit adds no production day and takes no run (it counts at r = 1)
        self._begin()
        d0 = D(2025, 1, 6)
        self._produce("S", self.line_1, d0)
        repair = self._produce("S", self.line_1, d0 + DAYS(days=1), kind="repair")
        self._enrich()
        run = self._runs(self.style, self.line_1)
        self.assertEqual(len(run), 1)
        self.assertEqual(run.day_ids.mapped("date"), [d0])
        self.assertTrue(repair.ie_method_id)
        self.assertFalse(repair.ie_run_id)

    def test_class_style_h(self):
        # TC-CO-01, style H (R3)
        self._begin()
        n = D(2026, 6, 1)
        scenarios = {
            self.line_1: [],
            self.line_2: [182],
            self.line_3: [240, 120],
            self.line_4: [330, 240, 120],
            self.line_5: [520, 400],
        }
        for line, before in scenarios.items():
            for days in before:
                self._produce("H", line, n - DAYS(days=days))
                self._sep(line, n - DAYS(days=days))
            self._produce("H", line, n)
        self._enrich()
        expected = {
            self.line_1: ("R3", "new", 0),
            self.line_2: ("R2", "return", 1),
            self.line_3: ("R1", "return", 2),
            self.line_4: ("R0", "return", 3),
            self.line_5: ("R3", "new", 0),
        }
        for line, values in expected.items():
            run = self._runs(self.style_h, line)[-1]
            with self.subTest(line=line.name):
                self.assertEqual(run.date_start, n)
                self.assertEqual((run.ramp_class, run.familiarity, run.earlier_runs), values)
        self.assertAlmostEqual(self._runs(self.style_h, self.line_1).day_ids.r, 0.40)

    def test_run_break(self):
        # TC-CO-02: Monday 3 March 2025
        self._begin()
        mon = D(2025, 3, 3)
        for line in (self.line_1, self.line_2):
            self._produce("S", line, mon)
            self._produce("S", line, mon + DAYS(days=1))
            self._produce("T", line, mon + DAYS(days=2))
            self._produce("T", line, mon + DAYS(days=3))
        self._produce("S", self.line_1, mon + DAYS(days=4))
        self._produce("T", self.line_2, mon + DAYS(days=4))
        self._produce("S", self.line_2, mon + DAYS(days=5))
        self._enrich()
        run = self._runs(self.style, self.line_1)
        self.assertEqual(len(run), 1)
        self.assertEqual(run.day_count, 3)
        self.assertAlmostEqual(self._day(run, mon + DAYS(days=4)).r, 0.875)
        first, second = self._runs(self.style, self.line_2)
        self.assertEqual(first.day_count, 2)
        self.assertEqual((second.familiarity, second.ramp_class), ("repeat", "R0"))
        self.assertAlmostEqual(second.day_ids.r, 1.0)

    def test_other_style_ends_run(self):
        # TC-CO-02 variant: another style's credit for a day in the gap arrives later.
        self._begin()
        mon = D(2025, 3, 3)
        self._produce("S", self.line_1, mon)
        self._produce("S", self.line_1, mon + DAYS(days=1))
        self._produce("T", self.line_1, mon + DAYS(days=2))
        self._produce("T", self.line_1, mon + DAYS(days=3))
        self._produce("S", self.line_1, mon + DAYS(days=5))
        self._enrich()
        run = self._runs(self.style, self.line_1)
        self.assertEqual(len(run), 1)
        self.assertEqual(run.day_count, 3)
        self._produce("T", self.line_1, mon + DAYS(days=4))
        self._enrich()
        first, second = self._runs(self.style, self.line_1)
        self.assertEqual(first.day_count, 2)
        self.assertEqual(first.date_last, mon + DAYS(days=1))
        self.assertEqual(second.date_start, mon + DAYS(days=5))
        self.assertEqual((second.familiarity, second.ramp_class), ("repeat", "R0"))
        self.assertEqual(self._runs(self.style_t, self.line_1).day_count, 3)

    def test_not_new_runs(self):
        # TC-CO-03: variants of the style, a new SAM version
        self._begin()
        mon = D(2025, 3, 3)
        self._produce("S", self.line_1, mon)
        self._produce("SM", self.line_1, mon + DAYS(days=1))
        self._enrich()
        run = self._runs(self.style, self.line_1)
        self.assertEqual(len(run), 1)
        self.assertEqual(run.day_count, 2)
        self._version(self.m_placket, mon + DAYS(days=1), 2.0, "method_change")
        self._enrich()
        again = self._runs(self.style, self.line_1)
        self.assertEqual(again, run)
        self.assertEqual(again.day_count, 2)

    def test_override(self):
        # TC-CO-04
        self._begin()
        d0 = D(2025, 1, 6)
        self._produce("S", self.line_2, d0)
        self._sep(self.line_2, d0)
        self._produce("S", self.line_2, d0 + DAYS(days=60))
        self._enrich()
        run = self._runs(self.style, self.line_2)[-1]
        self.assertEqual(run.ramp_class, "R0")
        with self.assertRaises(AccessError):
            self._as(self.ie_user)["ie.production.run.override"].create(
                {"run_id": run.id, "ramp_class": "R1", "reason": "Difficult fabric"}
            )
        self._as(self.ie_engineer)["ie.production.run.override"].create(
            {"run_id": run.id, "ramp_class": "R1", "reason": "Difficult fabric this time"}
        ).action_confirm()
        self.assertEqual((run.ramp_class, run.class_source), ("R1", "override"))
        self.assertEqual(run.override_reason, "Difficult fabric this time")
        self.assertAlmostEqual(run.day_ids.r, 0.75)
        self.env.cr.precommit.run()
        self.env.cr.precommit.run()
        self.assertIn("ramp_class", run.message_ids.tracking_value_ids.field_id.mapped("name"))
        self.env["ie.production.run"]._ie_rebuild(self.line_2, d0)
        run = self._runs(self.style, self.line_2)[-1]
        self.assertEqual((run.ramp_class, run.class_source), ("R1", "override"))
        self.assertAlmostEqual(run.day_ids.r, 0.75)

    def test_curve_on_first_day(self):
        # TC-CO-05
        self._begin()
        self._produce("S", self.line_1, D(2026, 11, 3))
        self._produce("S", self.line_1, D(2026, 11, 4))
        self._enrich()
        run = self._runs(self.style, self.line_1)
        self.assertEqual(run.curve, [0.5, 0.6875, 0.875])
        curves = self._parameter("ie.ramp_curves")
        new = {"R0": [], "R1": [0.75, 0.9], "R2": [0.6, 0.8], "R3": [0.4, 0.55, 0.7, 0.85, 0.95]}
        curves.version_ids = [Command.create({"date_from": D(2026, 11, 5), "value": json.dumps(new)})]
        self.env["ie.production.run"]._ie_rebuild(self.line_1, D(2026, 11, 3))
        self.assertEqual(self._runs(self.style, self.line_1).curve, [0.5, 0.6875, 0.875])
        self._produce("S", self.line_3, D(2026, 11, 10))
        self._enrich()
        other = self._runs(self.style, self.line_3)
        self.assertEqual(other.curve, [0.6, 0.8])
        self.assertAlmostEqual(other.day_ids.r, 0.6)

    def test_start_window(self):
        # TC-CO-06: IE started on 1 September 2026
        self._begin(D(2026, 9, 1))
        self._produce("S", self.line_1, D(2026, 9, 20))
        self._enrich()
        run = self._runs(self.style, self.line_1)
        self.assertEqual((run.familiarity, run.ramp_class), ("start", "R0"))
        self.env["ie.production.run.override"].create(
            {"run_id": run.id, "ramp_class": "R2", "reason": "New to this line"}
        ).action_confirm()
        self.assertAlmostEqual(run.day_ids.r, 0.5)
        self._produce("S", self.line_2, D(2026, 12, 14))
        self._enrich()
        later = self._runs(self.style, self.line_2)
        self.assertEqual((later.familiarity, later.ramp_class), ("new", "R2"))

    def _late_setup(self):
        self._begin(D(2026, 7, 1))
        self._produce("H", self.line_1, D(2026, 10, 30))
        self._produce("H", self.line_1, D(2026, 10, 31))
        self._enrich()
        self._close_through(D(2026, 7, 1), D(2026, 8, 1), D(2026, 9, 1), D(2026, 10, 1))
        return self._runs(self.style_h, self.line_1)

    def test_late_credit_run_day(self):
        # TC-CO-07
        run = self._late_setup()
        self.assertEqual((run.ramp_class, run.day_count), ("R3", 2))
        late = self._produce("H", self.line_1, D(2026, 10, 31))
        self.assertEqual(late.ie_date, D(2026, 11, 1))
        self._enrich()
        self.assertEqual(late.ie_run_id, run)
        self.assertAlmostEqual(self._day(run, D(2026, 10, 31)).r, 0.55)
        self.assertFalse(self._day(run, D(2026, 11, 1)))
        self._produce("H", self.line_1, D(2026, 11, 2))
        self._enrich()
        self.assertEqual(self._runs(self.style_h, self.line_1), run)
        self.assertEqual(self._day(run, D(2026, 11, 2)).day_number, 3)
        self.assertAlmostEqual(self._day(run, D(2026, 11, 2)).r, 0.70)
        stray = self._produce("H", self.line_1, D(2026, 10, 29))
        self._enrich()
        self.assertFalse(stray.ie_run_id)

    def test_closed_runs_untouched(self):
        run = self._late_setup()
        before = [(day.id, day.date, day.r) for day in run.day_ids]
        self.env["ie.production.run"]._ie_rebuild(self.line_1, D(2026, 10, 1))
        self.assertEqual([(day.id, day.date, day.r) for day in run.day_ids], before)

    def test_close_builds_runs(self):
        self._begin(D(2026, 7, 1))
        self._produce("S", self.line_1, D(2026, 9, 14))
        self._produce("S", self.line_1, D(2026, 9, 15))
        self.assertFalse(self._runs(self.style, self.line_1))
        self._close_through(D(2026, 7, 1), D(2026, 8, 1), D(2026, 9, 1))
        run = self._runs(self.style, self.line_1)
        self.assertEqual(len(run), 1)
        self.assertEqual(run.day_count, 2)

    def test_style_class_fixed_on_run(self):
        # A style's new class reaches runs that start afterwards; a running run keeps its own.
        self._begin()
        mon = D(2025, 3, 3)
        self._produce("S", self.line_1, mon)
        self._enrich()
        run = self._runs(self.style, self.line_1)
        self.assertEqual((run.style_class, run.ramp_class), ("R2", "R2"))
        self.style.ie_ramp_class = "R3"
        self._produce("S", self.line_1, mon + DAYS(days=1))
        self._produce("S", self.line_3, mon + DAYS(days=1))
        self._enrich()
        self.env["ie.production.run"]._ie_rebuild(self.line_1, mon)
        self.assertEqual(self._runs(self.style, self.line_1), run)
        self.assertEqual((run.style_class, run.ramp_class, run.day_count), ("R2", "R2", 2))
        self.assertAlmostEqual(self._day(run, mon + DAYS(days=1)).r, 0.6875)
        other = self._runs(self.style, self.line_3)
        self.assertEqual((other.style_class, other.ramp_class), ("R3", "R3"))

    def test_style_class_tracked(self):
        # The style was created in setUpClass, which parks a "no tracking" marker until precommit runs.
        self.env.cr.precommit.run()
        self.style_t.write({"ie_ramp_class": "R2", "ie_product_type_id": self.pt_shirt.id})
        self.env.cr.precommit.run()
        self.env.cr.precommit.run()
        tracked = self.style_t.message_ids.tracking_value_ids.field_id.mapped("name")
        self.assertIn("ie_ramp_class", tracked)
        self.assertIn("ie_product_type_id", tracked)

    def test_redated_credit_rebuilds(self):
        self._begin()
        mon = D(2025, 3, 3)
        monday = self._produce("S", self.line_1, mon)
        self._produce("S", self.line_1, mon + DAYS(days=1))
        self._produce("S", self.line_1, mon + DAYS(days=2))
        self._enrich()
        self.assertEqual(self._runs(self.style, self.line_1).day_count, 3)
        thursday = mon + DAYS(days=3)
        monday.sudo().write(
            {
                "date_start": self._utc(datetime.datetime.combine(thursday, datetime.time(9, 0))),
                "credit_date": thursday,
            }
        )
        self._enrich()
        run = self._runs(self.style, self.line_1)
        self.assertEqual(len(run), 1)
        self.assertEqual(run.date_start, mon + DAYS(days=1))
        self.assertEqual(run.familiarity, "new")
        self.assertEqual(run.day_ids.mapped("date"), [mon + DAYS(days=n) for n in (1, 2, 3)])

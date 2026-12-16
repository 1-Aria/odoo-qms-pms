# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime

from freezegun import freeze_time
from psycopg2 import IntegrityError

from odoo import Command, fields
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import D, IeBaseCommon


@tagged("post_install", "-at_install")
class TestMasterData(IeBaseCommon):
    def test_codes_unique(self):
        cases = [
            ("ie.machine.type", {"code": self.mt_lock.code, "name": "Dup", "complexity": "manual"}),
            (
                "ie.family",
                {"code": self.fam_seam.code, "name": "Dup", "machine_type_id": self.mt_lock.id, "grade": "B"},
            ),
            ("ie.method", {"code": self.m_seam.code, "name": "Dup", "family_id": self.fam_seam.id}),
            ("ie.product.type", {"code": self.pt_shirt.code, "name": "Dup"}),
        ]
        for model, vals in cases:
            with self.subTest(model=model), self.assertRaises(IntegrityError), mute_logger(
                "odoo.sql_db"
            ), self.env.cr.savepoint():
                self.env[model].create(vals)
                self.env.flush_all()

    def test_skill_evaluated_default(self):
        self.assertTrue(self.mt_lock.skill_evaluated)
        self.assertFalse(self.mt_button.skill_evaluated)
        self.assertTrue(self.fam_seam.skill_evaluated)
        self.mt_lock.skill_evaluated = False
        self.assertFalse(self.mt_lock.skill_evaluated)
        self.assertFalse(self.fam_seam.skill_evaluated)
        self.mt_lock.complexity = "manual"
        self.assertTrue(self.mt_lock.skill_evaluated)

    def test_method_machine_type(self):
        self.assertEqual(self.m_seam.machine_type_id, self.mt_lock)
        self.fam_seam.machine_type_id = self.mt_button
        self.assertEqual(self.m_seam.machine_type_id, self.mt_button)

    def test_sam_at(self):
        self._version(self.m_placket, D(2026, 11, 1), 1.55, "standard_error")
        self.assertEqual(self.m_placket._ie_sam_at(D(2026, 10, 31)).sam, 1.40)
        self.assertEqual(self.m_placket._ie_sam_at(D(2026, 11, 1)).sam, 1.55)
        self.assertFalse(self.m_placket._ie_sam_at(D(2025, 12, 31)))

    def test_version_constraints(self):
        for vals in (
            {"method_id": self.m_seam.id, "date_from": D(2026, 6, 1), "sam": 0.0},
            {"method_id": self.m_seam.id, "date_from": D(2026, 1, 1), "sam": 0.70},
        ):
            with self.subTest(vals=vals), self.assertRaises(IntegrityError), mute_logger(
                "odoo.sql_db"
            ), self.env.cr.savepoint():
                self.env["ie.sam.version"].create(vals)
                self.env.flush_all()

    def test_operation_time(self):
        self.assertEqual(self.op_1.time_mode, "manual")
        self.assertAlmostEqual(self.op_1.time_cycle_manual, 1.40)
        operation = self.env["mrp.routing.workcenter"].create(
            {
                "bom_id": self.bom.id,
                "workcenter_id": self.line_1.id,
                "ie_method_id": self.m_seam.id,
                "sequence": 40,
            }
        )
        self.assertEqual(operation.name, "Shoulder join")
        self.assertAlmostEqual(operation.time_cycle_manual, 0.60)
        today = fields.Date.context_today(self.m_placket)
        self._version(self.m_placket, today, 2.0, "method_change")
        self.assertAlmostEqual(self.op_1.time_cycle_manual, 2.0)

    def test_daily_refreshes_future_version(self):
        today = fields.Date.context_today(self.m_placket)
        tomorrow = today + datetime.timedelta(days=1)
        self._version(self.m_placket, tomorrow, 2.5, "method_change")
        self.assertAlmostEqual(self.op_1.time_cycle_manual, 1.40)
        with freeze_time(tomorrow):
            self.env["ie.period"]._ie_daily()
        self.assertAlmostEqual(self.op_1.time_cycle_manual, 2.5)

    def test_garment_sam_per_variant(self):
        self.assertAlmostEqual(self.variant_s.ie_garment_sam, 2.0)
        self.assertAlmostEqual(self.variant_m.ie_garment_sam, 2.0)
        self.op_m.ie_method_id = self.m_seam
        (self.variant_s | self.variant_m).invalidate_recordset(["ie_garment_sam"])
        self.assertAlmostEqual(self.variant_m.ie_garment_sam, 2.6)
        self.assertAlmostEqual(self.variant_s.ie_garment_sam, 2.0)

    def test_line_warning(self):
        line = self.line_1
        line.write({"ie_is_line": False, "costs_hour": 10.0})
        self.assertFalse(line.ie_config_warning)
        line.ie_is_line = True
        self.assertIn("Cost per hour", line.ie_config_warning)
        line.write({"costs_hour": 0.0, "default_capacity": 2.0})
        self.assertIn("Capacity should be 1", line.ie_config_warning)
        self.assertNotIn("Cost per hour", line.ie_config_warning)
        line.write(
            {
                "default_capacity": 1.0,
                "capacity_ids": [Command.create({"product_id": self.variant_s.id, "capacity": 2.0})],
            }
        )
        self.assertIn("Product capacities", line.ie_config_warning)
        line.capacity_ids = [Command.clear()]
        self.assertFalse(line.ie_config_warning)

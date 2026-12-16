# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import tagged

from .common import D, IeBaseCommon


@tagged("post_install", "-at_install")
class TestAccess(IeBaseCommon):
    def test_user_reads(self):
        self._start(D(2026, 9, 1))
        env = self._as(self.ie_user)
        self.assertEqual(env["ie.method"].browse(self.m_placket.id).name, "Placket attach")
        self.assertEqual(env["ie.family"].browse(self.fam_seam.id).grade, "C")
        self.assertTrue(env["ie.period"].search_count([]))
        operation = env["mrp.routing.workcenter"].browse(self.op_1.id)
        self.assertEqual(operation.ie_method_id.name, "Placket attach")
        self.assertEqual(env["mrp.workcenter"].browse(self.line_1.id).name, "MES Line 1")
        with self.assertRaises(AccessError):
            env["ie.method"].browse(self.m_placket.id).name = "Changed"

    def test_user_reads_garment_sam(self):
        env = self._as(self.ie_user)
        self.assertFalse(self.ie_user.has_group("mrp.group_mrp_user"))
        self.assertFalse(self.ie_user.has_group("stock.group_stock_user"))
        self.assertAlmostEqual(env["product.product"].browse(self.variant_s.id).ie_garment_sam, 2.0)

    def test_engineer_writes(self):
        self._start(D(2026, 9, 1))
        env = self._as(self.ie_engineer)
        family = env["ie.family"].create(
            {"code": f"{self.prefix}-NEW", "name": "Hemming", "machine_type_id": self.mt_lock.id, "grade": "C"}
        )
        self.assertTrue(family)
        version = env["ie.sam.version"].create(
            {"method_id": self.m_seam.id, "date_from": D(2026, 11, 10), "sam": 0.65}
        )
        self.assertTrue(version)
        with self.assertRaises(AccessError):
            env["ie.period"].search([], limit=1).write({"mode": "live"})

    def _other_parameter(self):
        return self.env["base.time.parameter"].create(
            {
                "name": "IE base test",
                "code": "iebasetest.x",
                "type": "float",
                "company_id": self.company.id,
                "version_ids": [Command.create({"date_from": D(2026, 1, 1), "value": "1.0"})],
            }
        )

    def test_parameters_ie_manager(self):
        self._other_parameter()
        self._start(D(2026, 9, 1))
        env = self._as(self.ie_manager)
        codes = env["base.time.parameter"].search([]).mapped("code")
        self.assertIn("ie.theta", codes)
        self.assertNotIn("iebasetest.x", codes)
        self.assertTrue(all(code.startswith("ie.") for code in codes))
        theta = env["base.time.parameter"].search([("code", "=", "ie.theta")])
        theta.version_ids.value = "0.71"
        self.assertEqual(self._parameter("ie.theta").version_ids.value, "0.71")

    def test_parameters_both_groups(self):
        self._other_parameter()
        self._start(D(2026, 9, 1))
        self.ie_manager.groups_id = [
            Command.link(self.env.ref("base_time_parameter.group_time_parameter").id)
        ]
        env = self._as(self.ie_manager)
        codes = env["base.time.parameter"].search([]).mapped("code")
        self.assertIn("iebasetest.x", codes)
        self.assertIn("ie.theta", codes)

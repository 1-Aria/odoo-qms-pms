# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import tagged

from odoo.addons.mes_capture.tests.common_capture import MesCaptureFlow


@tagged("post_install", "-at_install")
class TestWorkcenter(MesCaptureFlow):
    """The inspection's work centre is the line the order's bundles were sewn on (D1)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.line_3 = cls.env["mrp.workcenter"].create(
            {"name": "MES Line 3", "company_id": cls.company.id}
        )

    def _inspect(self, production):
        return self.env["qc.inspection"].create(
            {"object_id": f"mrp.production,{production.id}", "company_id": self.company.id}
        )

    def test_bundles_line_first(self):
        production = self._mo()
        # the precondition: the work orders name one work centre, the BoM's line 1
        self.assertEqual(production.workorder_ids.workcenter_id, self.line_1)
        sewn = self._generate(production, mode="list", qty_list="20", line_id=self.line_2.id)
        stray = self._generate(production, mode="list", qty_list="20", line_id=self.line_3.id)
        inspection = self._inspect(production)
        self.assertFalse(inspection.qms_workcenter_id)
        # a cancelled bundle does not count
        stray._mes_cancel("Cut again")
        self.assertEqual(inspection.qms_workcenter_id, self.line_2)
        self.assertEqual(sewn.line_id, self.line_2)

    def test_bundles_on_two_lines(self):
        production = self._mo()
        self._generate(production, mode="list", qty_list="20", line_id=self.line_2.id)
        inspection = self._inspect(production)
        self.assertEqual(inspection.qms_workcenter_id, self.line_2)
        self._generate(production, mode="list", qty_list="20", line_id=self.line_1.id)
        self.assertFalse(inspection.qms_workcenter_id)

    def test_without_bundles(self):
        production = self._mo()
        inspection = self._inspect(production)
        self.assertEqual(inspection.qms_workcenter_id, self.line_1)

# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged

from odoo.addons.ie_base.models.base_time_parameter import IE_PARAMETERS

from .common import D, IeBaseCommon


@tagged("post_install", "-at_install")
class TestStart(IeBaseCommon):
    def test_start_creates(self):
        env = self._as(self.ie_manager)
        wizard = env["ie.start"].create({"start_date": D(2026, 9, 1)})
        self.assertEqual(wizard.company_id, self.company)
        wizard.action_confirm()
        self.assertEqual(self.company.ie_start_date, D(2026, 9, 1))
        codes = [code for code, _name, _kind, _value in IE_PARAMETERS]
        self.assertIn("ie.inactive_days", codes)
        self.assertNotIn("ie.fails_to_lose", codes)
        for code, _name, kind, value in IE_PARAMETERS:
            parameter = self._parameter(code)
            self.assertEqual(len(parameter), 1, code)
            self.assertEqual(parameter.type, kind, code)
            self.assertEqual(parameter.version_ids.date_from, D(2026, 9, 1), code)
            self.assertEqual(parameter.version_ids.value, value, code)
        curves = self.env["base.time.parameter"]._strict_get(
            "ie.ramp_curves", D(2026, 9, 1), self.company
        )
        self.assertEqual(len(curves["R3"]), 5)
        self.assertEqual(curves["R0"], [])
        self.assertTrue(self._period(D(2026, 9, 1)))

    def test_start_twice(self):
        self._start(D(2026, 9, 1))
        theta = self._parameter("ie.theta")
        theta.version_ids.value = "0.72"
        count = self.env["base.time.parameter"].search_count([("company_id", "=", self.company.id)])
        wizard = self.env["ie.start"].create({"company_id": self.company.id})
        self.assertTrue(wizard.started)
        self.assertEqual(wizard.start_date, D(2026, 9, 1))
        wizard.action_confirm()
        self.assertEqual(
            self.env["base.time.parameter"].search_count([("company_id", "=", self.company.id)]),
            count,
        )
        self.assertEqual(theta.version_ids.value, "0.72")

    def test_start_first_of_month(self):
        with self.assertRaises(UserError):
            self._start(D(2026, 9, 15))
        self.assertFalse(self.company.ie_start_date)
        self.assertFalse(self._parameter("ie.theta"))

    def test_start_needs_manager(self):
        env = self._as(self.ie_engineer)
        with self.assertRaises(AccessError):
            env["ie.start"].create({"start_date": D(2026, 9, 1)}).action_confirm()
        self.assertFalse(self.company.ie_start_date)

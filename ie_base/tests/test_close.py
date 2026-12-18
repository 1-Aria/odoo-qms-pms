# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from unittest.mock import patch

from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged
from odoo.tools import mute_logger

from odoo.addons.ie_base.models.ie_period import IePeriod

from .common import D, IeBaseCommon


@tagged("post_install", "-at_install")
class TestClose(IeBaseCommon):
    def setUp(self):
        super().setUp()
        self._start(D(2026, 9, 1))
        self.september = self._period(D(2026, 9, 1))

    def test_close_checks(self):
        # TC-PER-01, rule part
        with self.assertRaisesRegex(UserError, "2026-09"):
            self._period(D(2026, 10, 1)).action_close()
        current = self._period(self.company._ie_today())
        with self.assertRaisesRegex(UserError, "not ended"):
            current.action_close()
        self._close(self.september)
        self.assertEqual(self.september.state, "closed")
        self.assertEqual(self.september.closed_by, self.env.user)
        self.assertTrue(self.september.closed_at)
        self.assertFalse(self.september.close_message)

    def test_close_enriches(self):
        credit = self._scan_credit(self.worker_a, self.op_1, self._at(9, 0, day=D(2026, 9, 10)))
        self.assertTrue(credit.ie_to_enrich)
        self._close(self.september)
        self.assertFalse(credit.ie_to_enrich)
        self.assertAlmostEqual(credit.ie_sam, 1.40)

    def test_close_error_rolls_back(self):
        credit = self._scan_credit(self.worker_a, self.op_1, self._at(9, 0, day=D(2026, 9, 10)))

        def failing(period):
            self.env["mes.credit"]._ie_enrich(periods=period)
            raise ValueError("the close failed")

        self._ready_to_close(self.september)
        self.september.action_close()
        with patch.object(IePeriod, "_ie_close_steps", failing), mute_logger(
            "odoo.addons.ie_base.models.ie_period"
        ):
            self.env["ie.period"]._ie_run_close()
        self.assertEqual(self.september.state, "open")
        self.assertIn("the close failed", self.september.close_message)
        self.assertTrue(credit.ie_to_enrich)
        self.assertEqual(credit.ie_sam, 0.0)

    def test_close_needs_manager(self):
        env = self._as(self.ie_engineer)
        with self.assertRaises(AccessError):
            env["ie.period"].browse(self.september.id).action_close()
        self.assertEqual(self.september.state, "open")

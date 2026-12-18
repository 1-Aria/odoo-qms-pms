# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import D, IeTimeCommon


@tagged("post_install", "-at_install")
class TestCompleteness(IeTimeCommon):
    def setUp(self):
        super().setUp()
        self._start(D(2026, 9, 1))
        self.september = self._period(D(2026, 9, 1))

    def test_close_needs_attendance(self):
        with self.assertRaisesRegex(UserError, "not complete"):
            self.september.action_close()
        self.september.attendance_through = D(2026, 9, 29)
        with self.assertRaisesRegex(UserError, "not complete"):
            self.september.action_close()
        self.september.attendance_through = D(2026, 9, 30)
        self.september.action_close()
        self.env["ie.period"]._ie_run_close()
        self.assertEqual(self.september.state, "closed")

    def test_close_waits_for_requests(self):
        # TC-TA-09
        self.september.attendance_through = D(2026, 9, 30)
        request = self._request(self.worker_a, D(2026, 9, 10), 30)
        with self.assertRaisesRegex(UserError, "waiting for approval: 1"):
            self.september.action_close()
        action = self._as(self.approver)["ie.offstandard"].browse(request.id).action_ie_refuse()
        self._as(self.approver)[action["res_model"]].with_context(action["context"]).create(
            {"reason": "Not a stop"}
        ).action_confirm()
        self.september.action_close()
        self.env["ie.period"]._ie_run_close()
        self.assertEqual(self.september.state, "closed")

    def test_attendance_through_open_only(self):
        self._close(self.september)
        with self.assertRaises(UserError):
            self.september.attendance_through = D(2026, 9, 28)

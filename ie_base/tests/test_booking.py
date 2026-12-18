# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime

from freezegun import freeze_time

from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import D, IeBaseCommon


@tagged("post_install", "-at_install")
class TestBooking(IeBaseCommon):
    def test_booked_at_creation(self):
        self._start(D(2026, 9, 1))
        credit = self._scan_credit(self.worker_a, self.op_1, self._at(9, 0, day=D(2026, 11, 5)))
        self.assertEqual(credit.ie_date, D(2026, 11, 5))
        self.assertEqual(credit.ie_period_id, self._period(D(2026, 11, 5)))
        self.assertTrue(credit.ie_to_enrich)
        self.assertFalse(credit.ie_late)

    def test_late_scan(self):
        # TC-CAP-06: a scan of 31 October arrives after October closed.
        self._start(D(2026, 9, 1))
        october = self._scan_credit(
            self.worker_a, self.op_1, self._at(9, 0, day=D(2026, 10, 20)), bundle=self._new_bundle()
        )
        self._close_through(D(2026, 9, 1), D(2026, 10, 1))
        self.assertEqual(october.ie_period_id.state, "closed")
        october_minutes = october.ie_em_gross
        late = self._scan_credit(self.worker_a, self.op_1, self._at(16, 20, day=D(2026, 10, 31)))
        self.assertEqual(late.credit_date, D(2026, 10, 31))
        self.assertEqual(late.ie_date, D(2026, 11, 1))
        self.assertEqual(late.ie_period_id, self._period(D(2026, 11, 1)))
        self.assertTrue(late.ie_late)
        self.assertEqual(october.ie_period_id, self._period(D(2026, 10, 1)))
        self.assertEqual(october.ie_em_gross, october_minutes)

    def test_before_start_and_future(self):
        self._start(D(2026, 9, 1))
        before = self._scan_credit(self.worker_a, self.op_1, self._at(9, 0, day=D(2026, 8, 20)))
        self.assertFalse(before.ie_period_id)
        self.assertFalse(before.ie_to_enrich)
        tomorrow = self.company._ie_today() + datetime.timedelta(days=1)
        future = self._scan_credit(
            self.worker_a, self.op_1, self._at(9, 0, day=tomorrow), bundle=self._new_bundle()
        )
        self.assertFalse(future.ie_period_id)
        self.env["mes.credit"]._ie_book_waiting()
        self.assertFalse(future.ie_period_id)
        with freeze_time(tomorrow + datetime.timedelta(days=1)):
            self.env["mes.credit"]._ie_book_waiting()
        self.assertEqual(future.ie_date, tomorrow)
        self.assertTrue(future.ie_period_id)
        self.assertFalse(before.ie_period_id)

    def test_start_books_waiting(self):
        credit = self._scan_credit(self.worker_a, self.op_1, self._at(9, 0, day=D(2026, 11, 5)))
        self.assertFalse(credit.ie_period_id)
        self._start(D(2026, 9, 1))
        self.assertEqual(credit.ie_period_id, self._period(D(2026, 11, 5)))
        self.assertTrue(credit.ie_to_enrich)

    def test_rebook_on_new_date(self):
        self._start(D(2026, 9, 1))
        credit = self._scan_credit(self.worker_y, self.op_1, self._at(9, 0, day=D(2026, 11, 6)))
        self.assertEqual(credit.ie_date, D(2026, 11, 6))
        self._send(self.terminal_2, self._event(self.worker_x, self.op_1, self._at(9, 0, day=D(2026, 11, 5))))
        self.assertEqual(credit.employee_id, self.worker_x)
        self.assertEqual(credit.ie_date, D(2026, 11, 5))

    def test_closing_books_next(self):
        self._start(D(2026, 9, 1))
        self._close(self._period(D(2026, 9, 1)))
        self._ready_to_close(self._period(D(2026, 10, 1)))
        self._period(D(2026, 10, 1)).action_close()
        self.assertEqual(self._period(D(2026, 10, 1)).state, "closing")
        credit = self._scan_credit(self.worker_a, self.op_1, self._at(9, 0, day=D(2026, 10, 20)))
        self.assertEqual(credit.ie_date, D(2026, 11, 1))
        self.assertEqual(credit.ie_period_id, self._period(D(2026, 11, 1)))

    def test_refusal_closed(self):
        # TC-EM-09: a credit booked in a closed period cannot be moved or removed.
        self._start(D(2026, 9, 1))
        credit = self._scan_credit(self.worker_x, self.op_1, self._at(9, 0, day=D(2026, 10, 10)))
        self._close_through(D(2026, 9, 1), D(2026, 10, 1))
        with self.assertRaisesRegex(UserError, "2026-10"):
            self._change("move", credit_id=credit.id, employee_id=self.worker_y.id)
        with self.assertRaisesRegex(UserError, "2026-10"):
            self._change("remove", credit_id=credit.id)
        earlier = self._event(self.worker_b, self.op_1, self._at(8, 0, day=D(2026, 10, 10)))
        self._send(self.terminal_2, earlier)
        self.assertEqual(self._scan(earlier).result, "conflict")
        self.assertEqual(credit.employee_id, self.worker_x)
        self.assertTrue(credit.active)

    def test_late_credit_movable(self):
        # TC-EM-09: a late credit is booked in the open period, so it can be moved.
        self._start(D(2026, 9, 1))
        self._close_through(D(2026, 9, 1), D(2026, 10, 1))
        late = self._scan_credit(self.worker_x, self.op_1, self._at(16, 20, day=D(2026, 10, 31)))
        self.assertEqual(late.ie_period_id, self._period(D(2026, 11, 1)))
        self._change("move", credit_id=late.id, employee_id=self.worker_y.id)
        self.assertEqual(late.employee_id, self.worker_y)

# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import tagged

from .common import D, IeTimeCommon

D2 = D(2026, 11, 2)  # Monday
D3 = D(2026, 11, 3)
D4 = D(2026, 11, 4)


@tagged("post_install", "-at_install")
class TestBundleMinutes(IeTimeCommon):
    def setUp(self):
        super().setUp()
        self._start(D(2026, 9, 1))
        self.november = self._period(D2)

    def test_start_and_finish(self):
        # TC-CAP-01: side seam, 20 pieces x 1.20 = 24.0 standard minutes each
        a = self.worker_a
        b101, b102, b103 = self._bundle(), self._bundle(), self._bundle()
        c101 = self._begin(a, self.op_side, b101, self._local(D2, 8, 2))
        self._finish(a, self.op_side, b101, self._local(D2, 8, 27))
        c102 = self._begin(a, self.op_side, b102, self._local(D2, 8, 28))
        c103 = self._begin(a, self.op_side, b103, self._local(D2, 9, 11))
        self._rebuild(self.november)
        self.assertAlmostEqual(c101.ie_em_gross, 24.0)
        self.assertAlmostEqual(c101.ie_bundle_minutes, 25.0)
        self.assertAlmostEqual(c102.ie_bundle_minutes, 43.0)
        self.assertAlmostEqual(c103.ie_bundle_minutes, 0.0)
        self.assertTrue(c103.ie_open)
        # the variant: bundle 102's finish scanned at 08:51
        self._finish(a, self.op_side, b102, self._local(D2, 8, 51))
        self._rebuild(self.november)
        self.assertAlmostEqual(c102.ie_bundle_minutes, 23.0)

    def test_combined(self):
        # TC-CAP-07: sleeve hem (18.0) and bottom hem (16.0) of one bundle started within 2 minutes
        a = self.worker_a
        bundle, following = self._bundle(), self._bundle()
        sleeve = self._begin(a, self.op_hem_s, bundle, self._local(D2, 8, 0))
        bottom = self._begin(a, self.op_hem_b, bundle, self._local(D2, 8, 1, 30))
        self._begin(a, self.op_side, following, self._local(D2, 8, 38))
        self._rebuild(self.november)
        self.assertTrue(sleeve.ie_group_key)
        self.assertEqual(sleeve.ie_group_key, bottom.ie_group_key)
        self.assertAlmostEqual(sleeve.ie_bundle_minutes, 38 * 18 / 34, places=4)
        self.assertAlmostEqual(bottom.ie_bundle_minutes, 38 * 16 / 34, places=4)
        self.assertAlmostEqual(round(sleeve.ie_bundle_minutes, 1), 20.1)
        self.assertAlmostEqual(round(bottom.ie_bundle_minutes, 1), 17.9)

    def test_cap_and_lunch(self):
        # TC-CAP-08 (a): 16:50 with the next start at 07:35 the next day, capped at 3 x 24
        a, b = self.worker_a, self.worker_b
        evening, morning = self._bundle(), self._bundle()
        overnight = self._begin(a, self.op_side, evening, self._local(D2, 16, 50))
        self._begin(a, self.op_side, morning, self._local(D3, 7, 35))
        # (b): 11:50 to 13:10, finished, less the 60-minute lunch
        lunch = self._bundle()
        across = self._begin(b, self.op_side, lunch, self._local(D4, 11, 50))
        self._finish(b, self.op_side, lunch, self._local(D4, 13, 10))
        self._rebuild(self.november)
        self.assertAlmostEqual(overnight.ie_bundle_minutes, 72.0)
        self.assertEqual(overnight.credit_date, D2)
        self.assertAlmostEqual(across.ie_bundle_minutes, 20.0)

    def test_finish_after_next_start(self):
        a = self.worker_a
        first, second = self._bundle(), self._bundle()
        c1 = self._begin(a, self.op_side, first, self._local(D2, 8, 0))
        self._begin(a, self.op_side, second, self._local(D2, 8, 30))
        self._finish(a, self.op_side, first, self._local(D2, 8, 40))
        self._rebuild(self.november)
        self.assertAlmostEqual(c1.ie_bundle_minutes, 30.0)

    def test_by_hand_and_late(self):
        a = self.worker_a
        # a credit set by hand (dated today)
        by_hand_bundle = self._bundle()
        self._change(
            "assign", bundle_id=by_hand_bundle.id, operation_id=self.op_side.id, employee_id=a.id
        )
        by_hand = self._credit(self.op_side, by_hand_bundle)
        self.assertEqual(by_hand.source, "manual")
        # a late credit: dated 20 October, arriving after October closed
        self._close_through(D(2026, 9, 1), D(2026, 10, 1))
        late_bundle, next_bundle = self._bundle(), self._bundle()
        late = self._begin(a, self.op_side, late_bundle, self._local(D(2026, 10, 20), 9, 0))
        self._begin(a, self.op_side, next_bundle, self._local(D2, 9, 0))
        self._rebuild()
        self.assertEqual(late.ie_date, D(2026, 11, 1))
        for credit in (by_hand, late):
            self.assertAlmostEqual(credit.ie_bundle_minutes, 0.0)
            self.assertFalse(credit.ie_group_key)

    def test_moved_credit(self):
        a, b = self.worker_a, self.worker_b
        bundles = [self._bundle() for _i in range(5)]
        a_first = self._begin(a, self.op_side, bundles[0], self._local(D2, 8, 0))
        moved = self._begin(a, self.op_side, bundles[1], self._local(D2, 8, 30))
        self._begin(a, self.op_side, bundles[2], self._local(D2, 9, 0))
        b_first = self._begin(b, self.op_side, bundles[3], self._local(D2, 8, 10))
        self._begin(b, self.op_side, bundles[4], self._local(D2, 9, 0))
        self._change("move", credit_id=moved.id, employee_id=b.id)
        self._rebuild(self.november)
        self.assertEqual(moved.employee_id, b)
        self.assertAlmostEqual(moved.ie_bundle_minutes, 0.0)
        self.assertFalse(moved.ie_group_key)
        # A's first bundle now runs to A's next own start; B's is not cut by the moved credit
        self.assertAlmostEqual(a_first.ie_bundle_minutes, 60.0)
        self.assertAlmostEqual(b_first.ie_bundle_minutes, 50.0)

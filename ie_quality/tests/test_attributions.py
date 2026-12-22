# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from unittest.mock import patch

from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import D, IeQualityCommon

D4 = D(2026, 11, 4)
D5 = D(2026, 11, 5)  # Thursday
D6 = D(2026, 11, 6)
SEPT_7 = D(2026, 9, 7)
SEPT_8 = D(2026, 9, 8)
REBUILD_LOG = "odoo.addons.ie_time.models.ie_worker_day"
CLOSE_LOG = "odoo.addons.ie_base.models.ie_period"


@tagged("post_install", "-at_install")
class TestAttributions(IeQualityCommon):
    def setUp(self):
        super().setUp()
        self._start(D(2026, 9, 1))
        self.november = self._period(D5)

    def _big_bundle(self, worker, day):
        """280 pieces of side seam at 1.20: EM_g 336.0."""
        bundle = self._generate(self._mo(qty=280), mode="list", qty_list="280")
        self._begin(worker, self.op_side, bundle, self._local(day, 9))
        return bundle

    def test_deduction(self):
        # TC-EM-01
        a = self.worker_a
        bundle = self._big_bundle(a, D4)
        self._rebuild(self.november)
        self.assertAlmostEqual(self._day(a, D4).em_net, 336.0)
        attribution = self._defect(bundle, self.op_side, 3, D5)
        self.assertEqual(attribution.ie_date, D5)
        self._rebuild(self.november)
        self.assertEqual(attribution.employee_id, a)
        self.assertAlmostEqual(attribution.dd, 3.6)
        found = self._day(a, D5)
        self.assertAlmostEqual(found.dd, 3.6)
        self.assertAlmostEqual(found.em_net, found.em_gross - 3.6)
        worked = self._day(a, D4)
        self.assertAlmostEqual(worked.dd, 0)
        self.assertAlmostEqual(worked.em_net, 336.0)

    def test_after_month_end(self):
        # TC-EM-02; the worker's only record in November is the attribution
        a = self.worker_a
        bundle = self._credited(a, D(2026, 10, 20))
        self._close_through(D(2026, 9, 1), D(2026, 10, 1))
        attribution = self._defect(bundle, self.op_side, 5, D(2026, 11, 3))
        self.assertEqual(attribution.ie_period_id, self.november)
        self._rebuild(self.november)
        day = self._day(a, D(2026, 11, 3))
        self.assertAlmostEqual(day.dd, 6.0)
        self.assertAlmostEqual(day.em_net, -6.0)

    def test_bundle_limit(self):
        # TC-EM-03
        bundle = self._credited(self.worker_a, D4)
        production = bundle.production_id
        first = self._inspect(production, {self.question_seam: 15})
        self._attribute(first, bundle, self.op_side, 15)
        self._conclude(first, D5)
        second = self._inspect(production, {self.question_seam: 10})
        with self.assertRefused("25 defective pieces.*has 20"):
            self._attribute(second, bundle, self.op_side, 10)
        self._attribute(second, bundle, self.op_side, 5)
        self._conclude(second, D5)
        self._rebuild(self.november)
        self.assertAlmostEqual(self._day(self.worker_a, D5).dd, 24.0)
        # a cancelled inspection's pieces are free again, and checked when it is confirmed anew
        self._qc(second).action_cancel()
        third = self._inspect(production, {self.question_seam: 5})
        self._attribute(third, bundle, self.op_side, 5)
        self._qc(second).action_draft()
        self._qc(second).action_todo()
        with self.assertRefused("defective pieces"):
            self._qc(second).action_confirm()

    def test_line_limit(self):
        # TC-EM-03, the line's limit
        bundle = self._credited(self.worker_a, D4)
        inspection = self._inspect(bundle.production_id, {self.question_seam: 4})
        self._attribute(inspection, bundle, self.op_side, 3)
        second = self._attribute(inspection, bundle, self.op_hem_s, 2)
        with self.assertRefused("5 pieces attributed, 4 failed"):
            self._qc(inspection).action_confirm()
        self._qc(second).qty = 1
        self._qc(inspection).action_confirm()
        self.assertEqual(inspection.state, "waiting")

    def test_not_attributed(self):
        # TC-EM-04
        b = self.worker_b
        bundle = self._credited(self.worker_a, D4, line=self.line_2)
        material = self._defect(bundle, self.op_side, 2, D5, responsibility="material")
        uncredited = self._defect(bundle, self.op_hem_s, 2, D5)
        self._rebuild()
        for attribution in (material, uncredited):
            self.assertFalse(attribution.employee_id)
            self.assertAlmostEqual(attribution.dd, 0)
            self.assertEqual(attribution.line_id, self.line_2)
        # a supervisor credits the operation by hand: its worker takes the deduction
        self._change("assign", bundle_id=bundle.id, operation_id=self.op_hem_s.id, employee_id=b.id)
        self._rebuild()
        self.assertEqual(uncredited.employee_id, b)
        self.assertAlmostEqual(self._day(b, D5).dd, 1.8)

    def test_not_skill_evaluated(self):
        # TC-EM-05
        self.assertFalse(self.fam_button.skill_evaluated)
        bundle = self._credited(self.worker_a, D4, self.op_button)
        attribution = self._defect(bundle, self.op_button, 5, D5)
        self._rebuild(self.november)
        self.assertAlmostEqual(attribution.dd, 8.5)

    def test_defect_follows_credit(self):
        # TC-EM-09; X keeps another credit, so X's days stay
        x, y = self.worker_x, self.worker_y
        self._credited(x, D4, hour=13)
        bundle = self._credited(x, D4)
        self._defect(bundle, self.op_side, 2, D5)
        self._rebuild(self.november)
        self.assertAlmostEqual(self._day(x, D5).dd, 2.4)
        credit = self._credit(self.op_side, bundle)
        self._change("move", credit_id=credit.id, employee_id=y.id)
        self._rebuild(self.november)
        self.assertAlmostEqual(self._day(y, D5).dd, 2.4)
        self.assertAlmostEqual(self._day(y, D5).defective_qty, 2)
        after = self._day(x, D5)
        self.assertTrue(after)
        self.assertAlmostEqual(after.dd, 0)
        self.assertFalse(after.family_line_ids)

    def test_final_results_only(self):
        # TC-EM-10
        a = self.worker_a
        bundle = self._credited(a, D4)
        inspection = self._inspect(bundle.production_id, {self.question_seam: 3})
        attribution = self._attribute(inspection, bundle, self.op_side, 3)
        self._qc(inspection).action_confirm()
        self.assertEqual(inspection.state, "waiting")
        self.assertFalse(attribution.ie_date)
        self._rebuild(self.november)
        self.assertAlmostEqual(self._day(a, D5).dd, 0)
        for user in (self.qc_user, self.qc_manager):
            with self.assertRefused("confirmed"):
                self._qc(attribution, user).qty = 1
            with self.assertRefused("confirmed"):
                self._qc(attribution, user).unlink()
        with self.assertRefused("confirmed"):
            self._attribute(inspection, bundle, self.op_hem_s, 1)
        self._conclude_waiting(inspection, D6)
        self._rebuild(self.november)
        self.assertAlmostEqual(self._day(a, D5).dd, 0)
        self.assertAlmostEqual(self._day(a, D6).dd, 3.6)

    def test_correction_by_reset(self):
        # TC-EM-10
        a = self.worker_a
        bundle = self._credited(a, D4)
        attribution = self._defect(bundle, self.op_side, 3, D5)
        inspection = attribution.inspection_id
        self._rebuild(self.november)
        self.assertAlmostEqual(self._day(a, D5).dd, 3.6)
        self._qc(inspection).action_cancel()
        self.assertFalse(attribution.ie_date or attribution.ie_period_id or attribution.employee_id)
        self.assertAlmostEqual(attribution.dd, 0)
        self._qc(inspection).action_draft()
        self._qc(attribution).qty = 2
        self._qc(inspection).action_todo()
        self._conclude(inspection, D5)
        self._rebuild(self.november)
        self.assertAlmostEqual(self._day(a, D5).dd, 2.4)

    def test_closed_period(self):
        # TC-EM-10
        a = self.worker_a
        bundle = self._credited(a, SEPT_7)
        attribution = self._defect(bundle, self.op_side, 3, SEPT_8)
        inspection = attribution.inspection_id
        self._close(self._period(SEPT_7))
        self.assertAlmostEqual(self._day(a, SEPT_8).dd, 3.6)
        manager = self._qc(inspection, self.qc_manager)
        for action in ("action_cancel", "action_draft", "action_approve"):
            with self.subTest(action=action), self.assertRefused("closed IE period"):
                getattr(manager, action)()
        with self.assertRefused("confirmed"):
            self._qc(attribution.inspection_line_id).unlink()
        self.assertEqual(inspection.state, "failed")
        self.assertAlmostEqual(attribution.dd, 3.6)

    def test_coupon(self):
        bundle = self._credited(self.worker_a, D4)
        inspection = self._inspect(bundle.production_id, {self.question_seam: 3})
        Attribution = self._as(self.qc_user)["ie.defect.attribution"]
        vals = {"inspection_id": inspection.id, "inspection_line_id": self._line(inspection).id}
        coupon = bundle._mes_coupon(self.op_side)
        created = Attribution.create(dict(vals, coupon=coupon))
        self.assertEqual(created.bundle_id.id, bundle.id)
        self.assertEqual(created.operation_id.id, self.op_side.id)
        in_form = Attribution.new(dict(vals, coupon=coupon))
        in_form._onchange_coupon()
        self.assertEqual(in_form.bundle_id.id, bundle.id)
        self.assertEqual(in_form.operation_id.id, self.op_side.id)
        for unknown in ("M999999999-1", "not a coupon", f"M{bundle.id}-999999999"):
            with self.subTest(coupon=unknown), self.assertRefused("Unknown coupon"):
                Attribution.create(dict(vals, coupon=unknown))
        in_form = Attribution.new(dict(vals, coupon="M999999999-1"))
        self.assertIn("warning", in_form._onchange_coupon())

    def test_coupon_corrected_by_hand(self):
        # scanned the side seam, then corrected to the sleeve hem: the correction stands
        bundle = self._credited(self.worker_a, D4)
        inspection = self._inspect(bundle.production_id, {self.question_seam: 3})
        Attribution = self._as(self.qc_user)["ie.defect.attribution"]
        vals = {"inspection_id": inspection.id, "inspection_line_id": self._line(inspection).id}
        coupon = bundle._mes_coupon(self.op_side)
        created = Attribution.create(
            dict(vals, coupon=coupon, bundle_id=bundle.id, operation_id=self.op_hem_s.id)
        )
        self.assertEqual(created.operation_id.id, self.op_hem_s.id)
        created.write({"coupon": coupon, "operation_id": self.op_hem_b.id})
        self.assertEqual(created.operation_id.id, self.op_hem_b.id)
        # a coupon alone still fills both
        created.write({"coupon": coupon})
        self.assertEqual(created.operation_id.id, self.op_side.id)
        in_form = Attribution.new(dict(vals, coupon=coupon))
        in_form._onchange_coupon()
        self.assertFalse(in_form.coupon)
        self.assertEqual(in_form.operation_id.id, self.op_side.id)

    def test_bundles_offered(self):
        own, backorder, other = self._bundle(), self._bundle(), self._bundle()
        backorder.production_id.procurement_group_id = own.production_id.procurement_group_id
        variant_m = self._generate(self._mo(product=self.variant_m), mode="list", qty_list="20")
        inspection = self._inspect(own.production_id, {self.question_seam: 9})
        for bundle in (own, backorder):
            self.assertTrue(self._attribute(inspection, bundle, self.op_side, 1))
        for bundle in (other, variant_m):
            with self.assertRefused("does not belong"):
                self._attribute(inspection, bundle, self.op_side, 1)
        by_product = self._inspect(self.variant_s, {self.question_seam: 9})
        self.assertTrue(self._attribute(by_product, other, self.op_side, 1))
        with self.assertRefused("does not belong"):
            self._attribute(by_product, variant_m, self.op_side, 1)

    def test_checks_at_confirmation(self):
        bundle = self._credited(self.worker_a, D4)
        production = bundle.production_id
        passed = self._inspect(production, {self.question_seam: 1})
        self._attribute(passed, bundle, self.op_side, 1, self.question_hem)
        with self.assertRefused("only failed lines"):
            self._qc(passed).action_confirm()
        no_point = self._inspect(production, {self.question_seam: 1}, point=False)
        self._attribute(no_point, bundle, self.op_side, 1)
        with self.assertRefused("detection point"):
            self._qc(no_point).action_confirm()
        again = self._inspect(production, {self.question_seam: 1}, qms_reinspection=True)
        self._attribute(again, bundle, self.op_side, 1)
        with self.assertRefused("re-inspection"):
            self._qc(again).action_confirm()
        # without attributions, an inspection confirms as before
        plain = self._inspect(production, {self.question_seam: 1}, point=False)
        self._qc(plain).action_confirm()
        self.assertEqual(plain.state, "waiting")

    def test_access(self):
        bundle = self._credited(self.worker_a, D4)
        inspection = self._inspect(bundle.production_id, {self.question_seam: 3})
        self.assertFalse(self.qc_user.has_group("mrp.group_mrp_user"))
        self.assertFalse(self.qc_user.has_group("ie_base.group_ie_user"))
        vals = {
            "inspection_id": inspection.id,
            "inspection_line_id": self._line(inspection).id,
            "coupon": bundle._mes_coupon(self.op_side),
        }
        entered = self._as(self.qc_user)["ie.defect.attribution"].create(vals)
        self.env.invalidate_all()
        # what the inspection form reads
        self.assertEqual(entered.bundle_id.name, bundle.name)
        self.assertEqual(entered.operation_id.name, "Side seam")
        self.assertTrue(entered.bundle_domain)
        self.assertIn(bundle, self._as(self.qc_user)["mes.bundle"].search(entered.bundle_domain))
        with self.assertRaises(UserError):
            entered.write({"dd": 1.0})
        Attribution = self._as(self.ie_user)["ie.defect.attribution"]
        self.assertEqual(Attribution.browse(entered.id).inspection_id.name, inspection.name)
        with self.assertRaises(AccessError):
            Attribution.create(vals)

    def test_day_figures(self):
        a = self.worker_a
        bundle = self._credited(a, D5)
        self._begin(a, self.op_hem_s, bundle, self._local(D5, 10))
        self._defect(bundle, self.op_side, 2, D5)
        self._defect(bundle, self.op_hem_s, 1, D5)
        self._rebuild(self.november)
        day = self._day(a, D5)
        self.assertAlmostEqual(day.em_gross, 42.0)
        self.assertAlmostEqual(day.dd, 3.3)
        self.assertAlmostEqual(day.defective_qty, 3)
        self.assertAlmostEqual(day.em_net, 38.7)
        families = {line.family_id: line for line in day.family_line_ids}
        self.assertAlmostEqual(families[self.fam_seam].dd, 2.4)
        self.assertAlmostEqual(families[self.fam_seam].defective_qty, 2)
        self.assertAlmostEqual(families[self.fam_seam].em_gross, 24.0)
        self.assertAlmostEqual(families[self.fam_hem].dd, 0.9)

    def test_m1_with_deductions(self):
        # TC-MET-01: NAM 435, EM_g 336.0, DD 3.6
        a = self.worker_a
        self._full_day(a, D5)
        self._complete_through(D5)
        self._grant(a, D5, 25, "OS-01")
        self._grant(a, D5, 20, "OS-03")
        bundle = self._big_bundle(a, D5)
        self._defect(bundle, self.op_side, 3, D5)
        self._rebuild(self.november)
        day = self._day(a, D5)
        self.assertAlmostEqual(day.nam, 435)
        self.assertAlmostEqual(round(day.m1, 1), 76.4)
        self.assertAlmostEqual(round(day.gross_on_nam, 1), 77.2)

    def test_refresh_failure(self):
        a = self.worker_a
        self._credited(a, SEPT_7)
        self._credited(a, D4)

        def failing(model, periods):
            raise ValueError("refresh failed on purpose")

        september = self._period(SEPT_7)
        with patch.object(self.registry["ie.defect.attribution"], "_ie_refresh", failing):
            with mute_logger(REBUILD_LOG):
                self._rebuild(self.november, isolate=True)
            self.assertTrue(self._day(a, D4))
            with mute_logger(CLOSE_LOG):
                self._close(september)
        self.assertEqual(september.state, "open")
        self.assertIn("refresh failed on purpose", september.close_message)

    def test_refresh_writes_differences(self):
        bundle = self._credited(self.worker_a, D4)
        attribution = self._defect(bundle, self.op_side, 3, D5)
        self._rebuild(self.november)
        self.env.flush_all()
        old = "2000-01-01 00:00:00"
        for table in ("ie_defect_attribution", "ie_worker_day", "ie_worker_day_family"):
            self.env.cr.execute(f"UPDATE {table} SET write_date = %s", [old])
        self.env.invalidate_all()
        self._rebuild(self.november)
        self.env.flush_all()
        for table in ("ie_defect_attribution", "ie_worker_day", "ie_worker_day_family"):
            self.env.cr.execute(f"SELECT count(*) FROM {table} WHERE write_date <> %s", [old])
            self.assertEqual(self.env.cr.fetchone()[0], 0, table)
        self.assertAlmostEqual(attribution.dd, 3.6)

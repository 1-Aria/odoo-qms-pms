# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged

from .common import D, IeQualityCommon

D4 = D(2026, 11, 4)
D5 = D(2026, 11, 5)  # Thursday
D6 = D(2026, 11, 6)
SEPT_7 = D(2026, 9, 7)
SEPT_8 = D(2026, 9, 8)


@tagged("post_install", "-at_install")
class TestRepairs(IeQualityCommon):
    """TC-EM-06, spec §6.5 and DEC-45: repairs scanned as repair credits, decided by QC.
    The usual defect: 3 side seams (SAM 1.20) of worker A, found on 5 November."""

    def setUp(self):
        super().setUp()
        self._start(D(2026, 9, 1))
        self.november = self._period(D5)

    def _families(self, day):
        return {line.family_id: line for line in day.family_line_ids}

    def test_pass(self):
        a, b = self.worker_a, self.worker_b
        attribution = self._found()
        repair = self._repair(attribution, b, day=D6)
        credit = repair.credit_id
        self.assertEqual((credit.kind, credit.source, credit.employee_id, credit.qty), ("repair", "scan", b, 3))
        self.assertTrue(credit.date_finish)
        self.assertEqual(repair.result, "pending")
        self._decide(repair, "pass", D6)
        self.assertEqual((repair.ie_date, credit.ie_date), (D6, D6))
        self._rebuild(self.november)
        self.assertAlmostEqual(repair.em, 3.6)
        self.assertAlmostEqual(credit.ie_em_gross, 3.6)
        day = self._day(b, D6)
        self.assertAlmostEqual(day.em_repair, 3.6)
        self.assertAlmostEqual(day.bundle_minutes, 9)
        self.assertAlmostEqual(self._day(a, D5).dd, 3.6)
        self.assertAlmostEqual(attribution.repaired_qty, 3)
        self.assertAlmostEqual(attribution.open_qty, 0)

    def test_fail(self):
        b = self.worker_b
        attribution = self._found()
        repair = self._repair(attribution, b, day=D6)
        self._decide(repair, "fail", D6)
        self._rebuild(self.november)
        self.assertAlmostEqual(repair.em, 0)
        self.assertAlmostEqual(repair.credit_id.ie_em_gross, 0)
        self.assertFalse(repair.credit_id.ie_date)
        self.assertFalse(self.env["ie.worker.day"].search([("employee_id", "=", b.id)]))
        self.assertEqual(attribution.failures, 1)
        self.assertAlmostEqual(attribution.open_qty, 3)
        self.assertAlmostEqual(self._repair(attribution, self.worker_x).qty, 3)

    def test_only_qc_decides(self):
        repair = self._repair(self._found(), self.worker_b)
        as_leader = self._qc(repair, self.ie_leader)
        for action in ("action_ie_pass", "action_ie_fail", "action_ie_partial", "action_ie_remove"):
            with self.subTest(action=action), self.assertRaises(AccessError):
                getattr(as_leader, action)()
        self._qc(repair).action_ie_pass()
        self.assertEqual(repair.result, "pass")
        with self.assertRaises(AccessError):
            as_leader.action_ie_reset()

    def test_second_scan_waits(self):
        attribution = self._found()
        first = self._repair(attribution, self.worker_b)
        waiting = self._repair_scan(attribution, self.worker_x)
        self.assertEqual(waiting.result, "review")
        self._decide(first, "fail", D6)
        # the next event on the coupon judges it again: the waiting scan, the earlier one, takes the pieces
        later = self._repair_scan(attribution, self.worker_y)
        self.assertEqual((waiting.result, later.result), ("repair_start", "review"))
        self.assertAlmostEqual(waiting.credit_id.qty, 3)

    def test_own_repair(self):
        a = self.worker_a
        self._credited(a, D5)
        self._decide(self._repair(self._found(), a, day=D5), "pass", D5)
        self._rebuild(self.november)
        day = self._day(a, D5)
        self.assertAlmostEqual(day.dd, 3.6)
        self.assertAlmostEqual(day.em_repair, 3.6)
        self.assertAlmostEqual(day.em_production, 24.0)
        self.assertAlmostEqual(day.em_net, 24.0)

    def test_partly_passed(self):
        attribution = self._found()
        repair = self._repair(attribution, self.worker_b)
        Partial = self._as(self.qc_user)["ie.repair.partial"]
        for refused in (0, 3):
            with self.assertRefused("fewer pieces than the repair's 3"):
                Partial.create({"repair_id": repair.id, "qty_passed": refused}).action_confirm()
        failed = self._partly(repair, 2)
        self.assertEqual((repair.result, repair.qty), ("pass", 2))
        self.assertEqual((failed.result, failed.qty, failed.credit_id), ("fail", 1, repair.credit_id))
        self._rebuild(self.november)
        self.assertAlmostEqual(repair.em, 2.4)
        self.assertAlmostEqual(repair.credit_id.ie_em_gross, 2.4)
        self.assertAlmostEqual(attribution.repaired_qty, 2)
        self.assertEqual(attribution.failures, 1)
        self.assertAlmostEqual(attribution.open_qty, 1)

    def test_passed_qty(self):
        repair = self._repair(self._found(), self.worker_b)
        credit = repair.credit_id
        self.assertAlmostEqual(credit.ie_passed_qty, 0)
        self._partly(repair, 2)
        self.assertAlmostEqual(credit.qty, 3)
        self.assertAlmostEqual(credit.ie_passed_qty, 2)
        self._qc(repair).action_ie_reset()
        self.assertAlmostEqual(credit.ie_passed_qty, 0)
        self._qc(repair).action_ie_pass()
        # a supervisor reads it without access to the repairs
        supervisor = self._user(
            "test.ie.quality.supervisor", ["base.group_user", "mes_capture.group_mes_supervisor"]
        )
        Credit = self._as(supervisor)["mes.credit"]
        self.assertFalse(self._as(supervisor)["ie.repair"].has_access("read"))
        self.env.invalidate_all()  # so that the supervisor computes it, not the cache
        self.assertAlmostEqual(Credit.browse(credit.id).ie_passed_qty, 2)
        for xmlid in ("ie_base.ie_credit_view_list", "mes_capture.mes_credit_view_list"):
            arch = self.env["mes.credit"].get_view(self.env.ref(xmlid).id, "list")["arch"]
            self.assertIn('name="kind"', arch)
            self.assertIn('name="ie_passed_qty"', arch)

    def test_operation_needed(self):
        a, b = self.worker_a, self.worker_b
        bundle = self._credited(a, D4)
        no_operation = self._defect(bundle, False, 2, D5, responsibility="material")
        with self.assertRefused("names no operation"):
            self._repair_by_hand(no_operation, b)
        material = self._defect(bundle, self.op_side, 2, D5, responsibility="material")
        self._decide(self._repair(material, b, day=D6), "pass", D6)
        self._rebuild(self.november)
        self.assertFalse(material.employee_id)
        self.assertAlmostEqual(self._day(a, D5).dd, 0)
        self.assertAlmostEqual(self._day(b, D6).em_repair, 2.4)

    def test_after_confirmation(self):
        bundle = self._credited(self.worker_a, D4)
        inspection = self._inspect(bundle.production_id, {self.question_seam: 3})
        attribution = self._attribute(inspection, bundle, self.op_side, 3)
        early = self._repair_scan(attribution, self.worker_b)
        self.assertEqual(early.result, "review")
        self._qc(inspection).action_confirm()
        # the next event on the coupon judges it again: the earlier repair start now holds the pieces
        later = self._repair_scan(attribution, self.worker_b)
        self.assertEqual((early.result, later.result), ("repair_start", "review"))
        repair = early.credit_id.ie_repair_ids
        self._decide(repair, "pass", D5)
        self.assertFalse(repair.ie_date)
        self._conclude_waiting(inspection, D5)
        self.assertEqual(repair.ie_date, D5)

    def test_result_corrected(self):
        b = self.worker_b
        attribution = self._found()
        repair = self._repair(attribution, b, day=D6)
        self._decide(repair, "pass", D6)
        self._rebuild(self.november)
        self.assertAlmostEqual(self._day(b, D6).em_repair, 3.6)
        self._qc(repair).action_ie_reset()
        self.assertEqual(repair.result, "pending")
        self.assertFalse(repair.decided_by_id or repair.decided_at or repair.ie_date)
        self.assertFalse(repair.credit_id.ie_date)
        self._decide(repair, "fail", D6)
        self._rebuild(self.november)
        self.assertFalse(self._day(b, D6))
        # another repair has taken the pieces: the failed one cannot take them back
        self._repair(attribution, self.worker_x)
        with self.assertRefused("6 pieces"):
            self._qc(repair).action_ie_reset()
        self.assertEqual(repair.result, "fail")

    def test_inspection_held(self):
        bundle = self._credited(self.worker_a, D4)
        inspection = self._inspect(bundle.production_id, {self.question_seam: 3})
        attribution = self._attribute(inspection, bundle, self.op_side, 3)
        self._qc(inspection).action_confirm()
        repair = self._repair(attribution, self.worker_b)
        manager = self._qc(inspection, self.qc_manager)
        with self.assertRefused("has repairs"):
            manager.action_cancel()
        self._conclude_waiting(inspection, D5)
        self.assertEqual(inspection.state, "failed")
        self._decide(repair, "fail", D6)
        for action in ("action_cancel", "action_draft", "action_approve"):
            with self.subTest(action=action), self.assertRefused("has repairs"):
                getattr(manager, action)()
        self._qc(repair).action_ie_reset()
        self._qc(repair).action_ie_remove()
        self.assertFalse(attribution.repair_ids)
        manager.action_cancel()
        self.assertEqual(inspection.state, "canceled")

    def test_closed_period(self):
        bundle = self._credited(self.worker_a, SEPT_7)
        attribution = self._defect(bundle, self.op_side, 3, SEPT_8)
        repair = self._repair(attribution, self.worker_b, day=SEPT_8)
        self._decide(repair, "pass", SEPT_8)
        september = self._close(self._period(SEPT_7))
        self.assertEqual(september.state, "closed")
        self.assertAlmostEqual(self._day(self.worker_b, SEPT_8).em_repair, 3.6)
        with self.assertRefused("closed IE period 2026-09"):
            self._qc(repair).action_ie_reset()
        with self.assertRefused("has a result"):
            self._qc(repair).action_ie_remove()
        self.assertEqual(repair.result, "pass")
        self.assertAlmostEqual(repair.em, 3.6)

    def test_pending_over_close(self):
        bundle = self._credited(self.worker_a, SEPT_7)
        attribution = self._defect(bundle, self.op_side, 3, SEPT_8)
        repair = self._repair(attribution, self.worker_b, day=SEPT_8)
        self.assertEqual(self._close(self._period(SEPT_7)).state, "closed")
        self.assertEqual(repair.result, "pending")
        # a later SAM does not reach the defect of a closed period
        self._version(self.m_side, D(2026, 11, 1), 1.30, "method_change")
        self._decide(repair, "pass", D5)
        self.assertEqual(repair.ie_period_id, self.november)
        self._rebuild(self.november)
        self.assertAlmostEqual(self._day(self.worker_b, D5).em_repair, 3.6)

    def test_lines_locked(self):
        attribution = self._found()
        repair = self._repair(attribution, self.worker_b)
        Repair = self._as(self.qc_user)["ie.repair"]
        with self.assertRefused("recorded by scanning"):
            Repair.browse(repair.id).write({"qty": 1})
        with self.assertRefused("recorded by scanning"):
            Repair.browse(repair.id).unlink()
        with self.assertRefused("recorded by scanning"):
            Repair.create({"credit_id": repair.credit_id.id, "attribution_id": attribution.id, "qty": 1})
        self.assertEqual(self._qc(repair, self.ie_user).result, "pending")
        self._qc(repair).action_ie_pass()
        self.assertEqual(repair.result, "pass")

    def test_badge_and_by_hand(self):
        self.assertFalse(self.qc_user.has_group("hr.group_hr_user"))
        b = self.worker_b
        attribution = self._found()
        Record = self._as(self.qc_user)["ie.repair.record"]
        in_form = Record.new({"attribution_id": attribution.id, "badge": b.barcode})
        in_form._onchange_badge()
        self.assertEqual(in_form.employee_id.id, b.id)
        self.assertFalse(in_form.badge)
        unknown = Record.new({"attribution_id": attribution.id, "badge": "UNKNOWN0"})
        self.assertIn("warning", unknown._onchange_badge())
        repair = self._repair_by_hand(attribution, b, and_pass=True)
        credit = repair.credit_id
        self.assertEqual((credit.source, credit.employee_id, repair.result), ("manual", b, "pass"))
        self._rebuild(self.november)
        self.assertAlmostEqual(credit.ie_bundle_minutes, 0)
        with self.assertRaises(AccessError):
            self._repair_by_hand(self._found(), b, user=self.ie_leader)

    def test_batch(self):
        first = self._repair(self._found(), self.worker_b)
        second = self._repair(self._found(), self.worker_x)
        decided = self._repair(self._found(), self.worker_y)
        self._decide(decided, "fail", D6)
        with self.assertRefused("Only pending repairs"):
            self._qc(first | second | decided).action_ie_pass()
        self.assertEqual((first | second | decided).mapped("result"), ["pending", "pending", "fail"])
        self._qc(first | second).action_ie_pass()
        self.assertEqual((first | second).mapped("result"), ["pass", "pass"])

    def test_mixed_day(self):
        b = self.worker_b
        sewn = self._bundle()
        self._begin(b, self.op_side, sewn, self._local(D5, 8))
        self._finish(b, self.op_side, sewn, self._local(D5, 9))
        bundle = self._credited(self.worker_a, D4, self.op_hem_s)
        attribution = self._defect(bundle, self.op_hem_s, 2, D5)
        self._decide(self._repair(attribution, b, day=D5, minutes=5), "pass", D5)
        self._rebuild(self.november)
        day = self._day(b, D5)
        self.assertAlmostEqual(day.em_production, 24.0)
        self.assertAlmostEqual(day.em_repair, 1.8)
        self.assertAlmostEqual(day.em_gross, 25.8)
        self.assertAlmostEqual(day.qty, 20)
        families = self._families(day)
        hem, seam = families[self.fam_hem], families[self.fam_seam]
        self.assertAlmostEqual(hem.em_repair, 1.8)
        self.assertAlmostEqual(hem.qty, 0)
        # the repair has its own bundle time, so the repaired family takes its share of the day
        self.assertAlmostEqual(hem.bundle_minutes, 5)
        self.assertAlmostEqual(hem.nam_share, day.nam * 5 / 65, places=3)
        self.assertAlmostEqual(seam.nam_share, day.nam * 60 / 65, places=3)

    def test_repair_only_day(self):
        b = self.worker_b
        attribution = self._found(line=self.line_2)
        self._decide(self._repair(attribution, b, day=D6), "pass", D6)
        self._rebuild(self.november)
        day = self._day(b, D6)
        self.assertEqual(day.line_id, self.line_2)
        self.assertAlmostEqual(day.em_production, 0)
        self.assertAlmostEqual(day.nam, 480)
        self.assertEqual(day.family_line_ids.family_id, self.fam_seam)
        self.assertAlmostEqual(day.family_line_ids.nam_share, 480, places=3)
        self.assertAlmostEqual(self._day(b, D5).nam, 480)

    def test_sam_follows(self):
        attribution = self._found()
        repair = self._repair(attribution, self.worker_b, day=D6)
        self._decide(repair, "pass", D6)
        self._rebuild(self.november)
        self.assertAlmostEqual(repair.em, 3.6)
        self._version(self.m_side, D(2026, 11, 1), 1.30, "standard_error")
        self._rebuild(self.november)
        self.assertAlmostEqual(attribution.dd, 3.9)
        self.assertAlmostEqual(repair.em, 3.9)
        self.assertAlmostEqual(repair.credit_id.ie_em_gross, 3.9)
        self.assertAlmostEqual(self._day(self.worker_b, D6).em_repair, 3.9)

    def test_two_defects(self):
        bundle = self._credited(self.worker_a, D4)
        first = self._defect(bundle, self.op_side, 2, D5)
        second = self._defect(bundle, self.op_side, 1, D5)
        scan = self._repair_scan(first, self.worker_b)
        credit = scan.credit_id
        self.assertEqual(credit.qty, 3)
        self.assertEqual(
            {(line.attribution_id, line.qty) for line in credit.ie_repair_ids}, {(first, 2), (second, 1)}
        )

    def test_remove_pending(self):
        attribution = self._found()
        repair = self._repair(attribution, self.worker_b)
        credit = repair.credit_id
        self._qc(repair).action_ie_remove()
        self.assertFalse(credit.active)
        self.assertTrue(credit.removed)
        self.assertFalse(attribution.repair_ids)
        self.assertAlmostEqual(attribution.open_qty, 3)
        # the removed repair stays removed when its coupon is judged again; a new scan repairs
        self.assertAlmostEqual(self._repair(attribution, self.worker_x).qty, 3)
        self.assertFalse(credit.active)

    def test_booking_follows_lines(self):
        repair = self._repair(self._found(), self.worker_b, day=D6)
        credit = repair.credit_id
        self.assertFalse(credit.ie_date)
        self.assertTrue(credit.ie_sam)
        self._decide(repair, "pass", D6)
        self.assertEqual((credit.ie_date, credit.ie_period_id), (D6, self.november))
        self._qc(repair).action_ie_reset()
        self.assertFalse(credit.ie_date or credit.ie_period_id)

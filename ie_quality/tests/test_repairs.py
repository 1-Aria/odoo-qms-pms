# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import AccessError
from odoo.tests import tagged

from .common import D, IeQualityCommon

D4 = D(2026, 11, 4)
D5 = D(2026, 11, 5)  # Thursday
D6 = D(2026, 11, 6)
SEPT_7 = D(2026, 9, 7)
SEPT_8 = D(2026, 9, 8)


@tagged("post_install", "-at_install")
class TestRepairs(IeQualityCommon):
    """TC-EM-06 and spec §6.5. The usual defect: 3 side seams (SAM 1.20) of worker A, found on 5 November."""

    def setUp(self):
        super().setUp()
        self._start(D(2026, 9, 1))
        self.november = self._period(D5)

    def _families(self, day):
        return {line.family_id: line for line in day.family_line_ids}

    def test_pass(self):
        a, b = self.worker_a, self.worker_b
        attribution = self._found()
        repair = self._repair(attribution, b, 3)
        self.assertEqual(repair.result, "pending")
        self.assertEqual(repair.create_uid, self.ie_leader)
        self._decide(repair, "pass", D6)
        self.assertEqual(repair.decided_by_id, self.qc_user)
        self.assertEqual(repair.ie_date, D6)
        self.assertEqual(repair.ie_period_id, self.november)
        self._rebuild(self.november)
        self.assertAlmostEqual(repair.em, 3.6)
        repaired = self._day(b, D6)
        self.assertAlmostEqual(repaired.em_repair, 3.6)
        self.assertAlmostEqual(repaired.em_gross, 3.6)
        self.assertAlmostEqual(self._day(a, D5).dd, 3.6)
        self.assertAlmostEqual(attribution.repaired_qty, 3)
        self.assertAlmostEqual(attribution.open_qty, 0)

    def test_fail(self):
        b = self.worker_b
        attribution = self._found()
        repair = self._repair(attribution, b, 3)
        self._decide(repair, "fail", D6)
        self._rebuild(self.november)
        self.assertAlmostEqual(repair.em, 0)
        self.assertEqual(repair.ie_date, D6)
        self.assertFalse(self.env["ie.worker.day"].search([("employee_id", "=", b.id)]))
        self.assertEqual(attribution.failures, 1)
        self.assertAlmostEqual(attribution.open_qty, 3)
        self.assertTrue(self._repair(attribution, self.worker_x, 3))

    def test_only_qc_decides(self):
        repair = self._repair(self._found(), self.worker_b, 3)
        as_leader = self._qc(repair, self.ie_leader)
        for action in ("action_ie_pass", "action_ie_fail", "action_ie_partial"):
            with self.subTest(action=action), self.assertRaises(AccessError):
                getattr(as_leader, action)()
        self._qc(repair).action_ie_pass()
        self.assertEqual(repair.result, "pass")
        with self.assertRaises(AccessError):
            as_leader.action_ie_reset()

    def test_pending_reserves(self):
        attribution = self._found()
        first = self._repair(attribution, self.worker_b, 3)
        with self.assertRefused("6 pieces.*the defect has 3"):
            self._repair(attribution, self.worker_x, 3)
        self._qc(first, self.ie_leader).qty = 2
        with self.assertRefused("4 pieces.*the defect has 3"):
            self._qc(first, self.ie_leader).qty = 4
        self.assertAlmostEqual(attribution.open_qty, 1)
        # the open pieces, found by coupon
        domain = [("open_qty", ">", 0), ("inspection_id.state", "in", ("waiting", "failed"))]
        coupon = attribution.bundle_id._mes_coupon(self.op_side)
        for user in (self.qc_user, self.ie_leader):
            found = self._as(user)["ie.defect.attribution"].search(
                [*domain, ("coupon", "=", coupon)]
            )
            self.assertEqual(found.ids, attribution.ids)
        Attribution = self.env["ie.defect.attribution"]
        other = attribution.bundle_id._mes_coupon(self.op_hem_s)
        self.assertFalse(Attribution.search([("coupon", "=", other)]))
        self.assertFalse(Attribution.search([("coupon", "=", "not a coupon")]))
        self._repair(attribution, self.worker_x, 1)
        self.assertFalse(Attribution.search([*domain, ("coupon", "=", coupon)]))

    def test_own_repair(self):
        a = self.worker_a
        self._credited(a, D5)
        self._decide(self._repair(self._found(), a, 3), "pass", D5)
        self._rebuild(self.november)
        day = self._day(a, D5)
        self.assertAlmostEqual(day.dd, 3.6)
        self.assertAlmostEqual(day.em_repair, 3.6)
        self.assertAlmostEqual(day.em_production, 24.0)
        self.assertAlmostEqual(day.em_net, 24.0)

    def test_partly_passed(self):
        attribution = self._found()
        repair = self._repair(attribution, self.worker_b, 3)
        Partial = self._as(self.qc_user)["ie.repair.partial"]
        self.assertEqual(self._qc(repair).action_ie_partial()["res_model"], "ie.repair.partial")
        for refused in (0, 3):
            with self.assertRefused("fewer pieces than the repair's 3"):
                Partial.create({"repair_id": repair.id, "qty_passed": refused}).action_confirm()
        Partial.create({"repair_id": repair.id, "qty_passed": 2}).action_confirm()
        failed = attribution.repair_ids - repair
        self.assertEqual((repair.result, repair.qty), ("pass", 2))
        self.assertEqual((failed.result, failed.qty), ("fail", 1))
        self.assertEqual(failed.employee_id, self.worker_b)
        self._rebuild(self.november)
        self.assertAlmostEqual(repair.em, 2.4)
        self.assertAlmostEqual(failed.em, 0)
        self.assertAlmostEqual(attribution.repaired_qty, 2)
        self.assertEqual(attribution.failures, 1)
        self.assertAlmostEqual(attribution.open_qty, 1)

    def test_operation_needed(self):
        a, b = self.worker_a, self.worker_b
        bundle = self._credited(a, D4)
        no_operation = self._defect(bundle, False, 2, D5, responsibility="material")
        self.assertAlmostEqual(no_operation.open_qty, 2)
        with self.assertRefused("names no operation"):
            self._repair(no_operation, b, 1)
        material = self._defect(bundle, self.op_side, 2, D5, responsibility="material")
        self._decide(self._repair(material, b, 2), "pass", D6)
        self._rebuild(self.november)
        self.assertFalse(material.employee_id)
        self.assertAlmostEqual(self._day(a, D5).dd, 0)
        self.assertAlmostEqual(self._day(b, D6).em_repair, 2.4)

    def test_after_confirmation(self):
        bundle = self._credited(self.worker_a, D4)
        inspection = self._inspect(bundle.production_id, {self.question_seam: 3})
        attribution = self._attribute(inspection, bundle, self.op_side, 3)
        with self.assertRefused("Confirm the inspection"):
            self._repair(attribution, self.worker_b, 3)
        self._qc(inspection).action_confirm()
        repair = self._repair(attribution, self.worker_b, 3)
        # its result does not wait for the approval, but counts nothing before it
        self._decide(repair, "pass", D5)
        self.assertEqual(repair.result, "pass")
        self.assertFalse(repair.ie_date)
        self._conclude_waiting(inspection, D5)
        self.assertEqual(repair.ie_date, D5)

    def test_result_corrected(self):
        b = self.worker_b
        attribution = self._found()
        repair = self._repair(attribution, b, 3)
        self._decide(repair, "pass", D6)
        self._rebuild(self.november)
        self.assertAlmostEqual(self._day(b, D6).em_repair, 3.6)
        self._qc(repair).action_ie_reset()
        self.assertEqual(repair.result, "pending")
        self.assertFalse(repair.decided_by_id or repair.decided_at or repair.ie_date)
        self.assertFalse(repair.ie_period_id)
        self._decide(repair, "fail", D6)
        self._rebuild(self.november)
        self.assertFalse(self._day(b, D6))
        self.assertAlmostEqual(attribution.repaired_qty, 0)
        # another repair has taken the pieces: the failed one cannot take them back
        self._repair(attribution, self.worker_x, 2)
        with self.assertRefused("5 pieces"):
            self._qc(repair).action_ie_reset()
        self.assertEqual(repair.result, "fail")

    def test_inspection_held(self):
        bundle = self._credited(self.worker_a, D4)
        inspection = self._inspect(bundle.production_id, {self.question_seam: 3})
        attribution = self._attribute(inspection, bundle, self.op_side, 3)
        self._qc(inspection).action_confirm()
        repair = self._repair(attribution, self.worker_b, 3)
        manager = self._qc(inspection, self.qc_manager)
        with self.assertRefused("has repairs"):
            manager.action_cancel()
        # its approval goes through
        self._conclude_waiting(inspection, D5)
        self.assertEqual(inspection.state, "failed")
        for result in ("pending", "fail"):
            if result == "fail":
                self._decide(repair, "fail", D6)
            for action in ("action_cancel", "action_draft", "action_approve"):
                with self.subTest(result=result, action=action), self.assertRefused("has repairs"):
                    getattr(manager, action)()
        self._qc(repair).action_ie_reset()
        self._qc(repair).unlink()
        manager.action_cancel()
        self.assertEqual(inspection.state, "canceled")

    def test_closed_period(self):
        bundle = self._credited(self.worker_a, SEPT_7)
        attribution = self._defect(bundle, self.op_side, 3, SEPT_8)
        repair = self._repair(attribution, self.worker_b, 3)
        self._decide(repair, "pass", SEPT_8)
        september = self._close(self._period(SEPT_7))
        self.assertEqual(september.state, "closed")
        self.assertAlmostEqual(self._day(self.worker_b, SEPT_8).em_repair, 3.6)
        with self.assertRefused("closed IE period 2026-09"):
            self._qc(repair).action_ie_reset()
        with self.assertRefused("cannot be changed or deleted"):
            self._qc(repair).unlink()
        self.assertEqual(repair.result, "pass")
        self.assertAlmostEqual(repair.em, 3.6)

    def test_pending_over_close(self):
        bundle = self._credited(self.worker_a, SEPT_7)
        attribution = self._defect(bundle, self.op_side, 3, SEPT_8)
        repair = self._repair(attribution, self.worker_b, 3)
        self.assertEqual(self._close(self._period(SEPT_7)).state, "closed")
        self.assertEqual(repair.result, "pending")
        # a later SAM does not reach the defect of a closed period
        self._version(self.m_side, D(2026, 11, 1), 1.30, "method_change")
        self._decide(repair, "pass", D5)
        self.assertEqual(repair.ie_period_id, self.november)
        self._rebuild(self.november)
        self.assertAlmostEqual(self._day(self.worker_b, D5).em_repair, 3.6)

    def test_who_edits(self):
        attribution = self._found()
        repair = self._repair(attribution, self.worker_b, 2)
        self._qc(repair, self.ie_leader).employee_id = self.worker_x.id
        self.assertEqual(repair.employee_id, self.worker_x)
        with self.assertRefused("Only the person who recorded"):
            self._qc(repair, self.ie_leader_2).qty = 1
        with self.assertRefused("Only the person who recorded"):
            self._qc(repair, self.ie_leader_2).unlink()
        self._qc(repair).qty = 1
        self.assertAlmostEqual(repair.qty, 1)
        for vals in ({"result": "pass"}, {"decided_at": "2026-11-05 08:00:00"}):
            with self.subTest(vals=vals), self.assertRefused("changes only through"):
                self._qc(repair).write(vals)
        # the context key alone opens nothing
        with self.assertRefused("changes only through"):
            self._qc(repair).with_context(ie_repair_action=True).write({"result": "pass"})
        asked = self._as(self.qc_user)["ie.repair"].create(
            {
                "attribution_id": attribution.id,
                "employee_id": self.worker_b.id,
                "qty": 1,
                "result": "pass",
            }
        )
        self.assertEqual(asked.result, "pending")
        self._decide(repair, "pass", D6)
        for user in (self.ie_leader, self.qc_user, self.qc_manager):
            with self.subTest(user=user.login), self.assertRefused("cannot be changed or deleted"):
                self._qc(repair, user).qty = 2
        # an IE user reads repairs and records none
        self.assertEqual(self._qc(asked, self.ie_user).result, "pending")
        with self.assertRaises(AccessError):
            self._repair(attribution, self.worker_b, 1, user=self.ie_user)

    def test_badge(self):
        self.assertFalse(self.qc_user.has_group("hr.group_hr_user"))
        b, x = self.worker_b, self.worker_x
        attribution = self._found()
        Repair = self._as(self.qc_user)["ie.repair"]
        vals = {"attribution_id": attribution.id, "qty": 1}
        repair = Repair.create(dict(vals, badge=b.barcode))
        self.assertEqual(repair.employee_id.id, b.id)
        repair.write({"badge": x.barcode})
        self.assertEqual(repair.employee_id.id, x.id)
        in_form = Repair.new(dict(vals, badge=b.barcode))
        in_form._onchange_badge()
        self.assertEqual(in_form.employee_id.id, b.id)
        self.assertFalse(in_form.badge)
        # a worker chosen by name stands, whatever was scanned before
        chosen = Repair.create(dict(vals, badge=b.barcode, employee_id=x.id))
        self.assertEqual(chosen.employee_id.id, x.id)
        company_2 = self.env["res.company"].create({"name": "IE Repair Co 2"})
        stranger = (
            self.env["hr.employee"]
            .with_company(company_2)
            .create(
                {"name": "Stranger", "company_id": company_2.id, "barcode": f"{self.prefix.upper()}ZZ"}
            )
        )
        for unknown in ("UNKNOWN0", stranger.barcode):
            with self.subTest(badge=unknown), self.assertRefused("Unknown badge"):
                Repair.create(dict(vals, badge=unknown))
        in_form = Repair.new(dict(vals, badge="UNKNOWN0"))
        self.assertIn("warning", in_form._onchange_badge())

    def test_batch(self):
        first = self._repair(self._found(), self.worker_b, 3)
        second = self._repair(self._found(), self.worker_x, 3)
        decided = self._repair(self._found(), self.worker_y, 3)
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
        self._decide(self._repair(attribution, b, 2), "pass", D5)
        self._rebuild(self.november)
        day = self._day(b, D5)
        self.assertAlmostEqual(day.em_production, 24.0)
        self.assertAlmostEqual(day.em_repair, 1.8)
        self.assertAlmostEqual(day.em_gross, 25.8)
        self.assertAlmostEqual(day.em_net, 25.8)
        self.assertAlmostEqual(day.qty, 20)
        families = self._families(day)
        self.assertAlmostEqual(families[self.fam_hem].em_repair, 1.8)
        self.assertAlmostEqual(families[self.fam_hem].em_gross, 1.8)
        self.assertAlmostEqual(families[self.fam_hem].qty, 0)
        self.assertAlmostEqual(families[self.fam_hem].nam_share, 0)
        self.assertAlmostEqual(families[self.fam_seam].em_gross, 24.0)
        self.assertAlmostEqual(families[self.fam_seam].nam_share, day.nam, places=3)

    def test_repair_only_day(self):
        b = self.worker_b
        attribution = self._found(line=self.line_2)
        self._decide(self._repair(attribution, b, 3), "pass", D6)
        self._rebuild(self.november)
        day = self._day(b, D6)
        self.assertEqual(day.line_id, self.line_2)
        self.assertAlmostEqual(day.em_production, 0)
        self.assertAlmostEqual(day.nam, 480)
        self.assertEqual(day.family_line_ids.family_id, self.fam_seam)
        self.assertAlmostEqual(day.family_line_ids.nam_share, 480, places=3)
        # in scope: the other days of the period have their paid minutes too
        self.assertAlmostEqual(self._day(b, D5).nam, 480)

    def test_sam_follows(self):
        attribution = self._found()
        repair = self._repair(attribution, self.worker_b, 3)
        self._decide(repair, "pass", D6)
        self._rebuild(self.november)
        self.assertAlmostEqual(repair.em, 3.6)
        self._version(self.m_side, D(2026, 11, 1), 1.30, "standard_error")
        self._rebuild(self.november)
        self.assertAlmostEqual(attribution.dd, 3.9)
        self.assertAlmostEqual(repair.em, 3.9)
        self.assertAlmostEqual(self._day(self.worker_b, D6).em_repair, 3.9)

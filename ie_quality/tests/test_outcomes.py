# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import AccessError
from odoo.tests import tagged

from ..models.ie_defect_attribution import NOT_CLOSING_CODES
from .common import D, IeQualityCommon

D4 = D(2026, 11, 4)
D5 = D(2026, 11, 5)  # Thursday
D6 = D(2026, 11, 6)
SEPT_7 = D(2026, 9, 7)
SEPT_8 = D(2026, 9, 8)


@tagged("post_install", "-at_install")
class TestOutcomes(IeQualityCommon):
    """Spec §6.7: every attributed defect ends repaired, or closed with a usage decision."""

    def setUp(self):
        super().setUp()
        self._start(D(2026, 9, 1))
        self.november = self._period(D5)

    def _disposition(self, code):
        return self.env["qms.disposition"].search([("code", "=", code)])

    def _close_defects(self, attributions, code="scrap"):
        """Closed by the QC user through the wizard, as from the button."""
        action = self._qc(attributions).action_ie_close()
        wizard = (
            self._as(self.qc_user)["ie.defect.close"]
            .with_context(**action["context"])
            .create({"disposition_id": self._disposition(code).id})
        )
        self.assertEqual(wizard.attribution_ids.ids, attributions.ids)
        wizard.action_confirm()

    def test_counts_from_approval(self):
        a, b = self.worker_a, self.worker_b
        bundle = self._credited(a, D4)
        inspection = self._inspect(bundle.production_id, {self.question_seam: 3})
        attribution = self._attribute(inspection, bundle, self.op_side, 3)
        self._qc(inspection).action_confirm()
        repair = self._repair(attribution, b)
        self._decide(repair, "pass", D5)
        self.assertEqual(repair.result, "pass")
        self.assertFalse(repair.ie_date or repair.ie_period_id)
        self._rebuild(self.november)
        self.assertFalse(self.env["ie.worker.day"].search([("employee_id", "=", b.id)]))
        self.assertAlmostEqual(self._day(a, D5).dd, 0)
        self._conclude_waiting(inspection, D6)
        self.assertEqual((attribution.ie_date, repair.ie_date), (D6, D6))
        self.assertEqual(repair.ie_period_id, self.november)
        self._rebuild(self.november)
        self.assertAlmostEqual(self._day(a, D6).dd, 3.6)
        self.assertAlmostEqual(self._day(b, D6).em_repair, 3.6)
        # after the approval, a result counts on its own day
        later = self._repair(self._found(), b)
        self._decide(later, "pass", D6)
        self.assertEqual((later.attribution_id.ie_date, later.ie_date), (D5, D6))

    def test_status(self):
        attribution = self._found()
        self.assertEqual(attribution.status, "open")
        repair = self._repair(attribution, self.worker_b)
        self.assertEqual(attribution.status, "repair")
        self._decide(repair, "fail", D6)
        self.assertEqual(attribution.status, "open")
        again = self._repair(attribution, self.worker_b)
        self.assertEqual(attribution.status, "repair")
        rest = self._partly(again, 2)
        self.assertEqual((again.result, rest.result), ("pass", "fail"))
        self.assertEqual(attribution.status, "open")
        last = self._repair(attribution, self.worker_x)
        self.assertAlmostEqual(last.qty, 1)
        self.assertEqual(attribution.status, "repair")
        self._decide(last, "pass", D6)
        self.assertEqual(attribution.status, "repaired")

    def test_close_without_repair(self):
        a = self.worker_a
        attribution = self._found()
        repair = self._repair(attribution, self.worker_b)
        self._partly(repair, 2)
        self._close_defects(attribution)
        self.assertEqual(attribution.status, "closed")
        self.assertEqual(attribution.disposition_id.code, "scrap")
        self.assertEqual(attribution.disposition_by_id, self.qc_user)
        self.assertTrue(attribution.disposition_at)
        self.assertAlmostEqual(attribution.repaired_qty, 2)
        self.assertAlmostEqual(attribution.closed_qty, 1)
        self.assertAlmostEqual(attribution.open_qty, 0)
        self._rebuild(self.november)
        self.assertAlmostEqual(self._day(a, D5).dd, 3.6)
        self.assertAlmostEqual(repair.em, 2.4)
        # a defect without an operation cannot be repaired, but closes the same way
        bundle = self._credited(a, D4)
        no_operation = self._defect(bundle, False, 2, D5, responsibility="material")
        self.assertEqual(no_operation.status, "open")
        self._close_defects(no_operation, "return_supplier")
        self.assertEqual(no_operation.status, "closed")
        self.assertAlmostEqual(no_operation.closed_qty, 2)

    def test_close_refused(self):
        pending, repaired, fine = self._found(), self._found(), self._found()
        self._repair(pending, self.worker_b)
        self._decide(self._repair(repaired, self.worker_x), "pass", D6)
        with self.assertRefused("pending repairs first"):
            self._close_defects(pending)
        with self.assertRefused("no open pieces"):
            self._close_defects(repaired)
        with self.assertRefused("no open pieces"):
            self._qc(fine | repaired)._ie_close(self._disposition("scrap"))
        self.assertFalse(fine.disposition_id)
        bundle = self._credited(self.worker_a, D4)
        inspection = self._inspect(bundle.production_id, {self.question_seam: 3})
        unconfirmed = self._attribute(inspection, bundle, self.op_side, 3)
        with self.assertRefused("Confirm the inspection"):
            self._close_defects(unconfirmed)
        # several at once
        other = self._found()
        self._close_defects(fine | other)
        self.assertEqual((fine | other).mapped("status"), ["closed", "closed"])

    def test_closed_defect(self):
        attribution = self._found()
        failed = self._repair(attribution, self.worker_b)
        self._decide(failed, "fail", D6)
        self._close_defects(attribution, "downgrade")
        self.assertEqual(self._repair_scan(attribution, self.worker_x).result, "review")
        with self.assertRefused("closed: reopen it first"):
            self._qc(failed).action_ie_reset()
        self.assertEqual(failed.result, "fail")
        self._qc(attribution).action_ie_reopen()
        self.assertFalse(
            attribution.disposition_id or attribution.disposition_by_id or attribution.disposition_at
        )
        self.assertEqual(attribution.status, "open")
        self.assertAlmostEqual(attribution.open_qty, 3)
        self._qc(failed).action_ie_reset()
        self.assertEqual(failed.result, "pending")

    def test_close_access(self):
        self.assertFalse(self.qc_user.has_group("mgmtsystem.group_mgmtsystem_viewer"))
        attribution = self._found()
        with self.assertRaises(AccessError):
            self._qc(attribution, self.ie_leader).action_ie_close()
        scrap = self._disposition("scrap")
        with self.assertRefused("not entered"):
            self._qc(attribution).write({"disposition_id": scrap.id})
        self._close_defects(attribution)
        self.env.invalidate_all()
        # both see the decision, only QC changes it
        for user in (self.ie_leader, self.qc_user):
            self.assertEqual(self._qc(attribution, user).disposition_id.name, scrap.name)
        with self.assertRaises(AccessError):
            self._qc(attribution, self.ie_leader).action_ie_reopen()
        self._qc(attribution).action_ie_reopen()
        self.assertEqual(attribution.status, "open")
        # the decisions offered
        domain = self.env["ie.defect.close"]._fields["disposition_id"].domain
        offered = self._as(self.qc_user)["qms.disposition"].search(domain).mapped("code")
        self.assertIn("downgrade", offered)
        self.assertFalse(set(NOT_CLOSING_CODES) & set(offered))
        with self.assertRefused("decision that ends the defect"):
            self._qc(attribution)._ie_close(self._disposition("accept_rework"))
        # an upgrade does not add the seconds decision twice, nor bring back an archived one
        Disposition = self.env["qms.disposition"].with_context(active_test=False)
        self._disposition("downgrade").active = False
        self.env["qms.disposition"]._ie_ensure_downgrade()
        self.assertEqual(Disposition.search_count([("code", "=", "downgrade")]), 1)

    def test_by_operation(self):
        # D13: QC reads defects by operation, without workers
        bundle = self._credited(self.worker_a, D4)
        self._begin(self.worker_a, self.op_hem_s, bundle, self._local(D4, 10))
        first = self._defect(bundle, self.op_side, 3, D5)
        self._defect(bundle, self.op_hem_s, 1, D5)
        self._defect(bundle, self.op_side, 2, D5)
        Attribution = self._as(self.qc_user)["ie.defect.attribution"]
        groups = Attribution._read_group(
            [("bundle_id", "=", bundle.id)], ["operation_id", "defect_code_id"], ["qty:sum"]
        )
        by_operation = {(operation.id, code.id): qty for operation, code, qty in groups}
        code = first.defect_code_id.id
        self.assertEqual(by_operation, {(self.op_side.id, code): 5, (self.op_hem_s.id, code): 1})
        action = self.env.ref("ie_quality.action_ie_defect_follow_up")
        self.assertEqual(action.view_ids.mapped("view_mode"), ["list", "pivot", "graph"])
        for view in action.view_ids.view_id:
            for hidden in ('name="employee_id"', 'name="dd"'):
                self.assertNotIn(hidden, view.arch_db, view.name)

    def test_decision_and_inspection(self):
        attribution = self._found()
        self._close_defects(attribution)
        manager = self._qc(attribution.inspection_id, self.qc_manager)
        manager.action_cancel()
        self.assertEqual(attribution.inspection_id.state, "canceled")
        self.assertFalse(attribution.disposition_id or attribution.disposition_by_id)
        # in a closed period: no figure depends on the decision
        a = self.worker_a
        bundle = self._credited(a, SEPT_7)
        frozen = self._defect(bundle, self.op_side, 3, SEPT_8)
        self.assertEqual(self._close(self._period(SEPT_7)).state, "closed")
        self._close_defects(frozen)
        self.assertEqual(frozen.status, "closed")
        self.assertAlmostEqual(frozen.dd, 3.6)
        self.assertEqual((frozen.employee_id, frozen.ie_date), (a, SEPT_8))
        self.assertAlmostEqual(self._day(a, SEPT_8).dd, 3.6)
        self._qc(frozen).action_ie_reopen()
        self.assertEqual(frozen.status, "open")

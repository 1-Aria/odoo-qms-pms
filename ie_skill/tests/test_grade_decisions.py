# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from freezegun import freeze_time

from odoo.exceptions import AccessError
from odoo.tests import tagged

from .common import D, IeSkillCommon

OCT = D(2026, 10, 1)
NOV = D(2026, 11, 1)
DEC = D(2026, 12, 1)
NOON_5_NOV = "2026-11-05 05:00:00"
NOON_3_DEC = "2026-12-03 05:00:00"


@tagged("post_install", "-at_install")
class TestGradeDecisions(IeSkillCommon):
    def _proposed(self, worker, grade="G1", families=None):
        """October closed with a proposal: by default G1 with two proven families, so G2 for November."""
        self._credited(worker, D(2026, 10, 15))
        self._prove(worker, *(families or (self.fam_seam, self.fam_hem)))
        self._ensure(worker, OCT, grade)

    def _downgraded(self, worker):
        """October closed with G2 approved and one proven family: a downgrade to G1."""
        self._proposed(worker, "G2", (self.fam_seam,))

    def _approve_grades(self, records, user=None):
        self._as(user or self.ie_engineer)["ie.worker.period"].browse(records.ids).action_ie_approve()

    def _decide_grade(self, record, method, user=None, **vals):
        """Through the button's wizard, as from the form."""
        env = self._as(user or self.ie_engineer)
        action = getattr(env["ie.worker.period"].browse(record.id), method)()
        env["ie.grade.decide"].with_context(**action["context"]).create(vals).action_confirm()

    def _reject_grade(self, record, reason="One good month only", user=None):
        self._decide_grade(record, "action_ie_reject", user, reason=reason)

    def _set_grade(self, worker, grade, reason="Tested on the line", user=None):
        """Through the menu's wizard."""
        self._as(user or self.ie_engineer)["ie.grade.decide"].create(
            {"employee_id": worker.id, "grade": grade, "reason": reason}
        ).action_confirm()

    @freeze_time(NOON_5_NOV)
    def test_approve(self):
        # TC-SK-08
        b = self.worker_b
        self._proposed(b)
        self._skill_close(OCT)
        november = self._record(b, NOV)
        self.assertEqual((november.proposal, november.proposal_grade), ("upgrade", "G2"))
        self._approve_grades(november)
        self.assertEqual(november.grade, "G2")
        self.assertFalse(november.proposal)
        self.assertFalse(november.proposal_grade)
        decision = november.decision_ids
        self.assertEqual(
            (decision.kind, decision.grade_from, decision.grade_to), ("approve", "G1", "G2")
        )
        self.assertEqual(decision.decided_by_id, self.ie_engineer)
        self.assertEqual(str(decision.decided_at), NOON_5_NOV)
        self.assertEqual(self._record(b, OCT).grade, "G1")
        self._skill_close(NOV)
        december = self._record(b, DEC)
        self.assertEqual(december.grade, "G2")
        self.assertFalse(december.proposal)

    @freeze_time(NOON_5_NOV)
    def test_reject_again(self):
        # TC-SK-08
        b = self.worker_b
        self._proposed(b)
        self._skill_close(OCT)
        november = self._record(b, NOV)
        self._reject_grade(november)
        self.assertEqual(november.grade, "G1")
        self.assertFalse(november.proposal)
        decision = november.decision_ids
        self.assertEqual((decision.kind, decision.grade_from, decision.grade_to), ("reject", "G1", "G2"))
        self.assertEqual(decision.reason, "One good month only")
        self._skill_close(NOV)
        december = self._record(b, DEC)
        self.assertEqual((december.grade, december.proposal_grade), ("G1", "G2"))
        with freeze_time(NOON_3_DEC):
            self._reject_grade(december, "Again")
        self.assertEqual(december.history_ids.mapped("reason"), ["Again", "One good month only"])

    @freeze_time(NOON_5_NOV)
    def test_downgrade_decided(self):
        # TC-SK-09
        a, b = self.worker_a, self.worker_b
        self._downgraded(a)
        self._downgraded(b)
        self._skill_close(OCT)
        for worker in (a, b):
            self.assertEqual(self._record(worker, NOV).proposal, "downgrade")
        self._reject_grade(self._record(a, NOV))
        self._approve_grades(self._record(b, NOV))
        self.assertEqual(self._record(a, NOV).grade, "G2")
        self.assertEqual(self._record(b, NOV).grade, "G1")

    @freeze_time(NOON_5_NOV)
    def test_set_by_hand(self):
        # TC-SK-13
        b, y = self.worker_b, self.worker_y
        self._proposed(b)
        self._skill_close(OCT)
        november = self._record(b, NOV)
        self._decide_grade(november, "action_ie_set_grade", grade="G3", reason="Tested")
        self.assertEqual(november.grade, "G3")
        self.assertFalse(november.proposal)
        self._set_grade(b, "G2")
        self.assertEqual(november.grade, "G2")
        self.assertEqual(november.decision_ids.mapped("kind"), ["manual", "manual"])
        with self.assertRefused("already has grade G2"):
            self._set_grade(b, "G2")
        with self.assertRefused("reason"):
            self._set_grade(b, "G4", reason="  ")
        # a worker without a record gets one
        self.assertFalse(self._record(y, NOV))
        self._set_grade(y, "G2")
        self.assertEqual(self._record(y, NOV).grade, "G2")
        self.assertFalse(self._record(y, OCT))
        y.active = False
        with self.assertRefused("active workers"):
            self._set_grade(y, "G3")

    def test_two_open_months(self):
        # TC-SK-13
        b, y = self.worker_b, self.worker_y
        self._proposed(b)
        self._skill_close(OCT)
        self._ensure(y, NOV)
        self._credited(y, D(2026, 11, 10))
        november = self._record(b, NOV)
        with freeze_time(NOON_3_DEC):
            self._approve_grades(november)
            self._decide_grade(self._record(y, NOV), "action_ie_set_grade", grade="G3", reason="Tested")
        for worker, grade in ((b, "G2"), (y, "G3")):
            self.assertEqual(self._record(worker, NOV).grade, "G1")
            self.assertEqual(self._record(worker, DEC).grade, grade)
            self.assertFalse(self._record(worker, NOV).decision_ids)
        self.assertFalse(november.proposal)
        self._skill_close(NOV)
        self.assertEqual(self._record(b, NOV).grade, "G1")
        self.assertEqual(self._record(b, DEC).grade, "G2")
        self.assertEqual(self._record(y, DEC).grade, "G3")

    @freeze_time(NOON_5_NOV)
    def test_batch_approve(self):
        a, b, x = self.worker_a, self.worker_b, self.worker_x
        self._proposed(a)
        self._proposed(b)
        self._credited(x, D(2026, 10, 15))
        self._ensure(x, OCT)
        self._skill_close(OCT)
        proposed = self._record(a, NOV) | self._record(b, NOV)
        with self.assertRefused("no proposal"):
            self._approve_grades(proposed | self._record(x, NOV))
        self.assertEqual(proposed.mapped("grade"), ["G1", "G1"])
        self.assertEqual(proposed.mapped("proposal"), ["upgrade", "upgrade"])
        self._approve_grades(proposed)
        self.assertEqual(proposed.mapped("grade"), ["G2", "G2"])

    @freeze_time(NOON_5_NOV)
    def test_closed_record(self):
        # TC-SK-14
        b = self.worker_b
        self._proposed(b)
        self._skill_close(OCT)
        october = self._record(b, OCT)
        october.write({"proposal": "upgrade", "proposal_grade": "G2"})
        with self.assertRefused("closed"):
            self._approve_grades(october)
        with self.assertRefused("closed"):
            self._reject_grade(october)
        with self.assertRefused("closed"):
            self._decide_grade(october, "action_ie_set_grade", grade="G3", reason="Tested")
        self.assertEqual(october.grade, "G1")
        self.assertFalse(october.decision_ids)
        self.assertEqual(self._record(b, NOV).grade, "G1")

    @freeze_time(NOON_3_DEC)
    def test_while_closing(self):
        b = self.worker_b
        self._proposed(b)
        self._skill_close(OCT)
        self._set_state(NOV, "closing")
        with self.assertRefused("being closed"):
            self._approve_grades(self._record(b, NOV))
        with self.assertRefused("being closed"):
            self._set_grade(b, "G3")
        self._set_state(NOV, "closed")
        self._set_grade(b, "G3")
        self.assertEqual(self._record(b, DEC).grade, "G3")

    @freeze_time(NOON_5_NOV)
    def test_only_engineers(self):
        b = self.worker_b
        self._proposed(b)
        self._skill_close(OCT)
        november = self._record(b, NOV)
        for user in (self.ie_user, self.ie_leader):
            for action in (
                lambda: self._approve_grades(november, user),
                lambda: self._reject_grade(november, user=user),
                lambda: self._decide_grade(november, "action_ie_set_grade", user, grade="G3", reason="Tested"),
                lambda: self._set_grade(b, "G3", user=user),
            ):
                with self.assertRaises(AccessError):
                    action()
        self.assertEqual((november.grade, november.proposal), ("G1", "upgrade"))
        self._approve_grades(november)
        self.assertEqual(november.grade, "G2")

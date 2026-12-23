# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import D, IeSkillCommon

SEPT = D(2026, 9, 1)
OCT = D(2026, 10, 1)
NOV = D(2026, 11, 1)
DEC = D(2026, 12, 1)
JAN = D(2027, 1, 1)


@tagged("post_install", "-at_install")
class TestSkillClose(IeSkillCommon):
    # ------------------------------------------------------------------
    # Evaluation (D2)
    # ------------------------------------------------------------------

    def test_family_efficiency(self):
        # TC-SK-01: worker B's month
        b = self.worker_b
        self._skill_day(
            b,
            D(2026, 10, 15),
            {
                self.fam_hem: (6300, 7813.6, 7000, 0, 0),
                self.fam_sleeve: (2660, 4366.4, 1900, 56, 40),
            },
        )
        self._skill_close(OCT)
        hem = self._evaluation(b, self.fam_hem, OCT)
        self.assertAlmostEqual(hem.efficiency, 80.6, places=1)
        self.assertAlmostEqual(hem.defect_rate, 0)
        self.assertEqual(hem.result, "proven")
        sleeve = self._evaluation(b, self.fam_sleeve, OCT)
        self.assertAlmostEqual(sleeve.efficiency, 59.6, places=1)
        self.assertAlmostEqual(sleeve.defect_rate, 2.11, places=2)
        self.assertAlmostEqual(sleeve.em_net, 2604)
        self.assertEqual(sleeve.result, "below")
        self.assertEqual(self._skill(b, self.fam_hem).result, "proven")
        self.assertEqual(self._skill(b, self.fam_hem).proven, 1)
        self.assertEqual(self._skill(b, self.fam_sleeve).result, "below")
        self.assertEqual(self._skill(b, self.fam_sleeve).result_date, D(2026, 10, 31))

    def test_window(self):
        # 60 days ending on 30 November: from 2 October
        a = self.worker_a
        self._skill_day(a, D(2026, 10, 1), {self.fam_seam: (700, 700, 500, 0, 0)})
        self._skill_day(a, D(2026, 10, 2), {self.fam_seam: (650, 650, 500, 0, 0)})
        self._skill_close(NOV)
        evaluation = self._evaluation(a, self.fam_seam, NOV)
        self.assertEqual((evaluation.window_from, evaluation.window_to), (D(2026, 10, 2), D(2026, 11, 30)))
        self.assertAlmostEqual(evaluation.volume, 650)

    def test_exact_criteria(self):
        a = self.worker_a
        self._skill_day(a, D(2026, 10, 15), {self.fam_seam: (600, 750, 200, 0, 3)})
        self._skill_close(OCT)
        evaluation = self._evaluation(a, self.fam_seam, OCT)
        self.assertAlmostEqual(evaluation.efficiency, 80)
        self.assertAlmostEqual(evaluation.defect_rate, 1.5)
        self.assertEqual(evaluation.result, "proven")

    def test_not_evaluated(self):
        # TC-SK-07
        a, b = self.worker_a, self.worker_b
        self._prove(a, self.fam_seam, self.fam_hem)
        self._skill_day(
            a,
            D(2026, 10, 15),
            {self.fam_seam: (500, 1250, 400, 0, 0), self.fam_hem: (900, 1800, 0, 0, 0)},
        )
        self._skill_day(b, D(2026, 10, 15), {self.fam_seam: (500, 555, 400, 0, 0)})
        self._skill_close(OCT)
        for worker, family in ((a, self.fam_seam), (a, self.fam_hem), (b, self.fam_seam)):
            self.assertEqual(self._evaluation(worker, family, OCT).result, "not_evaluated")
        self.assertEqual(self._skill(a, self.fam_seam).result, "proven")
        self.assertEqual(self._skill(a, self.fam_hem).result, "proven")
        self.assertFalse(self._skill(b, self.fam_seam))

    def test_defect_rate_gate(self):
        # TC-SK-11
        a, b = self.worker_a, self.worker_b
        self._prove(a, self.fam_seam)
        for worker in (a, b):
            self._skill_day(worker, D(2026, 10, 15), {self.fam_seam: (3000, 3125, 2500, 0, 50)})
        self._skill_close(OCT)
        for worker in (a, b):
            self.assertAlmostEqual(self._evaluation(worker, self.fam_seam, OCT).efficiency, 96)
            self.assertEqual(self._skill(worker, self.fam_seam).result, "below")

    def test_not_skill_evaluated(self):
        # TC-SK-04
        a = self.worker_a
        self._skill_day(
            a,
            D(2026, 10, 15),
            {self.fam_collar: (4500, 7200, 1000, 0, 0), self.fam_button: (3400, 4800, 2000, 0, 0)},
        )
        self._skill_close(OCT)
        self.assertAlmostEqual(self._evaluation(a, self.fam_collar, OCT).efficiency, 62.5)
        self.assertFalse(self._evaluation(a, self.fam_button, OCT))
        self.assertFalse(self._skill(a, self.fam_button))

    def test_result_kept(self):
        # TC-SK-10: other work does not lower a proven family
        a = self.worker_a
        self._credited(a, D(2026, 10, 15))
        self._prove(a, self.fam_collar, self.fam_hem)
        self._ensure(a, OCT, "G2")
        self._skill_day(a, D(2026, 10, 15), {self.fam_hem: (900, 1000, 800, 0, 0)})
        self._skill_close(OCT)
        self.assertEqual(self._skill(a, self.fam_collar).result, "proven")
        november = self._record(a, NOV)
        self.assertEqual((november.grade, november.profile_grade), ("G2", "G2"))
        self.assertFalse(november.proposal)

    # ------------------------------------------------------------------
    # Grades and proposals (D4, D5)
    # ------------------------------------------------------------------

    def test_grades(self):
        # TC-SK-12
        five = (self.fam_placket, self.fam_collar, self.fam_sleeve, self.fam_pocket, self.fam_cuff)
        cases = (
            (self.worker_a, (self.fam_seam, self.fam_hem), "G2"),
            (self.worker_b, (self.fam_hem,), "G1"),
            (self.worker_x, (*five, self.fam_hem, self.fam_button), "G4"),
            (self.worker_y, five, "G3"),
            (self.worker_z, (self.fam_placket, self.fam_sleeve, self.fam_pocket, self.fam_cuff), "G3"),
        )
        for worker, families, grade in cases:
            self._prove(worker, *families)
            self.assertEqual(self._profile(worker)[0], grade)
        self.assertNotIn(self.fam_button, self._profile(self.worker_x)[1])
        # buttonholing does not count towards the second family
        self._prove(self.worker_b, self.fam_button)
        self.assertEqual(self._profile(self.worker_b)[0], "G1")

    def test_upgrade_proposed(self):
        # TC-SK-08
        b = self.worker_b
        self._credited(b, D(2026, 10, 15))
        self._prove(b, self.fam_hem)
        october = self._ensure(b, OCT)
        self._skill_day(b, D(2026, 10, 15), {self.fam_sleeve: (1200, 1445, 1000, 0, 10)})
        self._skill_close(OCT)
        self.assertEqual(self._skill(b, self.fam_sleeve).result, "proven")
        november = self._record(b, NOV)
        self.assertEqual((november.grade, november.profile_grade), ("G1", "G2"))
        self.assertEqual((november.proposal, november.proposal_grade), ("upgrade", "G2"))
        self.assertEqual(november.proven_family_ids, self.fam_hem | self.fam_sleeve)
        self.assertEqual(november.evaluation_ids, self._evaluation(b, self.fam_sleeve, OCT))
        self.assertEqual((october.grade, october.profile_grade), ("G1", "G1"))
        self.assertFalse(october.proposal)
        self.assertEqual(october.proven_family_ids, self.fam_hem)
        # nobody decides: proposed again
        self._skill_close(NOV)
        december = self._record(b, DEC)
        self.assertEqual((december.grade, december.proposal, december.proposal_grade), ("G1", "upgrade", "G2"))

    def test_downgrade_proposed(self):
        # TC-SK-09
        a = self.worker_a
        self._credited(a, D(2026, 11, 5))
        self._prove(a, self.fam_seam, self.fam_hem)
        self._ensure(a, NOV, "G2")
        # 1 November is outside December's window, which starts on the 2nd
        self._skill_day(a, D(2026, 11, 1), {self.fam_hem: (1500, 2000, 1000, 0, 10)})
        self._skill_close(NOV)
        self.assertEqual(self._skill(a, self.fam_hem).result, "below")
        december = self._record(a, DEC)
        self.assertEqual((december.grade, december.profile_grade), ("G2", "G1"))
        self.assertEqual((december.proposal, december.proposal_grade), ("downgrade", "G1"))
        self._skill_day(a, D(2026, 12, 10), {self.fam_hem: (1640, 2000, 1000, 0, 10)})
        self._skill_close(DEC)
        self.assertEqual(self._skill(a, self.fam_hem).result, "proven")
        january = self._record(a, JAN)
        self.assertEqual((january.grade, january.profile_grade), ("G2", "G2"))
        self.assertFalse(january.proposal)
        self.assertFalse(january.proposal_grade)

    def test_carried_grade(self):
        # TC-SK-14
        a, b = self.worker_a, self.worker_b
        for worker in (a, b):
            self._credited(worker, D(2026, 10, 15))
            for month in (OCT, NOV, DEC, JAN):
                self._ensure(worker, month)
            self._record(worker, OCT).grade = "G3"
        self._decision(self._record(b, DEC), "manual", "G4", D(2026, 12, 3))
        self._skill_close(OCT)
        self.assertEqual([self._record(a, month).grade for month in (NOV, DEC, JAN)], ["G3"] * 3)
        self.assertEqual([self._record(b, month).grade for month in (NOV, DEC)], ["G3", "G4"])
        self._skill_close(NOV)
        self.assertEqual([self._record(b, month).grade for month in (DEC, JAN)], ["G4", "G4"])

    def test_family_regraded(self):
        a = self.worker_a
        self._prove(a, self.fam_seam, self.fam_hem, self.fam_pocket)
        old = self._prove(a, self.fam_sleeve)
        self.fam_sleeve.grade = "A"
        self.assertEqual(self._profile(a)[0], "G2")
        self._prove(a, self.fam_sleeve, date=OCT)
        self.assertEqual(self._profile(a)[0], "G3")
        self.assertEqual(old.family_grade, "B")

    def test_archived_worker(self):
        a = self.worker_a
        self._credited(a, D(2026, 10, 15))
        self._prove(a, self.fam_seam, self.fam_hem)
        self._ensure(a, OCT)
        a.active = False
        self._skill_close(OCT)
        november = self._record(a, NOV)
        self.assertEqual((november.grade, november.profile_grade), ("G1", "G2"))
        self.assertFalse(november.proposal)

    # ------------------------------------------------------------------
    # Inactivity (D6)
    # ------------------------------------------------------------------

    def test_inactivity(self):
        # TC-SK-10: 365 days ending on 30 November 2026 start on 1 December 2025
        active, gone, back = self.worker_x, self.worker_y, self.worker_z
        self._credited(active, D(2025, 12, 1))
        self._credited(gone, D(2025, 11, 30))
        self._credited(back, D(2025, 11, 30))
        for worker in (active, gone, back):
            self._prove(worker, self.fam_seam, self.fam_hem)
            self._ensure(worker, NOV, "G2")
        self._skill_close(NOV)
        december = self._record(active, DEC)
        self.assertEqual((december.grade, december.inactive), ("G2", False))
        for worker in (gone, back):
            december = self._record(worker, DEC)
            self.assertEqual((december.grade, december.profile_grade), ("G1", "G1"))
            self.assertTrue(december.inactive)
            self.assertFalse(december.proposal)
            skill = self._skill(worker, self.fam_seam)
            self.assertEqual((skill.result, skill.proven), ("not_yet", 0))
            self.assertFalse(skill.evaluation_id)
            self.assertTrue(self._evaluation(worker, self.fam_seam, SEPT))
            decision = december.decision_ids
            self.assertEqual((decision.kind, decision.grade_from, decision.grade_to), ("inactivity", "G2", "G1"))
            self.assertFalse(decision.decided_by_id)
        # one of them works again in December
        self._credited(back, D(2026, 12, 10))
        self._skill_close(DEC)
        self.assertFalse(self._record(gone, JAN))
        self.assertEqual(len(self._record(gone, DEC).history_ids), 1)
        january = self._record(back, JAN)
        self.assertEqual((january.grade, january.inactive), ("G1", False))

    def test_hand_grade_is_activity(self):
        # P1: graded after a test, before the first scans
        y = self.worker_y
        self._decision(self._ensure(y, NOV), "manual", "G3", D(2026, 11, 28))
        self._skill_close(NOV)
        december = self._record(y, DEC)
        self.assertEqual((december.grade, december.inactive), ("G3", False))
        self.assertFalse(december.decision_ids)

    # ------------------------------------------------------------------
    # The close and access
    # ------------------------------------------------------------------

    def test_close_end_to_end(self):
        b, day = self.worker_b, D(2026, 9, 7)
        self._credited(b, day)
        self._full_day(b, day)
        september = self._period(day)
        self._rebuild(september)
        self.assertEqual(self._record(b, SEPT).grade, "G1")
        self._close(september)
        self.assertEqual(september.state, "closed", september.close_message)
        evaluation = self._evaluation(b, self.fam_seam, SEPT)
        self.assertAlmostEqual(evaluation.volume, 24)
        self.assertEqual(evaluation.result, "not_evaluated")
        self.assertEqual(self._record(b, OCT).grade, "G1")
        # a failure in the skill step leaves nothing behind
        self._parameter("ie.grades").version_ids.value = '{"G4": 6}'
        with mute_logger("odoo.addons.ie_base.models.ie_period"):
            october = self._close(self._period(OCT))
        self.assertEqual(october.state, "open")
        self.assertIn("ie.grades", october.close_message)
        self.assertFalse(self._evaluation(b, self.fam_seam, OCT))
        self.assertFalse(self._record(b, NOV))

    def test_access_and_check(self):
        record = self._ensure(self.worker_a, OCT)
        self._prove(self.worker_a, self.fam_seam)
        self._decision(record, "manual", "G2", D(2026, 10, 5))
        for model in ("ie.worker.period", "ie.skill.evaluation", "ie.skill.family", "ie.grade.decision"):
            for user in (self.ie_user, self.ie_engineer):
                records = self._as(user)[model].search([("employee_id", "=", self.worker_a.id)])
                self.assertTrue(records, model)
                records.read()
                with self.assertRaises(AccessError):
                    records.write({"employee_id": self.worker_b.id})
                with self.assertRaises(AccessError):
                    records.unlink()
        september = self._period(SEPT)
        self._ready_to_close(september)
        self._parameter("ie.inactive_days").unlink()
        with self.assertRaises(UserError) as caught:
            september.action_close()
        self.assertIn("ie.inactive_days", str(caught.exception))

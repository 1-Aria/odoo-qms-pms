# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.addons.ie_quality.tests.common import D, IeQualityCommon


class IeSkillCommon(IeQualityCommon):
    """Skill fixtures: the families of worker C (TC-SK-12) beside the inherited placket (A), seam join and
    hemming (C) and buttonholing (automatic, not skill-evaluated). Worker-days are written directly."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        for attr, code, name, grade in (
            ("collar", "COL", "Collar setting", "A"),
            ("sleeve", "SLV", "Sleeve setting", "B"),
            ("pocket", "PKT", "Pocket setting", "B"),
            ("cuff", "CUF", "Cuff setting", "B"),
        ):
            family = cls.env["ie.family"].create(
                {
                    "code": f"{cls.prefix}-{code}",
                    "name": name,
                    "machine_type_id": cls.mt_lock.id,
                    "grade": grade,
                }
            )
            setattr(cls, f"fam_{attr}", family)

    def setUp(self):
        super().setUp()
        self._start(D(2026, 9, 1))

    def _skill_day(self, worker, date, families):
        """A worker-day with {family: (em_gross, nam, pieces, deduction, defective pieces)}."""
        period = self._period(date)
        return self.env["ie.worker.day"].create(
            {
                "employee_id": worker.id,
                "date": date,
                "period_id": period.id,
                "company_id": self.company.id,
                "family_line_ids": [
                    (
                        0,
                        0,
                        {
                            "family_id": family.id,
                            "em_gross": em,
                            "nam_share": nam,
                            "qty": pieces,
                            "dd": dd,
                            "defective_qty": defective,
                        },
                    )
                    for family, (em, nam, pieces, dd, defective) in families.items()
                ],
            }
        )

    def _skill_close(self, date):
        """The skill step alone, without the rebuild that would replace days written directly."""
        period = self._period(date)
        period._ie_skill_close()
        self._set_state(date, "closed")

    def _ensure(self, worker, date, grade=None):
        """The worker's record of the month, with an approved grade when given."""
        record = self.env["ie.worker.period"]._ie_ensure(worker, self._period(date))
        if grade:
            record.grade = grade
        return record

    def _record(self, worker, date):
        return self.env["ie.worker.period"].search(
            [("employee_id", "=", worker.id), ("period_id", "=", self._period(date).id)]
        )

    def _evaluation(self, worker, family, date):
        return self.env["ie.skill.evaluation"].search(
            [
                ("employee_id", "=", worker.id),
                ("family_id", "=", family.id),
                ("period_id", "=", self._period(date).id),
            ]
        )

    def _skill(self, worker, family):
        return self.env["ie.skill.family"].search(
            [("employee_id", "=", worker.id), ("family_id", "=", family.id)]
        )

    def _prove(self, worker, *families, date=D(2026, 9, 1), result="proven"):
        """Results as if the close of ``date``'s period had given them."""
        period = self._period(date)
        evaluations = self.env["ie.skill.evaluation"].create(
            [
                {
                    "period_id": period.id,
                    "employee_id": worker.id,
                    "family_id": family.id,
                    "family_grade": family.grade,
                    "window_from": period.date_from,
                    "window_to": period.date_to,
                    "volume": 1000,
                    "nam": 1000,
                    "em_net": 1000,
                    "pieces": 1000,
                    "efficiency": 100,
                    "result": result,
                    "company_id": self.company.id,
                }
                for family in families
            ]
        )
        self.env["ie.skill.family"]._ie_apply(evaluations)
        return evaluations

    def _profile(self, worker):
        date = D(2026, 10, 1)
        return self.env["ie.skill.family"]._ie_profile(worker, date, self.company)[worker.id]

    def _decision(self, record, kind, grade, day):
        """A decision as the IE's actions write it."""
        decision = self.env["ie.grade.decision"].create(
            {
                "worker_period_id": record.id,
                "kind": kind,
                "grade_from": record.grade,
                "grade_to": grade,
                "reason": "Tested",
                "decided_by_id": self.ie_engineer.id,
                "decided_at": self._utc(self._local(day, 10)),
            }
        )
        record.grade = grade
        return decision

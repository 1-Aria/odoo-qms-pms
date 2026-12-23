# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command

from odoo.addons.ie_skill.tests.common import D, IeSkillCommon


class IeIncentiveCommon(IeSkillCommon):
    """IE starts on 1 September 2026 (inherited), so runs starting from 30 November take the style's
    class, R2 here; earlier ones have no ramp."""

    def setUp(self):
        super().setUp()
        self.style.ie_ramp_class = "R2"

    def _run(self, line):
        """The style's latest run on the line."""
        return self.env["ie.production.run"].search(
            [("line_id", "=", line.id), ("product_tmpl_id", "=", self.style.id)],
            order="date_start desc",
            limit=1,
        )

    def _override(self, run, ramp_class):
        self._as(self.ie_engineer)["ie.production.run.override"].create(
            {"run_id": run.id, "ramp_class": ramp_class, "reason": "For the test"}
        ).action_confirm()

    def _ramp(self, day):
        """The day's ramp lines as (run day, r, share, allowance), in order."""
        return [
            (line.day_number, round(line.r, 4), round(line.share, 2), round(line.allowance, 2))
            for line in day.ramp_line_ids.sorted(lambda line: (line.day_number, line.r))
        ]

    # ------------------------------------------------------------------
    # Step 2: months written directly, for the calculated cases
    # ------------------------------------------------------------------

    def _month_day(self, worker, date, paid, families, grants=None, dd=0, theta=70.0):
        """A worker-day as the rebuild would write it: {family: earned minutes}, {code: minutes}."""
        grants = grants or {}
        em_gross, os_minutes = sum(families.values()), sum(grants.values())
        nam = max(0, paid - os_minutes)
        return self.env["ie.worker.day"].create(
            {
                "employee_id": worker.id,
                "date": date,
                "period_id": self._period(date).id,
                "company_id": self.company.id,
                "line_id": self.line_1.id,
                "paid_minutes": paid,
                "os_minutes": os_minutes,
                "nam": nam,
                "em_gross": em_gross,
                "em_production": em_gross,
                "dd": dd,
                "em_net": em_gross - dd,
                "theta_day": theta,
                "tm": nam * theta / 100,
                "family_line_ids": [
                    Command.create({"family_id": family.id, "em_gross": minutes})
                    for family, minutes in families.items()
                ],
                "os_line_ids": [
                    Command.create({"code_id": self._code(code).id, "minutes": minutes})
                    for code, minutes in grants.items()
                ],
            }
        )

    def _figures(self, worker, date, grade=None):
        """The worker's monthly record, its figures refreshed."""
        record = self._ensure(worker, date, grade)
        record._ie_refresh_figures()
        return record

    def assertFigures(self, record, places=2, **expected):
        for field, value in expected.items():
            self.assertAlmostEqual(record[field], value, places=places, msg=field)

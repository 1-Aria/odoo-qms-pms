# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class IePeriod(models.Model):
    _inherit = "ie.period"

    def _ie_close_checks(self):
        """A parameter added since the company started IE would fail the close in the background (D8)."""
        errors = super()._ie_close_checks()
        missing = self.env["base.time.parameter"]._ie_missing_codes(self.company_id)
        if missing:
            errors.append(
                self.env._(
                    "IE parameters are missing: %(codes)s. Run Start IE again to create them.",
                    codes=", ".join(missing),
                )
            )
        return errors

    def _ie_close_steps(self):
        """After the period's worker-days are final: skill (D1)."""
        super()._ie_close_steps()
        self._ie_skill_close()

    def _ie_skill_close(self):
        """Evaluate the families, apply inactivity, propose grades in the next period's records."""
        self.ensure_one()
        evaluations = self.env["ie.skill.evaluation"]._ie_evaluate(self)
        self.env["ie.skill.family"]._ie_apply(evaluations)
        self.env["ie.worker.period"]._ie_close(self, evaluations)

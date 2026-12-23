# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class IeProductionRun(models.Model):
    _inherit = "ie.production.run"

    def _ie_apply_curve(self):
        """After an override, the thresholds of the run's days are rebuilt in the background."""
        res = super()._ie_apply_curve()
        self.env["ie.period"]._ie_trigger_rebuild()
        return res

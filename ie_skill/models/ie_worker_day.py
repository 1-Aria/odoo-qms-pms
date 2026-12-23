# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models


class IeWorkerDay(models.Model):
    _inherit = "ie.worker.day"

    @api.model
    def _ie_rebuild_worker(self, employee, periods):
        """A worker in scope gets their record of the period (D9)."""
        res = super()._ie_rebuild_worker(employee, periods)
        for period in periods.sudo().sorted("date_from"):
            if self._ie_in_scope(employee, period):
                self.env["ie.worker.period"]._ie_ensure(employee, period)
        return res

# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models


class QmsDisposition(models.Model):
    _inherit = "qms.disposition"

    @api.model
    def _ie_ensure_downgrade(self):
        """Seconds as a usage decision, unless the site already has one with that code (D14)."""
        Disposition = self.with_context(active_test=False)
        if not Disposition.search_count([("code", "=", "downgrade")], limit=1):
            self.create({"name": "Downgrade to Seconds", "code": "downgrade", "sequence": 35})

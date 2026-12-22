# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models


class QcInspection(models.Model):
    _inherit = "qc.inspection"

    @api.depends(
        "production_id.workorder_ids.workcenter_id",
        "production_id.mes_bundle_ids.line_id",
        "production_id.mes_bundle_ids.state",
    )
    def _compute_qms_workcenter_id(self):
        """The line the order's bundles were sewn on, when they share one; several leave it empty.

        Without bundles, the work orders' single work centre, as before (D1)."""
        without_bundles = self.browse()
        for inspection in self:
            bundles = inspection.production_id.sudo().mes_bundle_ids.filtered(
                lambda bundle: bundle.state != "cancelled"
            )
            if not bundles:
                without_bundles |= inspection
                continue
            lines = bundles.line_id
            inspection.qms_workcenter_id = lines if len(lines) == 1 else False
        if without_bundles:
            super(QcInspection, without_bundles)._compute_qms_workcenter_id()

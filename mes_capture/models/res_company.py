# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import ValidationError

MES_NUMERIC_SETTINGS = (
    "mes_bundle_size",
    "mes_repeat_window_s",
    "mes_undo_window_s",
    "mes_identity_timeout_min",
    "mes_shared_identity_s",
    "mes_refresh_min",
    "mes_queue_warn_min",
    "mes_stale_min",
    "mes_max_events",
)


class ResCompany(models.Model):
    _inherit = "res.company"

    mes_bundle_size = fields.Float(
        string="Bundle Size", digits="Product Unit of Measure", default=50.0
    )
    mes_coupon_symbology = fields.Selection(
        selection=[("Code128", "Code 128"), ("QR", "QR")],
        string="Coupon Barcode",
        required=True,
        default="Code128",
    )
    mes_repeat_window_s = fields.Integer(string="Repeat Window (s)", default=30)
    mes_undo_window_s = fields.Integer(string="Undo Window (s)", default=60)
    mes_identity_timeout_min = fields.Integer(
        string="Dedicated Identity Timeout (min)", default=120
    )
    mes_shared_identity_s = fields.Integer(string="Shared Identity Timeout (s)", default=30)
    mes_refresh_min = fields.Integer(string="Reference Refresh (min)", default=5)
    mes_queue_warn_min = fields.Integer(string="Unsent Scans Warning (min)", default=240)
    mes_stale_min = fields.Integer(string="Stale Terminal After (min)", default=60)
    mes_max_events = fields.Integer(string="Maximum Events per Sync", default=500)

    @api.constrains(*MES_NUMERIC_SETTINGS)
    def _check_mes_settings(self):
        for company in self:
            if any(company[name] <= 0 for name in MES_NUMERIC_SETTINGS):
                raise ValidationError(self.env._("MES settings must be positive."))

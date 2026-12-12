# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import ipaddress

from odoo import api, fields, models
from odoo.exceptions import ValidationError

from .mes_terminal import split_networks


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    mes_bundle_size = fields.Float(related="company_id.mes_bundle_size", readonly=False)
    mes_coupon_symbology = fields.Selection(
        related="company_id.mes_coupon_symbology", readonly=False
    )
    mes_repeat_window_s = fields.Integer(related="company_id.mes_repeat_window_s", readonly=False)
    mes_undo_window_s = fields.Integer(related="company_id.mes_undo_window_s", readonly=False)
    mes_identity_timeout_min = fields.Integer(
        related="company_id.mes_identity_timeout_min", readonly=False
    )
    mes_shared_identity_s = fields.Integer(
        related="company_id.mes_shared_identity_s", readonly=False
    )
    mes_refresh_min = fields.Integer(related="company_id.mes_refresh_min", readonly=False)
    mes_queue_warn_min = fields.Integer(related="company_id.mes_queue_warn_min", readonly=False)
    mes_stale_min = fields.Integer(related="company_id.mes_stale_min", readonly=False)
    mes_max_events = fields.Integer(related="company_id.mes_max_events", readonly=False)
    mes_allowed_networks = fields.Char(
        string="Allowed Networks", config_parameter="mes_capture.allowed_networks"
    )

    @api.constrains("mes_allowed_networks")
    def _check_mes_allowed_networks(self):
        for settings in self:
            for entry in split_networks(settings.mes_allowed_networks):
                try:
                    ipaddress.ip_network(entry, strict=False)
                except ValueError as error:
                    raise ValidationError(
                        self.env._(
                            "%(entry)s is not an IP address or network "
                            "(e.g. 203.0.113.5 or 10.0.0.0/8).",
                            entry=entry,
                        )
                    ) from error

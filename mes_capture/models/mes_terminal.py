# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import hashlib
import hmac
import ipaddress
import json
import logging
import re
import secrets

from odoo import api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

NETWORK_SPLIT_RE = re.compile(r"[,;\s]+")


def split_networks(text):
    """The entries of an allowed-networks text: separated by commas, semicolons or spaces."""
    return [entry for entry in NETWORK_SPLIT_RE.split(text or "") if entry]


class MesTerminal(models.Model):
    _name = "mes.terminal"
    _description = "MES Terminal"
    _inherit = ["mail.thread"]
    _order = "company_id, name"
    _check_company_auto = True

    name = fields.Char(
        required=True, tracking=True, help="Where the device is, e.g. Line 3 – station 12."
    )
    mode = fields.Selection(
        selection=[("dedicated", "Dedicated"), ("shared", "Shared")],
        required=True,
        default="dedicated",
        tracking=True,
        help="Dedicated: one workstation, the worker badges once. "
        "Shared: the worker badges before every coupon.",
    )
    line_id = fields.Many2one(
        comodel_name="mrp.workcenter",
        string="Default Line",
        check_company=True,
        tracking=True,
    )
    active = fields.Boolean(default=True, tracking=True)
    company_id = fields.Many2one(
        comodel_name="res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    token_index = fields.Char(index=True, copy=False, groups="base.group_system")
    token_hash = fields.Char(copy=False, groups="base.group_system")
    token_set_at = fields.Datetime(string="Token Changed On", readonly=True, copy=False)
    token_set_by = fields.Many2one(
        comodel_name="res.users", string="Token Changed By", readonly=True, copy=False
    )
    has_token = fields.Boolean(readonly=True, copy=False)
    network_open = fields.Boolean(compute="_compute_network_open")

    def _compute_network_open(self):
        network_open = not self._mes_allowed_networks_text()
        for terminal in self:
            terminal.network_open = network_open

    @api.model
    def _mes_hash(self, token):
        return hashlib.sha256(token.encode()).hexdigest()

    def _mes_new_token(self):
        """Issue a new token, replacing any earlier one, and return it. Only its hash is kept."""
        self.ensure_one()
        self.check_access("write")
        token = secrets.token_urlsafe(32)
        self.sudo().write(
            {
                "token_index": token[:8],
                "token_hash": self._mes_hash(token),
                "has_token": True,
                "token_set_at": fields.Datetime.now(),
                "token_set_by": self.env.uid,
            }
        )
        # A log note: message_post refuses users without an email address.
        self._message_log(
            body=self.env._(
                "New token issued by %s. The device must be set up again.", self.env.user.name
            )
        )
        return token

    def action_new_token(self):
        self.ensure_one()
        if not self.active:
            raise UserError(self.env._("Archived terminals cannot get a token."))
        token = self._mes_new_token()
        payload = json.dumps(
            {"mes": 1, "url": self.get_base_url(), "terminal": self.id, "token": token},
            separators=(",", ":"),
        )
        # Drawn here, never through the /report/barcode URL, which would log the token.
        png = self.env["ir.actions.report"].barcode(
            "QR", payload, width=360, height=360, barLevel="M"
        )
        wizard = self.env["mes.terminal.token"].create(
            {"terminal_id": self.id, "qr_image": base64.b64encode(png)}
        )
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Terminal Setup Code"),
            "res_model": "mes.terminal.token",
            "res_id": wizard.id,
            "view_mode": "form",
            "views": [(self.env.ref("mes_capture.mes_terminal_token_view_form").id, "form")],
            "target": "new",
        }

    def action_revoke_token(self):
        self.check_access("write")
        self.sudo().write(
            {
                "token_index": False,
                "token_hash": False,
                "has_token": False,
                "token_set_at": fields.Datetime.now(),
                "token_set_by": self.env.uid,
            }
        )
        body = self.env._("Token revoked by %s.", self.env.user.name)
        self._message_log_batch({terminal.id: body for terminal in self})
        return True

    @api.model
    def _mes_terminal_for_token(self, token):
        """The active terminal holding the token, or an empty recordset."""
        empty = self.browse()
        if not isinstance(token, str) or len(token) < 9:
            return empty
        digest = self._mes_hash(token)
        candidates = (
            self.sudo()
            .with_context(active_test=False)
            .search([("token_index", "=", token[:8])])
        )
        for candidate in candidates:
            if candidate.token_hash and hmac.compare_digest(candidate.token_hash, digest):
                return self.browse(candidate.id) if candidate.active else empty
        return empty

    @api.model
    def _mes_allowed_networks_text(self):
        return (
            self.env["ir.config_parameter"].sudo().get_param("mes_capture.allowed_networks", "")
            or ""
        ).strip()

    @api.model
    def _mes_allowed_networks(self):
        networks = []
        for entry in split_networks(self._mes_allowed_networks_text()):
            try:
                networks.append(ipaddress.ip_network(entry, strict=False))
            except ValueError:
                _logger.warning("MES: ignoring invalid allowed network %r", entry)
        return networks

    @api.model
    def _mes_address_allowed(self, address):
        """Whether a client address may sync. No networks configured: no restriction."""
        if not self._mes_allowed_networks_text():
            return True
        try:
            ip = ipaddress.ip_address(address)
        except (TypeError, ValueError):
            return False
        if ip.version == 6 and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        return any(ip in network for network in self._mes_allowed_networks())

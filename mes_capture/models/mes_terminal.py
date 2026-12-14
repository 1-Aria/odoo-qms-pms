# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import datetime
import hashlib
import hmac
import ipaddress
import json
import logging
import re
import secrets

import pytz

from odoo import api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

NETWORK_SPLIT_RE = re.compile(r"[,;\s]+")
# Bundles of MOs done within these days stay in the reference set: their late scans are valid.
REFERENCE_DONE_DAYS = 7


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
    # No modes (MES-03): one rule for every terminal, with its own idle time.
    identity_timeout_min = fields.Integer(
        string="Forget Worker After (min)",
        required=True,
        default=lambda self: self.env.company.mes_identity_timeout_min,
        tracking=True,
        help="Minutes without a scan after which the terminal forgets the worker, who must "
        "badge again. Long where one person works, a minute or two where several share the "
        "terminal.",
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
    last_sync_at = fields.Datetime(string="Last Sync", readonly=True, copy=False)
    last_ip = fields.Char(string="Last Address", readonly=True, copy=False)
    queued_count = fields.Integer(string="Unsent Scans", readonly=True, copy=False)
    app_version = fields.Char(readonly=True, copy=False)
    refused_count = fields.Integer(string="Refused Requests", readonly=True, copy=False)
    last_refused_at = fields.Datetime(string="Last Refused", readonly=True, copy=False)
    last_refused_reason = fields.Char(readonly=True, copy=False)
    stale = fields.Boolean(compute="_compute_stale", search="_search_stale")

    _sql_constraints = [
        (
            "identity_timeout_positive",
            "CHECK (identity_timeout_min > 0)",
            "The idle time must be positive.",
        ),
    ]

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

    # ------------------------------------------------------------------
    # Monitoring
    # ------------------------------------------------------------------

    def _mes_company_working(self, now):
        """Whether the terminal's company calendar has working time at this moment."""
        self.ensure_one()
        calendar = self.company_id.resource_calendar_id
        if not calendar:
            return True
        end = pytz.utc.localize(now)
        intervals = calendar._work_intervals_batch(end - datetime.timedelta(minutes=1), end)
        return bool(list(intervals[False]))

    def _compute_stale(self):
        now = fields.Datetime.now()
        working = {}
        for terminal in self:
            company = terminal.company_id
            if company.id not in working:
                working[company.id] = terminal._mes_company_working(now)
            silent_since = now - datetime.timedelta(minutes=company.mes_stale_min)
            terminal.stale = bool(
                terminal.active
                and terminal.has_token
                and working[company.id]
                and (not terminal.last_sync_at or terminal.last_sync_at < silent_since)
            )

    def _search_stale(self, operator, value):
        if operator not in ("=", "!="):
            raise UserError(self.env._("Unsupported search on Stale."))
        stale_ids = self.search([("has_token", "=", True)]).filtered("stale").ids
        positive = (operator == "=") == bool(value)
        return [("id", "in" if positive else "not in", stale_ids)]

    # ------------------------------------------------------------------
    # Sync (TD-56, TD-66, TD-67)
    # ------------------------------------------------------------------

    @api.model
    def _mes_sync_request(self, address, authorization, params):
        """Check a sync request and answer it. Called with elevated rights by the route."""
        token = None
        if isinstance(authorization, str):
            scheme, _sep, value = authorization.strip().partition(" ")
            if scheme.lower() == "bearer":
                token = value.strip()
        terminal = self._mes_terminal_for_token(token)
        if not self._mes_address_allowed(address):
            return self._mes_refuse("network", address, terminal, "address outside the allowed networks")
        if not terminal:
            return self._mes_refuse("not_authorised", address, terminal, "unknown, revoked or archived token")
        params = params if isinstance(params, dict) else {}
        events = params.get("events")
        if not isinstance(events, list):
            return self._mes_refuse("bad_request", address, terminal, "no list of events")
        if len(events) > terminal.company_id.mes_max_events:
            return self._mes_refuse(
                "too_many_events", address, terminal, "%s events" % len(events)
            )
        return terminal._mes_sync(params, address=address)

    @api.model
    def _mes_refuse(self, code, address, terminal, detail):
        _logger.warning("MES sync refused from %s: %s (%s)", address, code, detail)
        if terminal:
            terminal.sudo().write(
                {
                    "refused_count": terminal.refused_count + 1,
                    "last_refused_at": fields.Datetime.now(),
                    "last_refused_reason": "%s: %s" % (code, detail),
                }
            )
        return {"refused": code}

    @api.model
    def _mes_ms(self, dt):
        return int(pytz.utc.localize(dt).timestamp() * 1000)

    def _mes_sync(self, params, address=None):
        """Receive a terminal's events and answer with acks, settings and the reference set."""
        self.ensure_one()
        terminal = self.sudo()
        now = fields.Datetime.now()
        try:
            queued = int(params.get("queued_count") or 0)
        except (TypeError, ValueError):
            queued = 0
        terminal.write(
            {
                "last_sync_at": now,
                "last_ip": address or False,
                "queued_count": queued,
                "app_version": str(params.get("app_version") or "")[:64] or False,
            }
        )
        acks = self.env["mes.scan"].sudo()._mes_receive(params.get("events") or [], terminal)
        reference, digest = terminal._mes_reference_set()
        return {
            "server_time": self._mes_ms(fields.Datetime.now()),
            "acks": acks,
            "settings": terminal._mes_settings(),
            "reference_hash": digest,
            "reference": reference if params.get("reference_hash") != digest else None,
        }

    def _mes_settings(self):
        self.ensure_one()
        company = self.company_id
        return {
            "repeat_window_s": company.mes_repeat_window_s,
            "undo_window_s": company.mes_undo_window_s,
            "identity_timeout_min": self.identity_timeout_min,
            "refresh_min": company.mes_refresh_min,
            "queue_warn_min": company.mes_queue_warn_min,
            "max_events": company.mes_max_events,
        }

    def _mes_reference_set(self):
        """What the terminal needs to confirm scans offline (MES-06, MES-13), and its hash."""
        self.ensure_one()
        company = self.company_id
        employees = self.env["hr.employee"].sudo().search(
            [("company_id", "=", company.id), ("barcode", "!=", False)], order="id"
        )
        cutoff = fields.Datetime.now() - datetime.timedelta(days=REFERENCE_DONE_DAYS)
        bundles = self.env["mes.bundle"].sudo().search(
            [
                ("company_id", "=", company.id),
                ("state", "=", "open"),
                ("production_id.state", "!=", "cancel"),
                "|",
                ("production_id.state", "!=", "done"),
                ("production_id.date_finished", ">=", cutoff),
            ],
            order="id",
        )
        keys, routings, rows = {}, {}, []
        for bundle in bundles:
            operations = bundle._mes_operations()
            signature = tuple(operations.ids)
            if signature not in keys:
                keys[signature] = "r%d" % (len(keys) + 1)
                routings[keys[signature]] = [
                    [operation.id, number, operation.name]
                    for number, operation in enumerate(operations, start=1)
                ]
            rows.append(
                [bundle.id, bundle.name, bundle.product_id.display_name, bundle.qty, keys[signature]]
            )
        data = {
            "employees": [[employee.barcode, employee.name] for employee in employees],
            "bundles": rows,
            "routings": routings,
        }
        digest = hashlib.sha256(
            json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        ).hexdigest()
        return data, digest

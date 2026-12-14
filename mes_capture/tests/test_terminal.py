# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import hashlib

from psycopg2 import IntegrityError

from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import MesCaptureCommon


@tagged("post_install", "-at_install")
class TestTerminal(MesCaptureCommon):
    def setUp(self):
        super().setUp()
        self.Terminal = self.env["mes.terminal"]
        self.terminal = self.Terminal.create({"name": "MES T1", "company_id": self.company.id})

    def _set_networks(self, text):
        self.env["ir.config_parameter"].sudo().set_param("mes_capture.allowed_networks", text)

    def test_new_token_and_lookup(self):
        token = self.terminal._mes_new_token()
        self.assertEqual(self.terminal.token_index, token[:8])
        self.assertEqual(self.terminal.token_hash, hashlib.sha256(token.encode()).hexdigest())
        self.assertEqual(self.terminal.token_set_by, self.env.user)
        self.assertTrue(self.terminal.has_token)
        self.assertEqual(self.Terminal._mes_terminal_for_token(token), self.terminal)
        for wrong in ("x" + token[1:], token[:-1], None, ""):
            self.assertFalse(self.Terminal._mes_terminal_for_token(wrong))

    def test_new_token_replaces(self):
        first = self.terminal._mes_new_token()
        second = self.terminal._mes_new_token()
        self.assertFalse(self.Terminal._mes_terminal_for_token(first))
        self.assertEqual(self.Terminal._mes_terminal_for_token(second), self.terminal)

    def test_revoke(self):
        token = self.terminal._mes_new_token()
        self.terminal.action_revoke_token()
        self.assertFalse(self.terminal.has_token)
        self.assertFalse(self.Terminal._mes_terminal_for_token(token))

    def test_archived_refused(self):
        token = self.terminal._mes_new_token()
        self.terminal.active = False
        self.assertFalse(self.Terminal._mes_terminal_for_token(token))
        self.terminal.active = True
        self.assertEqual(self.Terminal._mes_terminal_for_token(token), self.terminal)

    def test_action_new_token(self):
        action = self.terminal.action_new_token()
        self.assertEqual(action["res_model"], "mes.terminal.token")
        wizard = self.env["mes.terminal.token"].browse(action["res_id"])
        self.assertTrue(wizard.qr_image)
        wizard.action_done()
        self.assertFalse(wizard.qr_image)
        bodies = " ".join(self.terminal.message_ids.mapped("body"))
        self.assertIn("New token issued", bodies)

    def test_address_allowed(self):
        self._set_networks("")
        self.assertTrue(self.Terminal._mes_address_allowed("198.51.100.1"))
        self.assertTrue(self.terminal.network_open)
        self._set_networks("203.0.113.5, 10.0.0.0/8")
        self.terminal.invalidate_recordset(["network_open"])
        self.assertFalse(self.terminal.network_open)
        for allowed in ("203.0.113.5", "10.1.2.3", "::ffff:10.1.2.3"):
            self.assertTrue(self.Terminal._mes_address_allowed(allowed), allowed)
        for refused in ("198.51.100.1", "not-an-ip", None):
            self.assertFalse(self.Terminal._mes_address_allowed(refused), refused)
        self._set_networks("garbage")
        self.assertFalse(self.Terminal._mes_address_allowed("10.1.2.3"))

    def test_idle_time_default(self):
        self.company.mes_identity_timeout_min = 90
        terminal = self.Terminal.create({"name": "MES T2", "company_id": self.company.id})
        self.assertEqual(terminal.identity_timeout_min, 90)
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError), self.env.cr.savepoint():
            terminal.identity_timeout_min = 0
            self.env.flush_all()

    def test_settings_validation(self):
        Settings = self.env["res.config.settings"]
        Settings.create({"mes_allowed_networks": "203.0.113.5, 10.0.0.0/8"})
        with self.assertRaises(ValidationError):
            Settings.create({"mes_allowed_networks": "10.0.0.0/8, abc"})
        with self.assertRaises(ValidationError):
            self.company.mes_bundle_size = 0

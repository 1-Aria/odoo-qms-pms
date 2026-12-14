# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime
from unittest.mock import patch

from odoo import fields
from odoo.tests import tagged
from odoo.tools import mute_logger

from odoo.addons.mes_capture.models.mes_terminal import MesTerminal

from .common_capture import MesCaptureFlow

LOGGER = "odoo.addons.mes_capture.models.mes_terminal"


@tagged("post_install", "-at_install")
class TestSync(MesCaptureFlow):
    def setUp(self):
        super().setUp()
        self.Terminal = self.env["mes.terminal"]
        self._networks("")

    def _networks(self, text):
        self.env["ir.config_parameter"].sudo().set_param("mes_capture.allowed_networks", text)

    def _request(self, token, params, address="203.0.113.5", scheme="Bearer"):
        authorization = f"{scheme} {token}" if token else None
        return self.Terminal._mes_sync_request(address, authorization, params)

    def test_accepted_sync(self):
        event = self._event(self.worker_a, self.op_1, self._at(8, 0))
        reply = self._request(
            self.token_1,
            {"events": [event], "queued_count": 3, "app_version": "1.0.0"},
        )
        self.assertNotIn("refused", reply)
        self.assertEqual(reply["acks"][0]["uuid"], event["uuid"])
        self.assertEqual(reply["acks"][0]["result"], "start")
        self.assertIsInstance(reply["server_time"], int)
        self.assertEqual(
            reply["settings"]["identity_timeout_min"], self.terminal_1.identity_timeout_min
        )
        self.assertTrue(self.terminal_1.last_sync_at)
        self.assertEqual(self.terminal_1.last_ip, "203.0.113.5")
        self.assertEqual(self.terminal_1.queued_count, 3)
        self.assertEqual(self.terminal_1.app_version, "1.0.0")

    def test_refused_network(self):
        self._networks("10.0.0.0/8")
        event = self._event(self.worker_a, self.op_1, self._at(8, 0))
        with self.assertLogs(LOGGER, level="WARNING") as logs:
            reply = self._request(self.token_1, {"events": [event]})
        self.assertEqual(reply, {"refused": "network"})
        self.assertIn("203.0.113.5", logs.output[0])
        self.assertEqual(self.terminal_1.refused_count, 1)
        self.assertTrue(self.terminal_1.last_refused_reason.startswith("network"))
        self.assertFalse(self._scan(event))

    def test_refused_token(self):
        revoked = self.Terminal.create({"name": "MES T revoked", "company_id": self.company.id})
        revoked_token = revoked._mes_new_token()
        revoked.action_revoke_token()
        archived = self.Terminal.create({"name": "MES T archived", "company_id": self.company.id})
        archived_token = archived._mes_new_token()
        archived.active = False
        params = {"events": []}
        with mute_logger(LOGGER):
            for token in ("x" * 43, revoked_token, archived_token, None):
                self.assertEqual(self._request(token, params), {"refused": "not_authorised"}, token)
            self.assertEqual(
                self._request(self.token_1, params, scheme="Basic"), {"refused": "not_authorised"}
            )

    def test_refused_batch(self):
        with mute_logger(LOGGER):
            self.assertEqual(self._request(self.token_1, {"events": "x"}), {"refused": "bad_request"})
            too_many = [{}] * (self.company.mes_max_events + 1)
            self.assertEqual(
                self._request(self.token_1, {"events": too_many}), {"refused": "too_many_events"}
            )

    def test_reference_set(self):
        same_style = self._new_bundle()
        done = self._new_bundle()
        old_done = self._new_bundle()
        cancelled = self._new_bundle()
        cancelled._mes_cancel("Recut")
        for bundle in (done, old_done):
            bundle.production_id.write({"state": "done", "date_finished": fields.Datetime.now()})
        eight_days_ago = fields.Datetime.now() - datetime.timedelta(days=8)
        # Flush the ORM writes first, or invalidating afterwards writes them over the SQL update.
        self.env.flush_all()
        self.env.cr.execute(
            "UPDATE mrp_production SET date_finished = %s WHERE id = %s",
            [eight_days_ago, old_done.production_id.id],
        )
        old_done.production_id.invalidate_recordset(["date_finished"])
        data, _digest = self.terminal_1._mes_reference_set()
        badges = {row[0] for row in data["employees"]}
        self.assertIn(self.worker_a.barcode, badges)
        self.assertEqual(len(badges & {w.barcode for w in (self.worker_a, self.worker_b)}), 2)
        ids = {row[0] for row in data["bundles"]}
        self.assertTrue({self.bundle.id, same_style.id, done.id} <= ids)
        self.assertFalse({old_done.id, cancelled.id} & ids)
        keys = {row[0]: row[4] for row in data["bundles"]}
        self.assertEqual(keys[self.bundle.id], keys[same_style.id])
        self.assertEqual(
            data["routings"][keys[self.bundle.id]],
            [[self.op_1.id, 1, self.op_1.name], [self.op_2.id, 2, self.op_2.name]],
        )

    def test_reference_hash(self):
        reply = self.terminal_1._mes_sync({"events": []})
        self.assertTrue(reply["reference"])
        again = self.terminal_1._mes_sync({"events": [], "reference_hash": reply["reference_hash"]})
        self.assertIsNone(again["reference"])
        stale = self.terminal_1._mes_sync({"events": [], "reference_hash": "old"})
        self.assertTrue(stale["reference"])

    def test_stale(self):
        with patch.object(MesTerminal, "_mes_company_working", lambda terminal, now: True):
            self.terminal_1.invalidate_recordset(["stale"])
            self.assertTrue(self.terminal_1.stale)
            self.assertIn(self.terminal_1, self.Terminal.search([("stale", "=", True)]))
            self.terminal_1._mes_sync({"events": []})
            self.terminal_1.invalidate_recordset(["stale"])
            self.assertFalse(self.terminal_1.stale)
        with patch.object(MesTerminal, "_mes_company_working", lambda terminal, now: False):
            self.terminal_2.invalidate_recordset(["stale"])
            self.assertFalse(self.terminal_2.stale)

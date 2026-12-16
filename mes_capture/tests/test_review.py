# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime
from unittest.mock import patch

from psycopg2 import IntegrityError

from odoo import Command, fields
from odoo.exceptions import UserError
from odoo.tests import Form, tagged
from odoo.tools import mute_logger

from odoo.addons.mes_capture.models.mes_credit import MesCredit

from .common_capture import MesCaptureFlow


@tagged("post_install", "-at_install")
class TestReview(MesCaptureFlow):
    def setUp(self):
        super().setUp()
        # Each test starts from a clean watermark, so the detection sees its records.
        self.env["ir.config_parameter"].sudo().set_param("mes_capture.unscanned_watermark", "")

    def _bundle_notes(self, bundle=None):
        return " ".join((bundle or self.bundle).message_ids.mapped("body"))

    def test_unscanned_after_last_operation(self):
        # TC-CAP-05: the last operation is credited, the first never was.
        self._send(self.terminal_1, self._event(self.worker_a, self.op_2, self._at(9, 0)))
        Review = self.env["mes.review"]
        Review._mes_detect_unscanned()
        item = self._items("unscanned", bundle_id=self.bundle.id)
        self.assertEqual(item.operation_id, self.op_1)
        self.assertEqual(item.state, "open")
        self.env["ir.config_parameter"].sudo().set_param("mes_capture.unscanned_watermark", "")
        Review._mes_detect_unscanned()
        self.assertEqual(len(self._items("unscanned", bundle_id=self.bundle.id)), 1)

    def test_unscanned_lookback(self):
        # A credit committed after a run, with a write_date before its watermark, is still found.
        recent = self.bundle
        older = self._new_bundle()
        self._send(
            self.terminal_1,
            self._event(self.worker_a, self.op_2, self._at(9, 0), bundle=recent),
            self._event(self.worker_a, self.op_2, self._at(9, 5), bundle=older),
        )
        watermark = fields.Datetime.now()
        self.env.flush_all()
        self.env.cr.execute(
            "UPDATE mes_credit SET write_date = %s WHERE bundle_id = %s",
            [watermark - datetime.timedelta(minutes=5), recent.id],
        )
        self.env.cr.execute(
            "UPDATE mes_credit SET write_date = %s WHERE bundle_id = %s",
            [watermark - datetime.timedelta(minutes=30), older.id],
        )
        self.env.invalidate_all()
        self.env["ir.config_parameter"].sudo().set_param(
            "mes_capture.unscanned_watermark", fields.Datetime.to_string(watermark)
        )
        self.env["mes.review"]._mes_detect_unscanned()
        self.assertEqual(self._items("unscanned", bundle_id=recent.id).operation_id, self.op_1)
        self.assertFalse(self._items("unscanned", bundle_id=older.id))

    def test_unscanned_on_done_mo(self):
        production = self.bundle.production_id
        mo_form = Form(production)
        mo_form.qty_producing = production.product_qty
        production = mo_form.save()
        production.move_raw_ids.picked = True
        production.button_mark_done()
        self.assertEqual(production.state, "done")
        self.env["mes.review"]._mes_detect_unscanned()
        items = self._items("unscanned", bundle_id=self.bundle.id)
        self.assertEqual(items.operation_id, self.op_1 | self.op_2)

    def test_credit_by_hand(self):
        self._send(self.terminal_1, self._event(self.worker_a, self.op_2, self._at(9, 0)))
        self.env["mes.review"]._mes_detect_unscanned()
        item = self._items("unscanned", bundle_id=self.bundle.id)
        action = item.action_credit_by_hand()
        wizard = (
            self.env["mes.credit.change"]
            .with_context(**action["context"])
            .create({"employee_id": self.worker_z.id, "reason": "Seen on the line"})
        )
        wizard.action_confirm()
        credit = self._credit(self.op_1)
        self.assertEqual(credit.employee_id, self.worker_z)
        self.assertEqual(credit.source, "manual")
        self.assertTrue(credit.fixed)
        today = self.env["mes.credit"]._mes_local_date(fields.Datetime.now(), self.company)
        self.assertEqual(credit.credit_date, today)
        self.assertEqual(credit.set_by_id, self.env.user)
        self.assertEqual(item.state, "resolved")
        notes = self._bundle_notes()
        self.assertIn(self.op_1.name, notes)
        self.assertIn(self.worker_z.name, notes)
        self.assertIn("Seen on the line", notes)

    def test_move_keeps_date(self):
        self._send(self.terminal_1, self._event(self.worker_a, self.op_1, self._at(9, 0)))
        credit = self._credit(self.op_1)
        date_start, credit_date = credit.date_start, credit.credit_date
        self._change("move", credit_id=credit.id, employee_id=self.worker_b.id)
        self.assertEqual(credit.employee_id, self.worker_b)
        self.assertTrue(credit.fixed)
        self.assertEqual(credit.date_start, date_start)
        self.assertEqual(credit.credit_date, credit_date)
        # The previous holder's scan is now a conflict the supervisor has settled.
        self.assertFalse(self._items("conflict", state="open"))

    def test_remove(self):
        self._send(self.terminal_1, self._event(self.worker_a, self.op_1, self._at(9, 0)))
        credit = self._credit(self.op_1)
        self._change("remove", credit_id=credit.id, reason="Wrong bundle")
        self.assertFalse(credit.active)
        self.assertTrue(credit.removed)
        self.assertIn("Wrong bundle", self._bundle_notes())

    def test_change_refused(self):
        self._send(self.terminal_1, self._event(self.worker_a, self.op_1, self._at(9, 0)))
        credit = self._credit(self.op_1)
        with patch.object(MesCredit, "_mes_change_refusal", lambda record: "Closed period"):
            with self.assertRaisesRegex(UserError, "Closed period"):
                self._change("move", credit_id=credit.id, employee_id=self.worker_b.id)
            with self.assertRaisesRegex(UserError, "Closed period"):
                self._change("remove", credit_id=credit.id)
        self.assertEqual(credit.employee_id, self.worker_a)

    def test_dismiss_needs_note(self):
        event = self._event(False, self.op_1, self._at(8, 0))
        self._send(self.terminal_1, event)
        item = self._items("unknown_badge", scan_id=self._scan(event).id)
        Dismiss = self.env["mes.review.dismiss"]
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError), self.env.cr.savepoint():
            Dismiss.create({"review_ids": [Command.set(item.ids)]})
            self.env.flush_all()
        Dismiss.create({"review_ids": [Command.set(item.ids)], "note": "Visitor badge"}).action_confirm()
        self.assertEqual(item.state, "dismissed")
        self.assertEqual(item.resolved_by, self.env.user)

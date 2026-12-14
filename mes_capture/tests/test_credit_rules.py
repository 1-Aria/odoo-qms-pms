# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import AccessError, UserError
from odoo.tests import Form, tagged

from .common_capture import MesCaptureFlow


@tagged("post_install", "-at_install")
class TestCreditRules(MesCaptureFlow):
    def test_qty_locked_by_credit(self):
        self._send(self.terminal_1, self._event(self.worker_a, self.op_1, self._at(8, 0)))
        self.assertFalse(self.bundle.printed_at)
        with self.assertRaises(UserError):
            self.bundle.qty = 25

    def test_cancel_refused_with_credit(self):
        self._send(self.terminal_1, self._event(self.worker_a, self.op_1, self._at(8, 0)))
        with self.assertRaises(UserError):
            self.bundle._mes_cancel("Recut")
        self._change("remove", credit_id=self._credit(self.op_1).id)
        self.bundle._mes_cancel("Recut")
        self.assertEqual(self.bundle.state, "cancelled")

    def test_mo_cancel_keeps_credits(self):
        self._send(self.terminal_1, self._event(self.worker_a, self.op_1, self._at(8, 0)))
        credit = self._credit(self.op_1)
        self.bundle.production_id.action_cancel()
        self.assertEqual(self.bundle.state, "cancelled")
        self.assertTrue(credit.active)
        self.assertIn("its credits stay", " ".join(self.bundle.message_ids.mapped("body")))
        later = self._event(self.worker_b, self.op_2, self._at(9, 0))
        self.assertEqual(self._send(self.terminal_1, later)[0]["result"], "review")
        self.assertTrue(self._items("cancelled_bundle", scan_id=self._scan(later).id))

    def test_unlink_refused_with_scan(self):
        event = self._event(self.worker_a, self.op_1, self._at(8, 0))
        self._send(self.terminal_1, event)
        self._send(self.terminal_1, self._undo(event, self._at(8, 0, 20)))
        self.assertFalse(self._credit(self.op_1))
        self.assertFalse(self.bundle.printed_at)
        with self.assertRaises(UserError):
            self.bundle.unlink()

    def test_backorder_keeps_credited_bundle(self):
        production = self._mo(qty=100)
        first, second = self._generate(production, mode="list", qty_list="50 50")
        # The first bundle's last operation is credited.
        self._send(self.terminal_1, self._event(self.worker_a, self.op_2, self._at(9, 0), bundle=first))
        mo_form = Form(production)
        mo_form.qty_producing = 50
        production = mo_form.save()
        production.move_raw_ids.picked = True
        action = production.button_mark_done()
        Form(self.env["mrp.production.backorder"].with_context(**action["context"])).save().action_backorder()
        backorder = production.procurement_group_id.mrp_production_ids - production
        self.assertEqual(first.production_id, production)
        self.assertEqual(second.production_id, backorder)

    def test_access(self):
        event = self._event(self.worker_a, self.op_1, self._at(8, 0))
        self._send(self.terminal_1, event)
        credit = self._credit(self.op_1)
        unknown = self._event(False, self.op_2, self._at(8, 1))
        self._send(self.terminal_1, unknown)
        item = self._items("unknown_badge", scan_id=self._scan(unknown).id)

        planner = self._as(self.planner)
        self.assertEqual(planner["mes.credit"].browse(credit.id).employee_id, self.worker_a)
        self.assertTrue(planner["mes.scan"].browse(self._scan(event).id).result)
        self.assertEqual(planner["mes.review"].browse(item.id).state, "open")
        with self.assertRaises(AccessError):
            planner["mes.credit"].browse(credit.id).write({"note": "planner"})
        with self.assertRaises(AccessError):
            planner["mes.review.dismiss"].create({"review_ids": [(6, 0, item.ids)], "note": "x"})
        with self.assertRaises(AccessError):
            planner["mes.credit.change"].create(
                {"action": "remove", "credit_id": credit.id, "reason": "x"}
            )

        supervisor = self._as(self.supervisor)
        supervisor["mes.credit.change"].create(
            {
                "action": "move",
                "credit_id": credit.id,
                "employee_id": self.worker_b.id,
                "reason": "Seen on the line",
            }
        ).action_confirm()
        self.assertEqual(credit.employee_id, self.worker_b)

        manager = self._as(self.manager)
        with self.assertRaises(AccessError):
            manager["mes.scan"].browse(self._scan(event).id).unlink()
        with self.assertRaises(AccessError):
            manager["mes.credit"].browse(credit.id).unlink()

# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from unittest.mock import patch

import psycopg2

from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common_capture import MesCaptureFlow


@tagged("post_install", "-at_install")
class TestRepairScans(MesCaptureFlow):
    """Step 2.2 (MES-26): repair scans. IE answers the clearance; here it is patched."""

    def setUp(self):
        super().setUp()
        self.cleared = 3.0
        self.decided = set()
        Credit = self.registry["mes.credit"]
        test = self

        def clearance(model, bundle, operation, ignore):
            return test.cleared

        def decided(credit):
            return credit.id in test.decided

        self.startPatcher(patch.object(Credit, "_mes_repair_clearance", clearance))
        self.startPatcher(patch.object(Credit, "_mes_repair_decided", decided))
        # A production credit: worker A sewed op_1.
        self._send(self.terminal_1, self._event(self.worker_a, self.op_1, self._at(8, 0)))
        self.production = self._credit(self.op_1)

    def _repair(self, worker, at, terminal=None):
        return self._event(worker, self.op_1, at, type="repair")

    def _repairs(self):
        return self.env["mes.credit"].search(
            [("bundle_id", "=", self.bundle.id), ("operation_id", "=", self.op_1.id), ("kind", "=", "repair")]
        )

    def test_repair_start(self):
        event = self._repair(self.worker_b, self._at(10, 0))
        self._send(self.terminal_1, event)
        repair = self._repairs()
        self.assertEqual(self._scan(event).result, "repair_start")
        self.assertEqual((repair.employee_id, repair.qty, repair.source), (self.worker_b, 3.0, "scan"))
        self.assertEqual(self.production.employee_id, self.worker_a)
        self.assertTrue(self.production.active)

    def test_not_cleared(self):
        self.cleared = 0.0
        event = self._repair(self.worker_b, self._at(10, 0))
        self._send(self.terminal_1, event)
        self.assertEqual(self._scan(event).result, "review")
        self.assertFalse(self._repairs())
        item = self._items("repair_not_cleared", scan_id=self._scan(event).id)
        self.assertEqual(item.state, "open")
        # cleared later: the next event on the coupon judges it again
        self.cleared = 2.0
        self._send(self.terminal_1, self._event(self.worker_x, self.op_1, self._at(10, 30)))
        self.assertEqual(self._scan(event).result, "repair_start")
        self.assertEqual(self._repairs().qty, 2.0)
        self.assertEqual(item.state, "resolved")

    def test_repair_finish(self):
        self._send(self.terminal_1, self._repair(self.worker_b, self._at(10, 0)))
        finish = self._event(self.worker_b, self.op_1, self._at(10, 9))
        again = self._event(self.worker_b, self.op_1, self._at(10, 12))
        other = self._event(self.worker_x, self.op_1, self._at(10, 20))
        self._send(self.terminal_1, finish, again, other)
        repair = self._repairs()
        self.assertEqual(self._scan(finish).result, "repair_finish")
        self.assertEqual(repair.finish_scan_id, self._scan(finish))
        self.assertEqual(self._scan(again).result, "ignored")
        self.assertEqual(self._scan(other).result, "conflict")
        self.assertFalse(self.production.date_finish)

    def test_earliest_holds(self):
        later = self._repair(self.worker_x, self._at(10, 30))
        earlier = self._repair(self.worker_b, self._at(10, 0))
        self._send(self.terminal_1, later)
        self.assertEqual(self._repairs().employee_id, self.worker_x)
        self._send(self.terminal_2, earlier)
        self.assertEqual(self._repairs().employee_id, self.worker_b)
        self.assertEqual(self._scan(later).result, "review")
        self.assertEqual(self._scan(earlier).result, "repair_start")

    def test_decided_stands(self):
        later = self._repair(self.worker_x, self._at(10, 30))
        self._send(self.terminal_1, later)
        repair = self._repairs()
        self.decided.add(repair.id)
        self.cleared = 0.0
        self._send(self.terminal_2, self._repair(self.worker_b, self._at(10, 0)))
        self.assertEqual(self._repairs(), repair)
        self.assertEqual(self._scan(later).result, "repair_start")

    def test_production_lookups(self):
        # a repair credit on an operation nobody is credited for leaves it uncredited
        self._send(self.terminal_1, self._event(self.worker_b, self.op_2, self._at(9, 0), type="repair"))
        self.assertTrue(
            self.env["mes.credit"].search([("operation_id", "=", self.op_2.id), ("kind", "=", "repair")])
        )
        self.assertNotIn(self.op_2, self.bundle._mes_credited_operations())
        self._send(self.terminal_1, self._event(self.worker_y, self.op_2, self._at(9, 30)))
        self.assertEqual(self._credit(self.op_2).filtered(lambda c: c.kind == "production").employee_id, self.worker_y)

    def test_index(self):
        self._send(self.terminal_1, self._repair(self.worker_b, self._at(10, 0)))
        first = self._repairs()
        self.decided.add(first.id)
        self._send(self.terminal_1, self._repair(self.worker_x, self._at(11, 0)))
        self.assertEqual(len(self._repairs()), 2)
        with mute_logger("odoo.sql_db"), self.assertRaises(psycopg2.IntegrityError):
            with self.env.cr.savepoint():
                self.production.copy({"employee_id": self.worker_b.id})

    def test_undo_repair(self):
        event = self._repair(self.worker_b, self._at(10, 0))
        self._send(self.terminal_1, event)
        self.assertTrue(self._repairs())
        self._send(self.terminal_1, self._undo(event, self._at(10, 0, 30)))
        self.assertEqual(self._scan(event).result, "undone")
        self.assertFalse(self._repairs())

    def test_by_hand(self):
        self._change(
            "repair", bundle_id=self.bundle.id, operation_id=self.op_1.id, employee_id=self.worker_b.id
        )
        repair = self._repairs()
        self.assertEqual((repair.employee_id, repair.source, repair.qty), (self.worker_b, "manual", 3.0))
        self.decided.add(repair.id)
        with self.assertRaises(UserError):
            self._change("remove", credit_id=repair.id)
        self.cleared = 0.0
        with self.assertRaises(UserError):
            self._change(
                "repair", bundle_id=self.bundle.id, operation_id=self.op_1.id, employee_id=self.worker_x.id
            )

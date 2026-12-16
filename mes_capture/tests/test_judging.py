# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from unittest.mock import patch

from psycopg2.errors import SerializationFailure

from odoo.tests import tagged
from odoo.tools import mute_logger

from odoo.addons.mes_capture.models.mes_credit import MesCredit
from odoo.addons.mes_capture.models.mes_scan import MesScan

from .common_capture import MesCaptureFlow


@tagged("post_install", "-at_install")
class TestJudging(MesCaptureFlow):
    def test_start_and_finish(self):
        # TC-CAP-01: three bundles started, the first finished; credits do not depend on finishes.
        b101, b102, b103 = self._generate(self._mo(), mode="list", qty_list="20 20 20")
        a, op = self.worker_a, self.op_1
        events = [
            self._event(a, op, self._at(8, 2), bundle=b101),
            self._event(a, op, self._at(8, 27), bundle=b101),
            self._event(a, op, self._at(8, 28), bundle=b102),
            self._event(a, op, self._at(9, 11), bundle=b103),
        ]
        acks = self._send(self.terminal_1, *events)
        self.assertEqual([ack["result"] for ack in acks], ["start", "finish", "start", "start"])
        credits = self._credit(op, b101) | self._credit(op, b102) | self._credit(op, b103)
        self.assertEqual(len(credits), 3)
        self.assertEqual(credits.employee_id, a)
        self.assertEqual(credits.mapped("qty"), [20.0, 20.0, 20.0])
        credit_101 = self._credit(op, b101)
        self.assertEqual(credit_101.date_start, self._utc(self._at(8, 2)))
        self.assertEqual(credit_101.date_finish, self._utc(self._at(8, 27)))
        self.assertFalse(self._credit(op, b102).date_finish)
        self.assertFalse(self._credit(op, b103).date_finish)

    def test_repeats_and_after_finish(self):
        # TC-CAP-02
        a, op = self.worker_a, self.op_1
        times = [self._at(8, 2, 0), self._at(8, 2, 10), self._at(8, 2, 45), self._at(8, 5)]
        acks = self._send(self.terminal_1, *[self._event(a, op, at) for at in times])
        self.assertEqual(
            [ack["result"] for ack in acks], ["start", "ignored", "finish", "ignored"]
        )

    def test_two_workers_offline(self):
        # TC-CAP-03: Y's later scan arrives first; X's earlier scan takes the credit.
        op = self.op_1
        event_y = self._event(self.worker_y, op, self._at(9, 5))
        event_x = self._event(self.worker_x, op, self._at(9, 0))
        self._send(self.terminal_2, event_y)
        self.assertEqual(self._credit(op).employee_id, self.worker_y)
        self._send(self.terminal_1, event_x)
        self.assertEqual(self._credit(op).employee_id, self.worker_x)
        self.assertEqual(self._scan(event_y).result, "conflict")
        self.assertEqual(self._scan(event_x).result, "start")
        self.assertEqual(self._items("conflict", scan_id=self._scan(event_y).id).state, "open")

    def test_arrival_order_independent(self):
        op = self.op_1
        outcomes = []
        for order in ((0, 1, 2, 3), (3, 2, 1, 0), (1, 3, 0, 2)):
            bundle = self._new_bundle()
            events = [
                self._event(self.worker_x, op, self._at(9, 0), bundle=bundle),
                self._event(self.worker_y, op, self._at(9, 5), bundle=bundle),
                self._event(self.worker_x, op, self._at(9, 40), bundle=bundle),
                self._event(self.worker_y, op, self._at(9, 41), bundle=bundle),
            ]
            for index in order:
                self._send(self.terminal_1, events[index])
            credit = self._credit(op, bundle)
            outcomes.append(
                (
                    credit.employee_id,
                    credit.date_start,
                    credit.date_finish,
                    tuple(self._scan(event).result for event in events),
                )
            )
        self.assertEqual(outcomes[0], outcomes[1])
        self.assertEqual(outcomes[0], outcomes[2])
        self.assertEqual(outcomes[0][0], self.worker_x)
        self.assertEqual(outcomes[0][3], ("start", "conflict", "finish", "conflict"))

    def test_undo(self):
        # TC-CAP-04, server side.
        a, op = self.worker_a, self.op_1
        wrong = self._event(a, op, self._at(10, 0, 0))
        self._send(self.terminal_1, wrong)
        undo = self._undo(wrong, self._at(10, 0, 40))
        acks = self._send(self.terminal_1, undo)
        self.assertEqual(acks[0]["result"], "undo_applied")
        self.assertEqual(self._scan(wrong).result, "undone")
        self.assertFalse(self._credit(op))
        self.assertFalse(self.env["mes.review"].search([("scan_id", "=", self._scan(wrong).id)]))
        later = self._event(self.worker_b, op, self._at(10, 5))
        self.assertEqual(self._send(self.terminal_1, later)[0]["result"], "start")
        self.assertEqual(self._credit(op).employee_id, self.worker_b)

        kept = self._event(a, self.op_2, self._at(10, 10))
        self._send(self.terminal_1, kept)
        too_late = self._undo(kept, self._at(10, 11, 15))
        self.assertEqual(self._send(self.terminal_1, too_late)[0]["result"], "undo_refused")
        self.assertEqual(self._scan(kept).result, "start")
        elsewhere = self._undo(kept, self._at(10, 10, 20))
        self.assertEqual(self._send(self.terminal_2, elsewhere)[0]["result"], "undo_refused")
        self.assertEqual(self._credit(self.op_2).employee_id, a)

    def test_duplicate_event(self):
        event = self._event(self.worker_a, self.op_1, self._at(8, 0))
        first = self._send(self.terminal_1, event)
        second = self._send(self.terminal_1, event)
        self.assertEqual(first, second)
        self.assertEqual(len(self._scan(event)), 1)

    def test_review_results(self):
        cancelled = self._new_bundle()
        cancelled._mes_cancel("Recut")
        company_2 = self.env["res.company"].create({"name": "MES Judge Co 2"})
        line = self.env["mrp.workcenter"].create(
            {
                "name": "MES Line J2",
                "company_id": company_2.id,
                "resource_calendar_id": company_2.resource_calendar_id.id,
            }
        )
        production = (
            self.env["mrp.production"]
            .with_company(company_2)
            .create({"product_id": self.plain.id, "bom_id": self.bom_no_ops.id, "product_qty": 5})
        )
        foreign = self.env["mes.bundle"].create(
            {"production_id": production.id, "qty": 5, "line_id": line.id}
        )
        a = self.worker_a
        cases = [
            (self._event(False, self.op_1, self._at(8, 0)), "unknown_badge"),
            (self._event(a, self.op_1, self._at(8, 1), coupon="M999999999-1"), "unknown_coupon"),
            (self._event(a, self.op_m, self._at(8, 2)), "unknown_coupon"),
            (self._event(a, self.op_1, self._at(8, 3), coupon="M%d-%d" % (foreign.id, self.op_1.id)), "unknown_coupon"),
            (self._event(a, self.op_1, self._at(8, 4), bundle=cancelled), "cancelled_bundle"),
        ]
        for event, review_type in cases:
            ack = self._send(self.terminal_1, event)[0]
            self.assertEqual(ack["result"], "review", review_type)
            self.assertTrue(self._items(review_type, scan_id=self._scan(event).id), review_type)
        self.assertFalse(self.env["mes.credit"].search([("employee_id", "=", a.id)]))

    def test_unverified_clock(self):
        event = self._event(self.worker_a, self.op_1, self._at(8, 0), verified=False)
        self.assertEqual(self._send(self.terminal_1, event)[0]["result"], "start")
        self.assertEqual(self._credit(self.op_1).employee_id, self.worker_a)
        self.assertTrue(self._items("clock", scan_id=self._scan(event).id))

    def test_credit_date_local(self):
        # TC-EM-08: 06:30 local is 23:30 UTC the day before.
        event = self._event(self.worker_a, self.op_1, self._at(6, 30))
        self._send(self.terminal_1, event)
        credit = self._credit(self.op_1)
        self.assertEqual(credit.date_start.date(), self._utc(self._at(6, 30)).date())
        self.assertNotEqual(credit.date_start.date(), credit.credit_date)
        self.assertEqual(credit.credit_date, self._at(6, 30).date())

    def test_fixed_credit_stands(self):
        op = self.op_1
        self._send(self.terminal_2, self._event(self.worker_y, op, self._at(9, 5)))
        self._change("move", credit_id=self._credit(op).id, employee_id=self.worker_z.id)
        earlier = self._event(self.worker_x, op, self._at(9, 0))
        self.assertEqual(self._send(self.terminal_1, earlier)[0]["result"], "conflict")
        self.assertEqual(self._credit(op).employee_id, self.worker_z)

    def test_removed_credit_not_recreated(self):
        op = self.op_1
        self._send(self.terminal_2, self._event(self.worker_y, op, self._at(9, 5)))
        self._change("remove", credit_id=self._credit(op).id)
        later = self._event(self.worker_x, op, self._at(9, 10))
        self.assertEqual(self._send(self.terminal_1, later)[0]["result"], "ignored")
        self.assertFalse(self._credit(op))

    def test_change_refused_keeps_holder(self):
        op = self.op_1
        self._send(self.terminal_2, self._event(self.worker_y, op, self._at(9, 5)))
        with patch.object(MesCredit, "_mes_change_refusal", lambda credit: "Closed period"):
            earlier = self._event(self.worker_x, op, self._at(9, 0))
            self.assertEqual(self._send(self.terminal_1, earlier)[0]["result"], "conflict")
        self.assertEqual(self._credit(op).employee_id, self.worker_y)

    def test_conflict_item_resolves(self):
        op = self.op_1
        event_x = self._event(self.worker_x, op, self._at(9, 0))
        event_y = self._event(self.worker_y, op, self._at(9, 5))
        self._send(self.terminal_1, event_x)
        self._send(self.terminal_2, event_y)
        item = self._items("conflict", scan_id=self._scan(event_y).id)
        self.assertEqual(item.state, "open")
        self._send(self.terminal_1, self._undo(event_x, self._at(9, 0, 30)))
        self.assertEqual(self._credit(op).employee_id, self.worker_y)
        self.assertEqual(item.state, "resolved")

    def test_concurrency_reraised(self):
        # A lost lock or serialization race fails the whole sync, so that Odoo retries it.
        original = MesScan._mes_process

        def racing(scan):
            if scan.badge == "RACE":
                raise SerializationFailure("could not serialize access due to concurrent update")
            return original(scan)

        good = self._event(self.worker_a, self.op_1, self._at(8, 0))
        bad = self._event(self.worker_b, self.op_2, self._at(8, 1), badge="RACE")
        # The savepoint stands in for the request's rollback, which a direct _mes_sync call lacks.
        with patch.object(MesScan, "_mes_process", racing), self.assertRaises(
            SerializationFailure
        ), self.env.cr.savepoint():
            self._send(self.terminal_1, good, bad)
        self.assertFalse(self._scan(good))
        self.assertFalse(self._scan(bad))
        self.assertFalse(self._items("error", company_id=self.company.id))

    def test_error_stored(self):
        original = MesScan._mes_process

        def flaky(scan):
            if scan.badge == "BOOM":
                raise ValueError("boom")
            return original(scan)

        bad = self._event(self.worker_a, self.op_1, self._at(8, 0), badge="BOOM")
        good = self._event(self.worker_b, self.op_2, self._at(8, 1))
        # The failure is logged with its traceback on purpose; muted here.
        with patch.object(MesScan, "_mes_process", flaky), mute_logger("odoo.addons.mes_capture.models.mes_scan"):
            acks = self._send(self.terminal_1, bad, good)
        self.assertEqual([ack["result"] for ack in acks], ["error", "start"])
        self.assertEqual(self._scan(bad).result, "error")
        self.assertTrue(self._items("error", scan_id=self._scan(bad).id))

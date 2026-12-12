# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from psycopg2 import IntegrityError

from odoo import Command, fields
from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import MesCaptureCommon


@tagged("post_install", "-at_install")
class TestBundle(MesCaptureCommon):
    def test_generate_by_size(self):
        production = self._mo(qty=230)
        wizard = self._wizard(production, bundle_size=50, shade="A")
        self.assertEqual(wizard.difference, 0.0)
        bundles = wizard._mes_generate()
        self.assertEqual(bundles.mapped("qty"), [50.0, 50.0, 50.0, 50.0, 30.0])
        self.assertEqual(bundles.mapped("number"), [1, 2, 3, 4, 5])
        self.assertEqual(
            bundles.mapped("name"), ["%s-%02d" % (production.name, n) for n in range(1, 6)]
        )
        self.assertEqual(set(bundles.mapped("state")), {"open"})
        self.assertEqual(bundles.line_id, self.line_1)
        self.assertEqual(set(bundles.mapped("shade")), {"A"})

    def test_generate_by_size_default(self):
        self.company.mes_bundle_size = 40
        production = self._mo(qty=100)
        wizard = self._wizard(production)
        self.assertEqual(wizard.bundle_size, 40.0)
        self.assertEqual(wizard._mes_generate().mapped("qty"), [40.0, 40.0, 20.0])

    def test_nothing_left_refused(self):
        production = self._mo(qty=230)
        self._generate(production, bundle_size=50)
        with self.assertRaises(UserError):
            self._generate(production, bundle_size=50)
        wizard = self._wizard(production, mode="list", qty_list="10")
        self.assertEqual(wizard.difference, 10.0)
        bundle = wizard._mes_generate()
        self.assertEqual(bundle.number, 6)

    def test_numbering_after_cancel(self):
        production = self._mo()
        bundles = self._generate(production, mode="list", qty_list="10 10 10")
        bundles[2]._mes_cancel("Miscount")
        new = self._generate(production, mode="list", qty_list="20 20")
        self.assertEqual(new.mapped("number"), [4, 5])

    def test_list_invalid(self):
        production = self._mo()
        for qty_list in ("50 abc", "0", ""):
            wizard = self._wizard(production, mode="list", qty_list=qty_list)
            self.assertTrue(wizard.preview)
            with self.assertRaises(UserError):
                wizard._mes_generate()
        self.assertFalse(production.mes_bundle_ids)

    def test_generate_states(self):
        draft = self._mo(confirm=False)
        with self.assertRaises(UserError):
            self._generate(draft, mode="list", qty_list="10")
        cancelled = self._mo()
        cancelled.action_cancel()
        with self.assertRaises(UserError):
            self._generate(cancelled, mode="list", qty_list="10")
        self.assertFalse((draft | cancelled).mes_bundle_ids)

    def test_generate_without_operations(self):
        production = self._mo(product=self.plain, bom=self.bom_no_ops)
        with self.assertRaises(UserError):
            self._generate(production, mode="list", qty_list="10")

    def test_default_line(self):
        production = self._mo()
        self._generate(production, mode="list", qty_list="10", line_id=self.line_2.id)
        Wizard = self.env["mes.bundle.generate"]
        self.assertEqual(Wizard.new({"production_id": production.id}).line_id, self.line_2)
        self.assertFalse(Wizard.new({"production_id": self._mo().id}).line_id)

    def test_qty_locked_after_print(self):
        bundle = self._generate(self._mo(), mode="list", qty_list="10")
        bundle.qty = 12
        self.assertEqual(bundle.qty, 12.0)
        bundle.printed_at = fields.Datetime.now()
        with self.assertRaises(UserError):
            bundle.qty = 14
        bundle.write({"shade": "B", "line_id": self.line_2.id})
        self.assertEqual(bundle.line_id, self.line_2)

    def test_cancel(self):
        bundle = self._generate(self._mo(), mode="list", qty_list="10")
        self.env["mes.bundle.cancel"].create(
            {"bundle_ids": [Command.set(bundle.ids)], "reason": "Miscount"}
        ).action_confirm()
        self.assertEqual(bundle.state, "cancelled")
        self.assertEqual(bundle.cancel_reason, "Miscount")
        with self.assertRaises(UserError):
            bundle._mes_cancel("Again")
        other = self._generate(self._mo(), mode="list", qty_list="10")
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError), self.env.cr.savepoint():
            self.env["mes.bundle.cancel"].create({"bundle_ids": [Command.set(other.ids)]})
            self.env.flush_all()

    def test_unlink_printed_refused(self):
        printed, unprinted = self._generate(self._mo(), mode="list", qty_list="10 10")
        printed.printed_at = fields.Datetime.now()
        with self.assertRaises(UserError):
            printed.unlink()
        unprinted.unlink()
        self.assertFalse(unprinted.exists())

    def test_constraints(self):
        production = self._mo()
        bundle = self._generate(production, mode="list", qty_list="10")
        Bundle = self.env["mes.bundle"]
        base = {"production_id": production.id, "line_id": self.line_1.id}
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError), self.env.cr.savepoint():
            Bundle.create(dict(base, qty=0))
            self.env.flush_all()
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError), self.env.cr.savepoint():
            Bundle.create(dict(base, qty=5, number=bundle.number))
            self.env.flush_all()

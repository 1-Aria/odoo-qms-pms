# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from unittest.mock import patch

from odoo.exceptions import UserError
from odoo.tests import Form, tagged

from odoo.addons.mes_capture.models.mes_bundle import MesBundle

from .common import MesCaptureCommon


@tagged("post_install", "-at_install")
class TestMoHooks(MesCaptureCommon):
    def _mark_done_with_backorder(self, production, qty_producing):
        mo_form = Form(production)
        mo_form.qty_producing = qty_producing
        production = mo_form.save()
        production.move_raw_ids.picked = True
        action = production.button_mark_done()
        # As in odoo/addons/mrp/tests/test_backorder.py:63-69
        backorder = Form(self.env["mrp.production.backorder"].with_context(**action["context"]))
        backorder.save().action_backorder()
        return production.procurement_group_id.mrp_production_ids - production

    def test_mo_cancel_cancels_bundles(self):
        production = self._mo()
        bundles = self._generate(production, mode="list", qty_list="10 10 10")
        bundles[2]._mes_cancel("Own reason")
        production.action_cancel()
        self.assertEqual(production.state, "cancel")
        self.assertEqual(set(bundles.mapped("state")), {"cancelled"})
        self.assertEqual(bundles[:2].mapped("cancel_reason"), ["MO cancelled", "MO cancelled"])
        self.assertEqual(bundles[2].cancel_reason, "Own reason")

    def test_mo_cancel_through_moves(self):
        production = self._mo()
        bundles = self._generate(production, mode="list", qty_list="10 10")
        production.move_raw_ids._action_cancel()
        self.assertEqual(production.state, "cancel")
        self.assertEqual(set(bundles.mapped("state")), {"cancelled"})

    def test_backorder_moves_bundles(self):
        production = self._mo(qty=100)
        bundles = self._generate(production, mode="list", qty_list="50 50")
        names = bundles.mapped("name")
        original_name = production.name
        backorder = self._mark_done_with_backorder(production, 50)
        self.assertEqual(len(backorder), 1)
        self.assertEqual(bundles.production_id, backorder)
        self.assertEqual(bundles.mapped("name"), names)
        self.assertNotEqual(production.name, original_name)
        new = self._generate(backorder, mode="list", qty_list="10")
        self.assertEqual(new.number, 3)

    def test_backorder_hook_respects_stay(self):
        production = self._mo(qty=100)
        bundle_1, bundle_2 = self._generate(production, mode="list", qty_list="50 50")
        with patch.object(
            MesBundle, "_mes_stays_on_done_mo", new=lambda bundle: bundle.id == bundle_1.id
        ):
            backorder = self._mark_done_with_backorder(production, 50)
        self.assertEqual(bundle_1.production_id, production)
        self.assertEqual(bundle_2.production_id, backorder)

    def test_split_wizard_moves_nothing(self):
        production = self._mo(qty=100)
        bundles = self._generate(production, mode="list", qty_list="50 50")
        production._split_productions({production: [60, 40]})
        self.assertEqual(bundles.production_id, production)

    def test_split_refused(self):
        production = self._mo(qty=100)
        bundles = self._generate(production, mode="list", qty_list="50")
        with self.assertRaises(UserError):
            production.action_split()
        bundles._mes_cancel("Recut")
        self.assertIsInstance(production.action_split(), dict)

    def test_merge_refused(self):
        mo_a = self._mo(qty=50)
        mo_b = self._mo(qty=50)
        self._generate(mo_a, mode="list", qty_list="50")
        with self.assertRaises(UserError):
            (mo_a | mo_b).action_merge()

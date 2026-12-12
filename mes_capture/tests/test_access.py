# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import AccessError
from odoo.tests import tagged

from .common import MesCaptureCommon


@tagged("post_install", "-at_install")
class TestAccess(MesCaptureCommon):
    def test_manager_is_supervisor(self):
        self.assertTrue(self.manager.has_group("mes_capture.group_mes_supervisor"))
        self.assertFalse(self.planner.has_group("mes_capture.group_mes_supervisor"))

    def test_planner(self):
        production = self._mo()
        env = self._as(self.planner)
        bundles = (
            env["mes.bundle.generate"]
            .create(
                {
                    "production_id": production.id,
                    "line_id": self.line_1.id,
                    "mode": "list",
                    "qty_list": "10",
                }
            )
            ._mes_generate()
        )
        self.assertEqual(len(bundles), 1)
        with self.assertRaises(AccessError):
            env["mes.terminal"].create({"name": "Planner terminal"})
        with self.assertRaises(AccessError):
            bundles.unlink()
        self.assertEqual(env["mes.section"].browse(self.sec_front.id).name, "Front")
        with self.assertRaises(AccessError):
            env["mes.section"].create({"code": "PLANNER-X", "name": "Planner section"})

    def test_supervisor_reads_mo(self):
        production = self._mo()
        bundle = self._generate(production, mode="list", qty_list="10")
        env = self._as(self.supervisor)
        as_supervisor = env["mes.bundle"].browse(bundle.id)
        self.assertEqual(as_supervisor.production_id.display_name, production.display_name)
        self.assertEqual(as_supervisor.production_state, "confirmed")
        self.assertTrue(as_supervisor.product_id.display_name)
        self.assertEqual(as_supervisor.line_id.display_name, self.line_1.display_name)
        as_supervisor.line_id = self.line_2
        self.assertEqual(bundle.line_id, self.line_2)
        with self.assertRaises(AccessError):
            env["mrp.production"].browse(production.id).write({"origin": "Supervisor"})
        with self.assertRaises(AccessError):
            env["stock.move"].browse(production.move_raw_ids[:1].id).read(["product_uom_qty"])

    def test_supervisor_terminals(self):
        env = self._as(self.supervisor)
        terminal = env["mes.terminal"].create({"name": "Supervisor terminal"})
        # The test user has no email address, like many line leaders.
        terminal._mes_new_token()
        self.assertTrue(terminal.has_token)
        with self.assertRaises(AccessError):
            terminal.read(["token_hash"])
        terminal.action_revoke_token()
        self.assertFalse(terminal.has_token)

    def test_company_rule(self):
        company_2 = self.env["res.company"].create({"name": "MES Test Co 2"})
        # A work centre otherwise takes the current company's calendar.
        line = self.env["mrp.workcenter"].create(
            {
                "name": "MES Line C2",
                "company_id": company_2.id,
                "resource_calendar_id": company_2.resource_calendar_id.id,
            }
        )
        production = (
            self.env["mrp.production"]
            .with_company(company_2)
            .create({"product_id": self.plain.id, "bom_id": self.bom_no_ops.id, "product_qty": 10})
        )
        bundle = self.env["mes.bundle"].create(
            {"production_id": production.id, "qty": 10, "line_id": line.id}
        )
        terminal = self.env["mes.terminal"].create({"name": "C2 terminal", "company_id": company_2.id})
        env = self._as(self.supervisor)
        self.assertFalse(env["mes.bundle"].search([("id", "=", bundle.id)]))
        self.assertFalse(env["mes.terminal"].search([("id", "=", terminal.id)]))

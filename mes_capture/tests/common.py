# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import uuid

from odoo import Command
from odoo.tests import TransactionCase


class MesCaptureCommon(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # A company of its own keeps the tests apart from the instance's records.
        cls.company = cls.env["res.company"].create({"name": "MES Test Co"})
        cls.env = cls.env(
            context=dict(
                cls.env.context,
                allowed_company_ids=[cls.company.id, *cls.env.companies.ids],
            )
        )
        cls.warehouse = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.company.id)], limit=1
        )
        Workcenter = cls.env["mrp.workcenter"]
        cls.line_1 = Workcenter.create({"name": "MES Line 1", "company_id": cls.company.id})
        cls.line_2 = Workcenter.create({"name": "MES Line 2", "company_id": cls.company.id})

        # Section codes are unique and the instance holds real sections.
        prefix = uuid.uuid4().hex[:8]
        Section = cls.env["mes.section"]
        cls.sec_front = Section.create({"code": f"{prefix}-F", "name": "Front", "sequence": 10})
        cls.sec_body = Section.create({"code": f"{prefix}-B", "name": "Body", "sequence": 20})

        cls.size_attr = cls.env["product.attribute"].create(
            {
                "name": "MES Size",
                "create_variant": "always",
                "value_ids": [Command.create({"name": "S"}), Command.create({"name": "M"})],
            }
        )
        cls.size_s, cls.size_m = cls.size_attr.value_ids.sorted("id")
        cls.style = cls.env["product.template"].create(
            {
                "name": "MES Style",
                "is_storable": True,
                "attribute_line_ids": [
                    Command.create(
                        {
                            "attribute_id": cls.size_attr.id,
                            "value_ids": [Command.set(cls.size_attr.value_ids.ids)],
                        }
                    )
                ],
            }
        )
        cls.variant_s = cls._variant(cls.size_s)
        cls.variant_m = cls._variant(cls.size_m)
        ptav_m = cls.style.attribute_line_ids.product_template_value_ids.filtered(
            lambda value: value.product_attribute_value_id == cls.size_m
        )
        cls.fabric = cls.env["product.product"].create({"name": "MES Fabric", "is_storable": True})
        cls.bom = cls.env["mrp.bom"].create(
            {
                "product_tmpl_id": cls.style.id,
                "product_qty": 1.0,
                "type": "normal",
                "company_id": cls.company.id,
                # mrp_bom_version creates BoMs archived outside test runs
                "active": True,
                "bom_line_ids": [Command.create({"product_id": cls.fabric.id, "product_qty": 1.0})],
                "operation_ids": [
                    Command.create(
                        {
                            "name": "Placket attach",
                            "workcenter_id": cls.line_1.id,
                            "sequence": 10,
                            "mes_section_id": cls.sec_front.id,
                        }
                    ),
                    Command.create(
                        {
                            "name": "Shoulder join",
                            "workcenter_id": cls.line_1.id,
                            "sequence": 20,
                            "mes_section_id": cls.sec_body.id,
                        }
                    ),
                    Command.create(
                        {
                            "name": "Size M reinforcement",
                            "workcenter_id": cls.line_1.id,
                            "sequence": 30,
                            "bom_product_template_attribute_value_ids": [Command.set(ptav_m.ids)],
                        }
                    ),
                ],
            }
        )
        cls.op_1, cls.op_2, cls.op_m = cls.bom.operation_ids.sorted("sequence")
        cls.plain = cls.env["product.product"].create({"name": "MES Plain", "is_storable": True})
        cls.bom_no_ops = cls.env["mrp.bom"].create(
            {
                "product_tmpl_id": cls.plain.product_tmpl_id.id,
                "product_qty": 1.0,
                "type": "normal",
                "active": True,
                "bom_line_ids": [Command.create({"product_id": cls.fabric.id, "product_qty": 1.0})],
            }
        )
        cls.planner = cls._user("test.mes.planner", ["mrp.group_mrp_user"])
        cls.supervisor = cls._user(
            "test.mes.supervisor", ["base.group_user", "mes_capture.group_mes_supervisor"]
        )
        cls.manager = cls._user("test.mes.manager", ["mrp.group_mrp_manager"])

    @classmethod
    def _variant(cls, value):
        return cls.style.product_variant_ids.filtered(
            lambda product: value in product.product_template_attribute_value_ids.product_attribute_value_id
        )

    @classmethod
    def _user(cls, login, groups):
        return cls.env["res.users"].create(
            {
                "name": login,
                "login": login,
                "company_id": cls.company.id,
                "company_ids": [Command.set(cls.company.ids)],
                "groups_id": [Command.set([cls.env.ref(group).id for group in groups])],
            }
        )

    def _as(self, user):
        return self.env(
            user=user,
            context=dict(self.env.context, allowed_company_ids=[self.company.id]),
        )

    def _mo(self, product=None, qty=230, confirm=True, bom=None):
        production = self.env["mrp.production"].create(
            {
                "product_id": (product or self.variant_s).id,
                "bom_id": (bom or self.bom).id,
                "product_qty": qty,
            }
        )
        if confirm:
            production.action_confirm()
        return production

    def _wizard(self, production, **vals):
        return self.env["mes.bundle.generate"].create(
            dict({"production_id": production.id, "line_id": self.line_1.id}, **vals)
        )

    def _generate(self, production, **vals):
        return self._wizard(production, **vals)._mes_generate()

# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models
from odoo.exceptions import UserError

BUNDLE_GROUPS = "mrp.group_mrp_user,mes_capture.group_mes_supervisor"


class MrpProduction(models.Model):
    _inherit = "mrp.production"

    # Restricted to the groups that can read bundles: stock users read MOs too.
    mes_bundle_ids = fields.One2many(
        comodel_name="mes.bundle",
        inverse_name="production_id",
        string="Bundles",
        groups=BUNDLE_GROUPS,
    )
    mes_bundle_count = fields.Integer(
        compute="_compute_mes_bundle_count", groups=BUNDLE_GROUPS
    )

    def _compute_mes_bundle_count(self):
        for production in self:
            production.mes_bundle_count = len(
                production.mes_bundle_ids.filtered(lambda bundle: bundle.state == "open")
            )

    def _mes_open_bundles(self):
        return self.sudo().mes_bundle_ids.filtered(lambda bundle: bundle.state == "open")

    def _action_cancel(self):
        # Moves cancelled elsewhere cancel the MO through here, not through action_cancel;
        # an MO with a flexible BoM may end up done instead, so check the state afterwards.
        res = super()._action_cancel()
        bundles = self.filtered(lambda production: production.state == "cancel")._mes_open_bundles()
        if bundles:
            # Credits already earned stay: the work was done (TD-OPEN-14).
            bundles.with_context(mes_mo_cancel=True)._mes_cancel(self.env._("MO cancelled"))
        return res

    def button_mark_done(self):
        return super(
            MrpProduction, self.with_context(mes_bundle_backorder=True)
        ).button_mark_done()

    def _split_productions(self, *args, **kwargs):
        productions = super()._split_productions(*args, **kwargs)
        if self.env.context.get("mes_bundle_backorder"):
            # The result lists each original followed by its backorders.
            original = None
            moved = set()
            for production in productions:
                if production in self:
                    original = production
                elif original and original.id not in moved:
                    moved.add(original.id)
                    bundles = original._mes_open_bundles().filtered(
                        lambda bundle: not bundle._mes_stays_on_done_mo()
                    )
                    if bundles:
                        bundles.write({"production_id": production.id})
        return productions

    def _pre_action_split_merge_hook(self, merge=False, split=False):
        res = super()._pre_action_split_merge_hook(merge=merge, split=split)
        if merge or split:
            with_bundles = self.filtered(lambda production: production._mes_open_bundles())
            if with_bundles:
                raise UserError(
                    self.env._(
                        "%(mos)s cannot be split or merged: they have bundles. "
                        "Cancel the bundles first.",
                        mos=", ".join(with_bundles.mapped("name")),
                    )
                )
        return res

    def action_mes_generate_bundles(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Generate Bundles"),
            "res_model": "mes.bundle.generate",
            "view_mode": "form",
            "target": "new",
            "context": {"default_production_id": self.id},
        }

    def action_mes_view_bundles(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id("mes_capture.action_mes_bundle")
        action["domain"] = [("production_id", "=", self.id)]
        action["context"] = {"default_production_id": self.id, "search_default_open": 1}
        return action

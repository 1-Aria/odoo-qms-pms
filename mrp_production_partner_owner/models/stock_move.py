# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models
from odoo.tools import float_compare


class StockMove(models.Model):
    _inherit = "stock.move"

    def _get_owner_production(self):
        """The manufacturing order the move works for: its own (components,
        finished goods), else the order whose components it supplies (Pick
        Components, Resupply Subcontractor)."""
        self.ensure_one()
        production = self.raw_material_production_id or self.production_id
        if not production:
            production = self.move_dest_ids.raw_material_production_id[:1]
        return production

    def _action_assign(self, force_qty=False):
        # OCA stock_owner_restriction restricts by operation type; one Pick
        # Components type serves every order, so the order decides here through
        # the same context key (stock_owner_restriction/models/stock_quant.py).
        by_owner = {}
        others = self.browse()
        for move in self:
            production = move._get_owner_production()
            # A chained move reserves what its origin moves brought, line by line with
            # their owners (stock/models/stock_move.py, _action_assign): the owner was
            # chosen when the origin reserved. Forcing it here would turn the unowned
            # lines into the owner's.
            if production and not (
                move.move_orig_ids and not move._should_bypass_reservation()
            ):
                by_owner.setdefault(production.owner_id, self.browse())
                by_owner[production.owner_id] |= move
            else:
                others |= move
        res = None
        if others:
            res = super(StockMove, others)._action_assign(force_qty=force_qty)
        for owner, moves in by_owner.items():
            if owner:
                super(
                    StockMove, moves.with_context(force_restricted_owner_id=owner)
                )._action_assign(force_qty=force_qty)
                missing = moves.filtered(
                    lambda m: m.state in ("confirmed", "partially_available")
                )
                if missing:
                    super(
                        StockMove, missing.with_context(force_restricted_owner_id=False)
                    )._action_assign(force_qty=force_qty)
            else:
                super(
                    StockMove, moves.with_context(force_restricted_owner_id=False)
                )._action_assign(force_qty=force_qty)
        return res

    def _prepare_move_line_vals(self, quantity=None, reserved_quant=None):
        vals = super()._prepare_move_line_vals(
            quantity=quantity, reserved_quant=reserved_quant
        )
        if not reserved_quant:
            production = self._get_owner_production()
            # Finished goods take the owner only when they belong to it (order
            # processing keeps them the company's).
            if production.owner_id and (
                not self.production_id or production.production_owned
            ):
                vals["owner_id"] = production.owner_id.id
        return vals

    def _get_company_supply(self, location, lot):
        """The company's material (no owner) the order's transfers brought or reserved
        for this component, less what the component lines of the order and its
        backorders take of it, and the part of it on transfers not done."""
        self.ensure_one()
        production = self.raw_material_production_id
        supply = production._get_owner_supply_moves(self).move_line_ids.filtered(
            lambda line: not line.owner_id
            and line.state != "cancel"
            and line.location_dest_id == location
            and line.lot_id == lot
        )
        orders = production | production.procurement_group_id.mrp_production_ids
        taken = orders.move_raw_ids.move_line_ids.filtered(
            lambda line: line.product_id == self.product_id
            and not line.owner_id
            and line.state != "cancel"
            and line.location_id == location
            and line.lot_id == lot
        )
        pending = supply.filtered(lambda line: line.state != "done")
        return (
            sum(supply.mapped("quantity_product_uom")) - sum(taken.mapped("quantity_product_uom")),
            sum(pending.mapped("quantity_product_uom")),
        )

    def _settle_component_owner(self):
        """Take from the company the quantity the order's owner has no stock for, as
        far as the order's own transfers brought the company's material."""
        self.ensure_one()
        owner = self.raw_material_production_id.owner_id
        rounding = self.product_id.uom_id.rounding
        # Without reserved quant a line is given the order's owner (see
        # _prepare_move_line_vals), also when its transfer is validated afterwards.
        owner_lines = self.move_line_ids.filtered(
            lambda line: line.picked and line.owner_id == owner and not line.package_id
        )
        for (location, lot), lines in owner_lines.grouped(
            lambda line: (line.location_id, line.lot_id)
        ).items():
            here = self.move_line_ids.filtered(
                lambda line: line.location_id == location and line.lot_id == lot and not line.package_id
            )
            quants = self.env["stock.quant"].sudo().search(
                [
                    ("product_id", "=", self.product_id.id),
                    ("location_id", "=", location.id),
                    ("lot_id", "=", lot.id),
                    ("package_id", "=", False),
                    ("owner_id", "in", (False, owner.id)),
                ]
            )
            owner_quants = quants.filtered("owner_id")
            company_quants = quants - owner_quants
            reserved_by_others = sum(owner_quants.mapped("reserved_quantity")) - sum(
                here.filtered(lambda line: line.owner_id == owner).mapped("quantity_product_uom")
            )
            free = sum(owner_quants.mapped("quantity")) - max(0, reserved_by_others)
            short = sum(lines.mapped("quantity_product_uom")) - max(0, free)
            supply, pending = self._get_company_supply(location, lot)
            company_stock = sum(company_quants.mapped("quantity")) - sum(
                here.filtered(lambda line: not line.owner_id).mapped("quantity_product_uom")
            )
            to_company = min(short, supply, max(0, company_stock) + pending)
            for line in lines.sorted("id", reverse=True):
                if float_compare(to_company, 0, precision_rounding=rounding) <= 0:
                    break
                quantity = line.quantity_product_uom
                if float_compare(quantity, to_company, precision_rounding=rounding) <= 0:
                    line.write({"owner_id": False})
                    to_company -= quantity
                    continue
                part = self.product_id.uom_id._compute_quantity(
                    to_company, line.product_uom_id, rounding_method="HALF-UP"
                )
                line.write({"quantity": line.quantity - part})
                line.copy({"quantity": part, "owner_id": False, "picked": True})
                break

    def _get_dest_account(self, accounts_data):
        # The company's own components consumed for an owner are charged to cost
        # of sales: they are invoiced to the owner.
        if (
            self.raw_material_production_id.owner_id
            and self.raw_material_production_id.production_owned
            and self._is_production_consumed()
            and accounts_data.get("expense")
        ):
            return accounts_data["expense"].id
        return super()._get_dest_account(accounts_data)

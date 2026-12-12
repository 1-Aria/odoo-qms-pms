# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import math
import re

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare, float_round

QTY_SPLIT_RE = re.compile(r"[,;\s]+")
# A guard against a bundle size typed far too small.
MAX_BUNDLES = 1000


class MesBundleGenerate(models.TransientModel):
    _name = "mes.bundle.generate"
    _description = "Generate Bundles"

    production_id = fields.Many2one(
        comodel_name="mrp.production", required=True, readonly=True, ondelete="cascade"
    )
    company_id = fields.Many2one(related="production_id.company_id")
    product_uom_id = fields.Many2one(related="production_id.product_uom_id")
    mo_qty = fields.Float(string="MO Quantity", related="production_id.product_qty")
    bundled_qty = fields.Float(
        string="Already Bundled",
        digits="Product Unit of Measure",
        compute="_compute_bundled_qty",
    )
    mode = fields.Selection(
        selection=[("size", "By bundle size"), ("list", "Quantity per bundle")],
        required=True,
        default="size",
    )
    bundle_size = fields.Float(
        digits="Product Unit of Measure",
        compute="_compute_bundle_size",
        store=True,
        readonly=False,
        precompute=True,
    )
    qty_list = fields.Char(
        string="Quantities",
        help="One quantity per bundle, separated by spaces or commas, e.g. 50 50 48 52.",
    )
    shade = fields.Char()
    line_id = fields.Many2one(
        comodel_name="mrp.workcenter",
        string="Line",
        required=True,
        check_company=True,
        compute="_compute_line_id",
        store=True,
        readonly=False,
        precompute=True,
    )
    preview = fields.Char(compute="_compute_preview")
    difference = fields.Float(digits="Product Unit of Measure", compute="_compute_preview")

    @api.depends("production_id.mes_bundle_ids.qty", "production_id.mes_bundle_ids.state")
    def _compute_bundled_qty(self):
        for wizard in self:
            wizard.bundled_qty = sum(
                wizard.production_id._mes_open_bundles().mapped("qty")
            )

    @api.depends("production_id")
    def _compute_bundle_size(self):
        for wizard in self:
            wizard.bundle_size = wizard.production_id.company_id.mes_bundle_size

    @api.depends("production_id")
    def _compute_line_id(self):
        for wizard in self:
            last = wizard.production_id.sudo().mes_bundle_ids.sorted("number")[-1:]
            wizard.line_id = last.line_id.id

    @api.depends("mode", "bundle_size", "qty_list", "bundled_qty", "mo_qty")
    def _compute_preview(self):
        for wizard in self:
            if not wizard.production_id:
                wizard.preview = False
                wizard.difference = 0.0
                continue
            try:
                quantities = wizard._mes_quantities()
            except UserError as error:
                wizard.preview = error.args[0]
                wizard.difference = 0.0
                continue
            wizard.preview = self.env._(
                "%(count)s bundles: %(quantities)s",
                count=len(quantities),
                quantities=self._mes_format_quantities(quantities),
            )
            wizard.difference = wizard.bundled_qty + sum(quantities) - wizard.mo_qty

    @api.model
    def _mes_format_quantities(self, quantities):
        """Runs of equal quantities written once: 50 × 4, 30."""
        parts = []
        for qty in quantities:
            if parts and parts[-1][0] == qty:
                parts[-1][1] += 1
            else:
                parts.append([qty, 1])
        return ", ".join(
            "%g × %d" % (qty, count) if count > 1 else "%g" % qty for qty, count in parts
        )

    def _mes_quantities(self):
        """The quantities of the bundles to create, or a UserError saying why there are none."""
        self.ensure_one()
        rounding = self.production_id.product_uom_id.rounding or 0.01
        if self.mode == "size":
            remaining = self.mo_qty - self.bundled_qty
            if float_compare(remaining, 0.0, precision_rounding=rounding) <= 0:
                raise UserError(
                    self.env._(
                        "The manufacturing order is already bundled (%(bundled)s of %(qty)s). "
                        "Choose Quantity per bundle to add bundles.",
                        bundled="%g" % self.bundled_qty,
                        qty="%g" % self.mo_qty,
                    )
                )
            if float_compare(self.bundle_size, 0.0, precision_rounding=rounding) <= 0:
                raise UserError(self.env._("The bundle size must be positive."))
            if remaining / self.bundle_size > MAX_BUNDLES:
                raise UserError(
                    self.env._(
                        "That makes more than %(max)s bundles: check the bundle size.",
                        max=MAX_BUNDLES,
                    )
                )
            quantities = []
            while float_compare(remaining, self.bundle_size, precision_rounding=rounding) > 0:
                quantities.append(self.bundle_size)
                remaining -= self.bundle_size
            quantities.append(float_round(remaining, precision_rounding=rounding))
            return quantities
        try:
            quantities = [float(entry) for entry in QTY_SPLIT_RE.split(self.qty_list or "") if entry]
        except ValueError:
            quantities = []
        if (
            not quantities
            or len(quantities) > MAX_BUNDLES
            or any(
                not math.isfinite(qty) or float_compare(qty, 0.0, precision_rounding=rounding) <= 0
                for qty in quantities
            )
        ):
            raise UserError(
                self.env._(
                    "Enter one positive quantity per bundle, separated by spaces or commas."
                )
            )
        return quantities

    def _mes_generate(self):
        self.ensure_one()
        production = self.production_id
        if production.state not in ("confirmed", "progress", "to_close"):
            raise UserError(
                self.env._(
                    "Bundles can be generated only for confirmed or running manufacturing orders."
                )
            )
        if not self.env["mes.bundle"]._mes_production_operations(production):
            raise UserError(
                self.env._(
                    "%(mo)s has no operations in its bill of materials: "
                    "bundles need one coupon per operation.",
                    mo=production.name,
                )
            )
        quantities = self._mes_quantities()
        return self.env["mes.bundle"].create(
            [
                {
                    "production_id": production.id,
                    "qty": qty,
                    "shade": self.shade,
                    "line_id": self.line_id.id,
                }
                for qty in quantities
            ]
        )

    def action_generate(self):
        self._mes_generate()
        return self.production_id.action_mes_view_bundles()

    def action_generate_print(self):
        return self._mes_generate().action_print_ticket()

# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class IeProductType(models.Model):
    _name = "ie.product.type"
    _description = "Product Type"
    _order = "code"
    _rec_names_search = ["code", "name"]

    code = fields.Char(required=True, help="e.g. SHR.")
    name = fields.Char(required=True, translate=True, help="e.g. Shirt, Trousers.")
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("code_unique", "UNIQUE (code)", "This product type code already exists."),
    ]

    @api.depends("code", "name")
    def _compute_display_name(self):
        for product_type in self:
            product_type.display_name = f"[{product_type.code}] {product_type.name}"

# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    ie_ramp_class = fields.Selection(
        selection=[
            ("R1", "R1 – easy"),
            ("R2", "R2 – new construction"),
            ("R3", "R3 – hard construction or fabric"),
        ],
        string="Ramp Class",
        help="The style's difficulty. Empty: the default class. A line that made the style "
        "recently gets less ramp.",
    )
    ie_product_type_id = fields.Many2one(
        comodel_name="ie.product.type", string="Product Type", ondelete="restrict"
    )


class ProductProduct(models.Model):
    _inherit = "product.product"

    ie_garment_sam = fields.Float(
        string="Garment SAM", digits=(16, 4), compute="_compute_ie_garment_sam"
    )

    def _compute_ie_garment_sam(self):
        # BoMs are readable by MRP and Inventory users only; IE users read this too.
        boms = (
            self.env["mrp.bom"]
            .sudo()
            ._bom_find(self.sudo(), bom_type="normal", company_id=self.env.company.id)
        )
        for variant in self:
            bom = boms[variant.sudo()]
            variant.ie_garment_sam = sum(
                operation.ie_method_id.sam
                for operation in bom.operation_ids
                if operation.ie_method_id and not operation._skip_operation_line(variant.sudo())
            )

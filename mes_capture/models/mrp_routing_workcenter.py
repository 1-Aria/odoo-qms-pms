# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class MrpRoutingWorkcenter(models.Model):
    _inherit = "mrp.routing.workcenter"

    mes_section_id = fields.Many2one(
        comodel_name="mes.section",
        string="Section",
        ondelete="restrict",
        index="btree_not_null",
        help="The part of the garment this operation is sewn on, as components move on the "
        "floor. Each section prints as one ticket of a bundle; joining operations take the "
        "section that continues after the join.",
    )

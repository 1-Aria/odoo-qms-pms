# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.tools import float_compare


class MrpWorkcenter(models.Model):
    _inherit = "mrp.workcenter"

    ie_is_line = fields.Boolean(
        string="Sewing Line", help="A sewing line for IE: reports, runs and configuration checks."
    )
    ie_config_warning = fields.Char(compute="_compute_ie_config_warning")

    @api.depends("ie_is_line", "costs_hour", "default_capacity", "capacity_ids")
    def _compute_ie_config_warning(self):
        _ = self.env._
        for workcenter in self:
            messages = []
            if workcenter.ie_is_line:
                if float_compare(workcenter.costs_hour, 0.0, precision_digits=2):
                    messages.append(
                        _("Cost per hour should be 0: conversion cost values production, not work orders.")
                    )
                if float_compare(workcenter.default_capacity, 1.0, precision_digits=2):
                    messages.append(
                        _("Capacity should be 1, so expected durations equal quantity × SAM.")
                    )
                if workcenter.capacity_ids:
                    messages.append(_("Product capacities should be empty."))
            workcenter.ie_config_warning = " ".join(messages) or False

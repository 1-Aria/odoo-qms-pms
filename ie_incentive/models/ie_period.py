# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class IePeriod(models.Model):
    _inherit = "ie.period"

    ie_unpaid_count = fields.Integer(
        string="Days with Paid Time to Check",
        compute="_compute_ie_unpaid_count",
        help="Worker-days that earned more minutes than were paid, once attendance is complete.",
    )

    def _compute_ie_unpaid_count(self):
        counts = {
            period.id: count
            for period, count in self.env["ie.worker.day"]
            .sudo()
            ._read_group(
                [("period_id", "in", self.ids), ("em_unpaid", ">", 0)], ["period_id"], ["__count"]
            )
        }
        for period in self:
            period.ie_unpaid_count = counts.get(period.id, 0)

    def action_ie_unpaid(self):
        """The period's worker-days with more earned than paid minutes (D4)."""
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id("ie_incentive.action_ie_unpaid")
        action["domain"] = [("period_id", "=", self.id), ("em_unpaid", ">", 0)]
        return action

# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import pytz

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    ie_start_date = fields.Date(
        string="IE Start Date",
        readonly=True,
        copy=False,
        help="The first day of IE's first period. Set once by Start IE.",
    )

    def _ie_today(self):
        """Today's date in the time zone of the company's working calendar."""
        self.ensure_one()
        tz = pytz.timezone(self.resource_calendar_id.tz or "UTC")
        return pytz.utc.localize(fields.Datetime.now()).astimezone(tz).date()

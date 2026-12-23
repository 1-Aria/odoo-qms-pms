# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models
from odoo.exceptions import UserError


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    def ie_period_record(self, date):
        """The employee's closed monthly IE record for the month of a date, for payroll (D9).

        Empty, so that its figures read as 0, when the date is outside IE or the employee had no work
        in the month. Refused while the month is not closed. Read with the caller's own rights."""
        self.ensure_one()
        Record = self.env["ie.worker.period"]
        Record.check_access("read")
        date = fields.Date.to_date(date)
        company = self.sudo().company_id
        if not company.ie_start_date or date < company.ie_start_date:
            return Record
        period = self.env["ie.period"].sudo().search(
            [("company_id", "=", company.id), ("date_from", "<=", date), ("date_to", ">=", date)], limit=1
        )
        if period.state != "closed":
            raise UserError(
                self.env._("IE period %(period)s is not closed.", period=date.strftime("%Y-%m"))
            )
        return Record.search([("employee_id", "=", self.id), ("period_id", "=", period.id)], limit=1)

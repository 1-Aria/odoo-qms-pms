# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from collections import defaultdict

from odoo import api, fields, models

# The figures this module adds to days and family lines.
QUALITY_FLOATS = ("dd", "defective_qty")


class IeWorkerDay(models.Model):
    _inherit = "ie.worker.day"

    dd = fields.Float(
        string="Deductions",
        digits=(16, 4),
        readonly=True,
        help="Minutes deducted for defects attributed to the worker, on the day the inspection's "
        "result became final.",
    )
    defective_qty = fields.Float(string="Defective Pieces", digits=(16, 4), readonly=True)
    @api.model
    def _ie_attributions(self, periods, employee=None):
        """The attributions with a worker booked in the periods; of one worker when given."""
        worker = ("employee_id", "=", employee.id) if employee else ("employee_id", "!=", False)
        return (
            self.env["ie.defect.attribution"].sudo().search([("ie_period_id", "in", periods.ids), worker])
        )

    @api.model
    def _ie_prepare(self, periods):
        res = super()._ie_prepare(periods)
        self.env["ie.defect.attribution"]._ie_refresh(periods)
        # A passed repair's earned minutes follow its defect's SAM (D18): the repair credits booked in
        # the periods, and those whose defects are, wherever the repair itself is booked.
        Credit = self.env["mes.credit"].sudo()
        credits = Credit.search([("kind", "=", "repair"), ("ie_period_id", "in", periods.ids)])
        credits |= (
            self.env["ie.defect.attribution"]
            .sudo()
            .search([("ie_period_id", "in", periods.ids)])
            .repair_ids.credit_id
        )
        credits._ie_repair_refresh()
        return res

    @api.model
    def _ie_workers(self, periods):
        workers = super()._ie_workers(periods)
        return (workers | self._ie_attributions(periods).employee_id).sorted("id")

    @api.model
    def _ie_in_scope(self, employee, period):
        return super()._ie_in_scope(employee, period) or bool(
            self._ie_attributions(period, employee)
        )

    @api.model
    def _ie_day_extras(self, employee, period, first, last):
        extras = super()._ie_day_extras(employee, period, first, last)
        days = defaultdict(lambda: defaultdict(float))
        families = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
        for attribution in self._ie_attributions(period, employee):
            date = attribution.ie_date
            if not first <= date <= last:
                continue
            targets = [days[date]]
            if attribution.family_id:
                targets.append(families[date][attribution.family_id.id])
            for target in targets:
                target["dd"] += attribution.dd
                target["defective_qty"] += attribution.qty
        for date, vals in days.items():
            extra = extras.setdefault(date, {})
            extra.setdefault("vals", {}).update(vals)
            for family_id, values in families[date].items():
                extra.setdefault("families", {}).setdefault(family_id, {}).update(values)
        return extras

    @api.model
    def _ie_finish_day(self, vals):
        res = super()._ie_finish_day(vals)
        vals["em_net"] = vals["em_gross"] - vals["dd"]
        return res

    @api.model
    def _ie_day_float_fields(self):
        return (*super()._ie_day_float_fields(), *QUALITY_FLOATS)

    @api.model
    def _ie_family_float_fields(self):
        return (*super()._ie_family_float_fields(), *QUALITY_FLOATS)


class IeWorkerDayFamily(models.Model):
    _inherit = "ie.worker.day.family"

    dd = fields.Float(string="Deductions", digits=(16, 4), readonly=True)
    defective_qty = fields.Float(string="Defective Pieces", digits=(16, 4), readonly=True)

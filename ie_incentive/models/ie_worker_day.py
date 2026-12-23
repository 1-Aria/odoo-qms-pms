# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from collections import defaultdict

from odoo import api, fields, models
from odoo.tools import SQL, float_compare

# The figures this module adds to days.
INCENTIVE_FLOATS = ("theta_day", "tm", "em_unpaid")
RAMP_FLOATS = ("r", "share", "allowance")


class IeWorkerDay(models.Model):
    _inherit = "ie.worker.day"

    theta_day = fields.Float(
        string="Threshold %",
        digits=(16, 4),
        readonly=True,
        aggregator="avg",
        help="The day's bar on net available minutes, lower on ramp days. Grouped: threshold minutes ÷ NAM.",
    )
    tm = fields.Float(
        string="Threshold Minutes", digits=(16, 4), readonly=True, help="The day's threshold × NAM."
    )
    em_unpaid = fields.Float(
        string="Earned above Paid Time",
        digits=(16, 4),
        readonly=True,
        help="Minutes earned by the day's own production beyond its paid minutes, once attendance is "
        "complete: a missing or short attendance record, or overtime not approved. It raises the excess "
        "until it is corrected.",
    )
    ramp_line_ids = fields.One2many(
        comodel_name="ie.worker.day.ramp", inverse_name="day_id", string="Ramp", readonly=True
    )

    ramp_day = fields.Boolean(readonly=True, help="A run in its ramp lowered the day's threshold.")
    on_threshold = fields.Float(
        string="Net against Threshold %",
        digits=(16, 4),
        compute="_compute_on_threshold",
        store=True,
        aggregator="avg",
        help="Net earned minutes ÷ threshold minutes, without the leeway, which is monthly. It compares "
        "ramp days with normal days: over 100% is above the bar on both. Grouped: a ratio of sums.",
    )

    @api.depends("em_net", "tm")
    def _compute_on_threshold(self):
        for day in self:
            day.on_threshold = day.em_net / day.tm * 100 if day.tm else 0.0

    def _read_group_select(self, aggregate_spec, query):
        """Grouped, the threshold and the net against it are ratios of sums, never averages (D8, D11)."""
        if aggregate_spec == "on_threshold:avg":
            return SQL(
                "SUM(%s) / NULLIF(SUM(%s), 0) * 100",
                self._field_to_sql(self._table, "em_net", query),
                self._field_to_sql(self._table, "tm", query),
            )
        if aggregate_spec == "theta_day:avg":
            return SQL(
                "SUM(%s) / NULLIF(SUM(%s), 0) * 100",
                self._field_to_sql(self._table, "tm", query),
                self._field_to_sql(self._table, "nam", query),
            )
        return super()._read_group_select(aggregate_spec, query)

    # ------------------------------------------------------------------
    # The threshold (D1, D2)
    # ------------------------------------------------------------------

    @api.model
    def _ie_theta(self, theta, floor, shares):
        """The day's threshold factor (spec §8.4). shares: [(share of the day's earned minutes, r)]."""
        return max(floor, theta * (1 - sum(share * (1 - r) for share, r in shares)))

    @api.model
    def _ie_rebuild_period(self, employee, period, attendance, yesterday):
        """The period's two parameters, read once, travel to the days in the context."""
        Parameter = self.env["base.time.parameter"]
        theta, floor = (
            Parameter._strict_get(code, period.date_from, period.company_id)
            for code in ("ie.theta", "ie.theta_floor")
        )
        days = self.with_context(ie_theta=(theta, floor))
        return super(IeWorkerDay, days)._ie_rebuild_period(employee, period, attendance, yesterday)

    @api.model
    def _ie_day_extras(self, employee, period, first, last):
        """The minutes earned on ramp days of runs, and those of production booked on its own date.

        They travel in the day's values as ie_ramp and ie_em_own, which are no fields: _ie_finish_day
        and _ie_write_day take them out."""
        extras = super()._ie_day_extras(employee, period, first, last)
        credits = (
            self.env["mes.credit"]
            .sudo()
            .search(
                [
                    ("employee_id", "=", employee.id),
                    ("kind", "=", "production"),
                    ("ie_method_id", "!=", False),
                    ("ie_date", ">=", first),
                    ("ie_date", "<=", last),
                ]
            )
        )
        run_days = {
            (day.run_id.id, day.date): day
            for day in self.env["ie.production.run.day"]
            .sudo()
            .search(
                [
                    ("run_id", "in", credits.ie_run_id.ids),
                    ("date", "in", list(set(credits.mapped("credit_date")))),
                ]
            )
        }
        ramp = defaultdict(lambda: defaultdict(float))
        own = defaultdict(float)
        for credit in credits:
            if credit.ie_date == credit.credit_date:
                own[credit.ie_date] += credit.ie_em_gross
            run_day = run_days.get((credit.ie_run_id.id, credit.credit_date))
            if run_day and float_compare(run_day.r, 1.0, precision_digits=4) < 0:
                ramp[credit.ie_date][run_day] += credit.ie_em_gross
        for date in set(ramp) | set(own):
            vals = extras.setdefault(date, {}).setdefault("vals", {})
            vals["ie_ramp"] = dict(ramp[date])
            vals["ie_em_own"] = own[date]
        return extras

    @api.model
    def _ie_finish_day(self, vals):
        res = super()._ie_finish_day(vals)
        theta, floor = self.env.context["ie_theta"]
        ramp = vals.pop("ie_ramp", {})
        own = vals.pop("ie_em_own", 0.0)
        em_gross, nam = vals["em_gross"], vals["nam"]
        shares = {day: minutes / em_gross for day, minutes in ramp.items() if em_gross and minutes}
        factor = self._ie_theta(theta, floor, [(share, day.r) for day, share in shares.items()])
        vals["theta_day"] = factor * 100
        vals["tm"] = factor * nam
        vals["em_unpaid"] = 0.0 if vals["provisional"] else max(0.0, own - vals["paid_minutes"])
        # What the ramp gave away, split over its run days (D3)
        given = (theta - factor) * nam
        weight = sum(share * (1 - day.r) for day, share in shares.items())
        vals["ie_ramp"] = [
            {
                "run_id": day.run_id.id,
                "day_number": day.day_number,
                "r": day.r,
                "share": share * 100,
                "allowance": given * share * (1 - day.r) / weight,
            }
            for day, share in shares.items()
        ]
        vals["ramp_day"] = bool(shares)
        return res

    @api.model
    def _ie_day_float_fields(self):
        return (*super()._ie_day_float_fields(), *INCENTIVE_FLOATS)

    @api.model
    def _ie_write_day(self, day, vals, os_values, family_values):
        """The day's ramp lines, written when they differ."""
        lines = vals.pop("ie_ramp", [])
        day = super()._ie_write_day(day, vals, os_values, family_values)
        current = {(line.run_id.id, line.day_number): line for line in day.ramp_line_ids}
        if current.keys() != {(line["run_id"], line["day_number"]) for line in lines} or any(
            float_compare(
                current[(line["run_id"], line["day_number"])][field], line[field], precision_digits=4
            )
            for line in lines
            for field in RAMP_FLOATS
        ):
            day.ramp_line_ids.unlink()
            self.env["ie.worker.day.ramp"].sudo().create([dict(line, day_id=day.id) for line in lines])
        return day

    # ------------------------------------------------------------------
    # The monthly record (D6)
    # ------------------------------------------------------------------

    @api.model
    def _ie_rebuild_worker(self, employee, periods):
        """After the worker's days, and the records ie_skill makes: the months' figures, earlier first."""
        res = super()._ie_rebuild_worker(employee, periods)
        self.env["ie.worker.period"].sudo().search(
            [("employee_id", "=", employee.id), ("period_id", "in", periods.ids)], order="date_from"
        )._ie_refresh_figures()
        return res

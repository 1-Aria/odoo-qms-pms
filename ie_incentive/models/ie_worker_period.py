# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.models import parse_read_group_spec
from odoo.tools import SQL, float_compare

# Monthly figure -> the worker-day figure it adds up.
IE_DAY_SUMS = {
    "paid_minutes": "paid_minutes",
    "os_minutes": "os_minutes",
    "nam": "nam",
    "em_gross": "em_gross",
    "dd": "dd",
    "em_net": "em_net",
    "tm": "tm",
    "em_unpaid": "em_unpaid",
}

# The ratios (D8): field -> (numerator, denominator), as a percentage. Grouped, each is a ratio of sums.
IE_MONTH_RATIOS = {
    "m1": ("em_net", "nam"),
    "m2": ("im", "nam"),
    "m3": ("em_gross", "paid_minutes"),
}


class IeWorkerPeriod(models.Model):
    """The pay part of the monthly record. Written by the worker-day rebuild while the period is open."""

    _inherit = "ie.worker.period"

    paid_minutes = fields.Float(string="Paid", digits=(16, 2), readonly=True)
    os_minutes = fields.Float(string="Off-Standard", digits=(16, 2), readonly=True)
    os_by_code = fields.Json(readonly=True)
    os_summary = fields.Char(string="Off-Standard by Code", compute="_compute_os_summary")
    nam = fields.Float(string="NAM", digits=(16, 2), readonly=True, help="Net available minutes.")
    em_gross = fields.Float(string="Earned (Gross)", digits=(16, 2), readonly=True)
    dd = fields.Float(string="Deductions", digits=(16, 2), readonly=True)
    em_net = fields.Float(string="Earned (Net)", digits=(16, 2), readonly=True)
    leeway = fields.Float(
        digits=(16, 2),
        readonly=True,
        help="Extra minutes in families the worker has not proven, up to a limit per family.",
    )
    im = fields.Float(
        string="Incentive Minutes", digits=(16, 2), readonly=True, help="Net earned minutes plus the leeway."
    )
    tm = fields.Float(
        string="Threshold Minutes", digits=(16, 2), readonly=True, help="The sum of the days' thresholds."
    )
    excess = fields.Float(
        string="Excess Minutes",
        digits=(16, 2),
        readonly=True,
        help="Incentive minutes above the threshold over the month: the suggested bonus.",
    )
    em_unpaid = fields.Float(
        string="Earned above Paid Time",
        digits=(16, 2),
        readonly=True,
        help="Minutes earned beyond the paid minutes of their day. They raise the excess: check the "
        "attendance before closing.",
    )
    m1 = fields.Float(
        string="M1 Efficiency %", digits=(16, 4), compute="_compute_month_ratios", store=True,
        aggregator="avg", help="Net earned minutes ÷ NAM. Grouped: a ratio of sums.",
    )
    m2 = fields.Float(
        string="M2 Incentive %", digits=(16, 4), compute="_compute_month_ratios", store=True,
        aggregator="avg", help="Incentive minutes ÷ NAM. Grouped: a ratio of sums.",
    )
    m3 = fields.Float(
        string="M3 Overall %", digits=(16, 4), compute="_compute_month_ratios", store=True,
        aggregator="avg", help="Gross earned minutes ÷ paid minutes. Grouped: a ratio of sums.",
    )
    above_threshold = fields.Float(
        string="Above Threshold %",
        digits=(16, 2),
        compute="_compute_above_threshold",
        store=True,
        aggregator="avg",
        help="100 for a worker with excess minutes, else 0. Grouped: the share of workers above the threshold.",
    )
    mode = fields.Selection(related="period_id.mode", store=True)
    payable = fields.Boolean(
        compute="_compute_payable", store=True, help="In live mode only. Shadow figures are complete too."
    )
    family_figure_ids = fields.One2many(
        comodel_name="ie.worker.period.family",
        inverse_name="worker_period_id",
        string="Families",
        readonly=True,
    )

    @api.depends("os_by_code")
    def _compute_os_summary(self):
        for record in self:
            record.os_summary = " · ".join(
                f"{code} {minutes:g}" for code, minutes in sorted((record.os_by_code or {}).items())
            )

    @api.depends(*{name for pair in IE_MONTH_RATIOS.values() for name in pair})
    def _compute_month_ratios(self):
        for record in self:
            for field, (numerator, denominator) in IE_MONTH_RATIOS.items():
                total = record[denominator]
                record[field] = record[numerator] / total * 100 if total else 0.0

    @api.depends("excess")
    def _compute_above_threshold(self):
        for record in self:
            record.above_threshold = 100.0 if record.excess > 0 else 0.0

    @api.depends("mode")
    def _compute_payable(self):
        for record in self:
            record.payable = record.mode == "live"

    def _read_group_select(self, aggregate_spec, query):
        fname, __, func = parse_read_group_spec(aggregate_spec)
        if func == "avg" and fname in IE_MONTH_RATIOS:
            numerator, denominator = IE_MONTH_RATIOS[fname]
            return SQL(
                "SUM(%s) / NULLIF(SUM(%s), 0) * 100",
                self._field_to_sql(self._table, numerator, query),
                self._field_to_sql(self._table, denominator, query),
            )
        return super()._read_group_select(aggregate_spec, query)

    # ------------------------------------------------------------------
    # The figures (D5 to D7)
    # ------------------------------------------------------------------

    def _ie_refresh_figures(self):
        """Write each record's figures from its stored worker-days, only what differs. Closed periods
        are never touched; a record without worker-days gets zeros."""
        Day = self.env["ie.worker.day"].sudo()
        DayOs = self.env["ie.worker.day.os"].sudo()
        for record in self.sudo():
            if record.period_id.state == "closed":
                continue
            domain = [("employee_id", "=", record.employee_id.id), ("period_id", "=", record.period_id.id)]
            [sums] = Day._read_group(domain, [], [f"{source}:sum" for source in IE_DAY_SUMS.values()])
            vals = {field: total or 0.0 for field, total in zip(IE_DAY_SUMS, sums)}
            families = record._ie_family_figures()
            vals["leeway"] = sum(line["leeway"] for line in families.values())
            vals["im"] = vals["em_net"] + vals["leeway"]
            vals["excess"] = max(0.0, vals["im"] - vals["tm"])
            changed = {
                field: value
                for field, value in vals.items()
                if float_compare(record[field], value, precision_digits=2)
            }
            os_by_code = {
                code.code: round(minutes, 2)
                for code, minutes in DayOs._read_group(domain, ["code_id"], ["minutes:sum"])
            }
            if (record.os_by_code or {}) != os_by_code:
                changed["os_by_code"] = os_by_code
            if changed:
                record.write(changed)
            record._ie_write_families(families)

    def _ie_family_figures(self):
        """The month's families: {family id: values}, with the learner leeway of each (spec §10.1)."""
        self.ensure_one()
        Line = self.env["ie.worker.day.family"].sudo()
        Parameter = self.env["base.time.parameter"]
        date_from, company = self.period_id.date_from, self.company_id
        worker = [("day_id.employee_id", "=", self.employee_id.id), ("day_id.company_id", "=", company.id)]
        month = Line._read_group(
            [*worker, ("day_id.period_id", "=", self.period_id.id)], ["family_id"], ["em_gross:sum"]
        )
        month = {family: minutes for family, minutes in month if family and minutes}
        if not month:
            return {}
        before = dict(
            Line._read_group(
                [
                    *worker,
                    ("day_id.date", "<", date_from),
                    ("family_id", "in", [family.id for family in month]),
                ],
                ["family_id"],
                ["em_gross:sum"],
            )
        )
        factor = Parameter._strict_get("ie.k_learn", date_from, company) - 1
        cap = Parameter._strict_get("ie.leeway_cap", date_from, company)
        figures = {}
        for family, em_period in month.items():
            em_before = before.get(family) or 0.0
            proven = family in self.proven_family_ids
            leeway = 0.0
            if family.skill_evaluated and not proven:
                leeway = factor * min(em_period, max(0.0, cap - em_before))
            figures[family.id] = {
                "skill_evaluated": family.skill_evaluated,
                "proven": proven,
                "em_period": em_period,
                "em_before": em_before,
                "leeway": leeway,
            }
        return figures

    def _ie_write_families(self, families):
        """The record's family lines, written when they differ."""
        self.ensure_one()
        current = {line.family_id.id: line for line in self.family_figure_ids}
        if current.keys() == families.keys() and not any(
            float_compare(current[family_id][field], value, precision_digits=4)
            if isinstance(value, float)
            else current[family_id][field] != value
            for family_id, values in families.items()
            for field, value in values.items()
        ):
            return
        self.family_figure_ids.unlink()
        self.env["ie.worker.period.family"].sudo().create(
            [
                dict(values, worker_period_id=self.id, family_id=family_id)
                for family_id, values in families.items()
            ]
        )

    # ------------------------------------------------------------------
    # The worker's monthly sheet (D13)
    # ------------------------------------------------------------------

    def _ie_sheet_values(self):
        """What the printed sheet shows beside the record's own figures, in Vietnamese where names have
        a translation. The worker's badge is left out: it signs scans."""
        self.ensure_one()
        record = self.sudo().with_context(lang="vi_VN")
        days = record.env["ie.worker.day"].search(
            [("employee_id", "=", record.employee_id.id), ("period_id", "=", record.period_id.id)]
        )
        time_by_line = {}
        for day in days.filtered("line_id"):
            time_by_line[day.line_id] = time_by_line.get(day.line_id, 0.0) + day.nam
        line = max(time_by_line, key=lambda line: (time_by_line[line], -line.id), default=None)
        os_by_code = record.os_by_code or {}
        codes = record.env["ie.offstandard.code"].with_context(active_test=False).search(
            [("code", "in", list(os_by_code))]
        )
        names = {code.code: code.name for code in codes}
        closed = record.period_id.state == "closed"
        last = max(days.mapped("date"), default=None)
        return {
            "company": record.company_id.name,
            "month": record.date_from.strftime("%m/%Y"),
            "worker": record.employee_id.name,
            "department": record.employee_id.department_id.name or "",
            "line": line.name if line else "",
            "grade": record.grade,
            "closed": closed,
            "through": last.strftime("%d/%m/%Y") if last else "",
            "payable": record.payable,
            "check_attendance": record.em_unpaid > 0 and not closed,
            "grants": [(names.get(code, code), os_by_code[code]) for code in sorted(os_by_code)],
            "threshold": record.tm / record.nam * 100 if record.nam else 0.0,
            "missing": max(0.0, record.tm - record.im),
            "ramp": any(days.mapped("ramp_day")),
            "families": [
                {
                    "name": figure.family_id.name,
                    "minutes": figure.em_period,
                    "state": "proven"
                    if figure.proven
                    else "not_yet"
                    if figure.skill_evaluated
                    else "not_evaluated",
                    "leeway": figure.leeway,
                }
                for figure in record.family_figure_ids.sorted(lambda figure: (-figure.em_period, figure.id))
            ],
        }

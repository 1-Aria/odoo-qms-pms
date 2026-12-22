# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime

import pytz

from odoo import api, fields, models
from odoo.tools import SQL, float_compare


def _aware(value):
    """A naive UTC datetime, as stored, made aware."""
    return pytz.utc.localize(value)


class MesCredit(models.Model):
    _inherit = "mes.credit"

    ie_bundle_minutes = fields.Float(string="Bundle Minutes", digits=(16, 4), readonly=True)
    ie_group_key = fields.Char(
        string="Combined Group", readonly=True, help="The ids of the credits started together."
    )
    ie_pace = fields.Float(
        string="Pace %",
        digits=(16, 4),
        compute="_compute_ie_pace",
        store=True,
        aggregator="avg",
        help="Earned minutes ÷ bundle minutes (M6), a diagnostic. Grouped: over credits with bundle minutes.",
    )
    ie_open = fields.Boolean(
        string="No End Yet",
        readonly=True,
        help="No finish and no later start yet: its bundle minutes are 0 for now.",
    )

    @api.depends("ie_em_gross", "ie_bundle_minutes")
    def _compute_ie_pace(self):
        for credit in self:
            credit.ie_pace = (
                credit.ie_em_gross / credit.ie_bundle_minutes * 100 if credit.ie_bundle_minutes else 0.0
            )

    def _read_group_select(self, aggregate_spec, query):
        """M6 grouped: earned minutes of the credits with bundle minutes ÷ their bundle minutes (D11)."""
        if aggregate_spec == "ie_pace:avg":
            minutes = self._field_to_sql(self._table, "ie_bundle_minutes", query)
            return SQL(
                "SUM(CASE WHEN %s > 0 THEN %s END) / NULLIF(SUM(%s), 0) * 100",
                minutes,
                self._field_to_sql(self._table, "ie_em_gross", query),
                minutes,
            )
        return super()._read_group_select(aggregate_spec, query)

    @api.model
    def _ie_timeline_domain(self, employee):
        """The worker's credits that make bundle time: started by the worker's own scan."""
        return [
            ("employee_id", "=", employee.id),
            ("active", "=", True),
            ("source", "=", "scan"),
            ("start_scan_id.employee_id", "=", employee.id),
        ]

    @api.model
    def _ie_bundle_minutes(self, employee, periods):
        """Bundle minutes of the worker's credits booked in the periods being rebuilt (D6, TD-59)."""
        Credit = self.sudo()
        periods = periods.sudo()
        # Repair credits count their time on the day they were scanned, whatever their booking (D14).
        booked = Credit.search(
            [("employee_id", "=", employee.id), ("ie_period_id", "in", periods.ids)]
        )
        for period in periods:
            booked |= Credit.search(
                [
                    ("employee_id", "=", employee.id),
                    ("kind", "=", "repair"),
                    ("credit_date", ">=", period.date_from),
                    ("credit_date", "<=", period.date_to),
                ]
            )

        def period_of(credit):
            return credit.ie_period_id or periods.filtered(
                lambda period: period.date_from <= credit.credit_date <= period.date_to
            )[:1]

        timeline = booked.filtered(
            lambda credit: credit.source == "scan"
            and credit.start_scan_id.employee_id == employee
            and (credit.ie_date == credit.credit_date or credit.kind == "repair")
            and period_of(credit)
        ).sorted(lambda credit: (credit.date_start, credit.id))
        params = {}

        def param(code, period):
            key = (code, period.id)
            if key not in params:
                params[key] = self.env["base.time.parameter"]._strict_get(
                    code, period.date_from, period.company_id
                )
            return params[key]

        # Groups: a credit joins the previous one's group when it is of the same bundle and starts
        # within the combined-scan gap of the previous credit's start.
        groups = []
        for credit in timeline:
            if groups:
                group = groups[-1]
                previous = group[-1]
                gap = datetime.timedelta(minutes=param("ie.combined_gap_min", period_of(group[0])))
                if (
                    credit.bundle_id == previous.bundle_id
                    and credit.date_start - previous.date_start <= gap
                ):
                    group.append(credit)
                    continue
            groups.append([credit])

        following = timeline and Credit.search(
            self._ie_timeline_domain(employee) + [("date_start", ">", timeline[-1].date_start)],
            order="date_start, id",
            limit=1,
        )
        ends = []
        for index, group in enumerate(groups):
            finishes = [credit.date_finish for credit in group if credit.date_finish]
            if index + 1 < len(groups):
                next_start = groups[index + 1][0].date_start
            else:
                next_start = following.date_start if following else None
            candidates = [moment for moment in (min(finishes) if finishes else None, next_start) if moment]
            ends.append(min(candidates) if candidates else None)

        lunches = []
        closed = [(group[0].date_start, end) for group, end in zip(groups, ends) if end]
        if closed:
            window_start = min(start for start, _end in closed)
            window_end = max(end for _start, end in closed)
            lunches = [
                (start, stop)
                for start, stop, _records in employee.sudo()._employee_attendance_intervals(
                    _aware(window_start), _aware(window_end), lunch=True
                )
            ]

        values = {}
        for group, end in zip(groups, ends):
            key = ",".join(str(credit_id) for credit_id in sorted(credit.id for credit in group))
            if not end:
                for credit in group:
                    values[credit] = (0.0, key, True)
                continue
            start = _aware(group[0].date_start)
            stop = _aware(end)
            elapsed = (stop - start).total_seconds() / 60
            breaks = sum(
                max(0.0, (min(stop, b_stop) - max(start, b_start)).total_seconds() / 60)
                for b_start, b_stop in lunches
            )
            # Standard minutes, pieces × SAM: a repair credit has them before QC's result (D14).
            earned = sum(group_credit.qty * group_credit.ie_sam for group_credit in group)
            cap = param("ie.bundle_cap", period_of(group[0])) * earned
            minutes = max(0.0, min(elapsed - breaks, cap))
            for credit in group:
                share = minutes * credit.qty * credit.ie_sam / earned if earned else 0.0
                values[credit] = (share, key, False)

        for credit in booked:
            minutes, key, is_open = values.get(credit, (0.0, False, False))
            if (
                float_compare(credit.ie_bundle_minutes, minutes, precision_digits=4)
                or (credit.ie_group_key or False) != key
                or credit.ie_open != is_open
            ):
                credit.write({"ie_bundle_minutes": minutes, "ie_group_key": key, "ie_open": is_open})
        return booked

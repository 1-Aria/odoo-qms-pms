# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime
import logging
from collections import defaultdict

from odoo import api, fields, models
from odoo.models import parse_read_group_spec
from odoo.tools import SQL, float_compare

from .ie_offstandard import IE_GRANT_ACTION

_logger = logging.getLogger(__name__)

ONE_DAY = datetime.timedelta(days=1)
DAY_FLOATS = (
    "paid_minutes",
    "os_minutes",
    "nam",
    "em_production",
    "em_repair",
    "em_gross",
    "em_net",
    "qty",
    "bundle_minutes",
    "idle_minutes",
)
FAMILY_FLOATS = ("em_gross", "em_repair", "qty", "bundle_minutes", "nam_share")


# The ratios (D11): field -> (numerator, denominator), as a percentage. Grouped, each is a ratio of sums.
IE_RATIOS = {
    "m1": ("em_net", "nam"),
    "gross_on_nam": ("em_gross", "nam"),
    "m3": ("em_gross", "paid_minutes"),
    "m5": ("os_minutes", "paid_minutes"),
    "m7": ("bundle_minutes", "nam"),
    "m8": ("idle_minutes", "paid_minutes"),
}


def _differs(a, b):
    return float_compare(a or 0.0, b or 0.0, precision_digits=4) != 0


class IeWorkerDay(models.Model):
    _name = "ie.worker.day"
    _description = "Worker-Day"
    _order = "date desc, employee_id"
    _check_company_auto = True

    employee_id = fields.Many2one(
        comodel_name="hr.employee", string="Worker", required=True, index=True, readonly=True
    )
    date = fields.Date(required=True, index=True, readonly=True)
    period_id = fields.Many2one(
        comodel_name="ie.period", string="IE Period", required=True, index=True, readonly=True
    )
    company_id = fields.Many2one(
        comodel_name="res.company", required=True, index=True, readonly=True
    )
    line_id = fields.Many2one(comodel_name="mrp.workcenter", string="Line", readonly=True)
    provisional = fields.Boolean(
        readonly=True, help="Attendance is not complete for this date: paid minutes are the calendar's."
    )
    paid_minutes = fields.Float(string="Paid", digits=(16, 4), readonly=True)
    os_minutes = fields.Float(string="Off-Standard", digits=(16, 4), readonly=True)
    os_over_paid = fields.Boolean(
        string="Grants above Paid Minutes",
        readonly=True,
        help="The day's approved grants exceed its paid minutes: the approver should correct them.",
    )
    nam = fields.Float(string="NAM", digits=(16, 4), readonly=True, help="Net available minutes.")
    em_production = fields.Float(string="Production EM", digits=(16, 4), readonly=True)
    em_repair = fields.Float(
        string="Repair EM",
        digits=(16, 4),
        readonly=True,
        help="Minutes earned by repair credits, on the day quality control passed them. Included in the gross.",
    )
    em_gross = fields.Float(string="Earned (Gross)", digits=(16, 4), readonly=True)
    em_net = fields.Float(
        string="Earned (Net)",
        digits=(16, 4),
        readonly=True,
        help="Gross earned minutes less the day's defect deductions.",
    )
    qty = fields.Float(string="Pieces", digits=(16, 4), readonly=True)
    bundle_minutes = fields.Float(string="Bundle Minutes", digits=(16, 4), readonly=True)
    idle_minutes = fields.Float(string="Idle", digits=(16, 4), readonly=True)
    m1 = fields.Float(
        string="M1 Efficiency %", digits=(16, 4), compute="_compute_ratios", store=True, aggregator="avg",
        help="Net earned minutes ÷ net available minutes. Grouped: a ratio of sums.",
    )
    gross_on_nam = fields.Float(
        string="Gross on NAM %", digits=(16, 4), compute="_compute_ratios", store=True, aggregator="avg",
        help="Gross earned minutes ÷ net available minutes; by line, the line efficiency (M4).",
    )
    m3 = fields.Float(
        string="M3 Overall %", digits=(16, 4), compute="_compute_ratios", store=True, aggregator="avg",
        help="Gross earned minutes ÷ paid minutes.",
    )
    m5 = fields.Float(
        string="M5 Off-Standard %", digits=(16, 4), compute="_compute_ratios", store=True, aggregator="avg",
        help="Approved off-standard minutes ÷ paid minutes.",
    )
    m7 = fields.Float(
        string="M7 Coverage %", digits=(16, 4), compute="_compute_ratios", store=True, aggregator="avg",
        help="Bundle minutes ÷ net available minutes. A diagnostic.",
    )
    m8 = fields.Float(
        string="M8 Idle %", digits=(16, 4), compute="_compute_ratios", store=True, aggregator="avg",
        help="Idle minutes ÷ paid minutes. A diagnostic.",
    )
    os_line_ids = fields.One2many(
        comodel_name="ie.worker.day.os", inverse_name="day_id", string="Off-Standard by Code", readonly=True
    )
    family_line_ids = fields.One2many(
        comodel_name="ie.worker.day.family", inverse_name="day_id", string="Families", readonly=True
    )

    _sql_constraints = [
        ("employee_date_unique", "UNIQUE (employee_id, date)", "A worker has one worker-day per date."),
    ]

    @api.depends(*{name for pair in IE_RATIOS.values() for name in pair})
    def _compute_ratios(self):
        """Each ratio of the row as a percentage; 0 when its denominator is 0 (a Float holds no empty value)."""
        for day in self:
            for field, (numerator, denominator) in IE_RATIOS.items():
                day[field] = day[numerator] / day[denominator] * 100 if day[denominator] else 0.0

    def _read_group_select(self, aggregate_spec, query):
        """A ratio's group aggregate is a ratio of sums, never an average of the rows' ratios (D11)."""
        fname, __, func = parse_read_group_spec(aggregate_spec)
        if func == "avg" and fname in IE_RATIOS:
            numerator, denominator = IE_RATIOS[fname]
            return SQL(
                "SUM(%s) / NULLIF(SUM(%s), 0) * 100",
                self._field_to_sql(self._table, numerator, query),
                self._field_to_sql(self._table, denominator, query),
            )
        return super()._read_group_select(aggregate_spec, query)

    @api.model
    def _ie_metrics(self, domain):
        """The ratios over the worker-days of a domain, as ratios of sums: {field: value or False}."""
        [row] = self._read_group(domain, [], [f"{field}:avg" for field in IE_RATIOS])
        return dict(zip(IE_RATIOS, row))

    @api.depends("employee_id", "date")
    def _compute_display_name(self):
        for day in self:
            day.display_name = f"{day.employee_id.name} · {day.date}" if day.date else day.employee_id.name

    # ------------------------------------------------------------------
    # The rebuild (D8, TD-76)
    # ------------------------------------------------------------------

    @api.model
    def _ie_rebuild(self, periods=None, isolate=False, commit=False):
        """Rebuild bundle minutes and worker-days of the given periods, else of every open period.

        isolate: each worker in its own savepoint; a failure is logged and the next run redoes it.
        Without it (the close, tests), a failure raises. commit: commit and report progress after
        each worker; only the scheduled job passes it.
        """
        Period = self.env["ie.period"].sudo()
        if periods is None:
            companies = self.env["res.company"].sudo().search([("ie_start_date", "!=", False)])
            periods = Period.search([("company_id", "in", companies.ids), ("state", "=", "open")])
        periods = periods.sudo()
        jobs = []
        for company in periods.company_id:
            company_periods = periods.filtered(lambda period: period.company_id == company)
            self._ie_run(isolate, company.name, self._ie_prepare, company_periods)
            if commit:
                self.env.cr.commit()
            for employee in self._ie_workers(company_periods):
                jobs.append((employee, company_periods))
        Cron = self.env["ir.cron"]
        done = 0
        for employee, company_periods in jobs:
            self._ie_run(isolate, employee.name, self._ie_rebuild_worker, employee, company_periods)
            done += 1
            if commit:
                Cron._notify_progress(done=done, remaining=len(jobs) - done)
                self.env.cr.commit()
        return done

    def _ie_run(self, isolate, name, method, *args):
        """Run one part of the rebuild. Isolated, in its own savepoint: a failure is logged."""
        if not isolate:
            method(*args)
            return
        try:
            with self.env.cr.savepoint():
                method(*args)
        except Exception:
            _logger.warning(
                "IE: rebuilding worker-days of %s failed; the next run redoes it", name, exc_info=True
            )

    # ------------------------------------------------------------------
    # Extension points (step 4): later modules add their figures here
    # ------------------------------------------------------------------

    @api.model
    def _ie_prepare(self, periods):
        """What must be up to date before a company's workers are listed and rebuilt."""

    @api.model
    def _ie_in_scope(self, employee, period):
        """Whether the worker has worker-days in the period: a credit with a method booked in it."""
        return bool(
            self.env["mes.credit"]
            .sudo()
            .search_count(
                [
                    ("employee_id", "=", employee.id),
                    ("ie_period_id", "=", period.id),
                    ("ie_method_id", "!=", False),
                ],
                limit=1,
            )
        )

    @api.model
    def _ie_day_extras(self, employee, period, first, last):
        """Further figures of the worker's days from ``first`` to ``last``: {date: {key: …}}, with the keys:

        - "vals": {field: value}, further fields of the day;
        - "families": {family id: {field: value}}, further fields of its family lines, never em_gross;
        - "earned": {(family id, line id): minutes}, earned minutes besides the credits' (D13). They enter
          the day's and the family's em_gross, the shares of a day without bundle minutes and the choice
          of the day's line.

        A date or a family named here gets a day or a family line."""
        return {}

    @api.model
    def _ie_finish_day(self, vals):
        """Adjust a day's complete values before they are written, in place."""

    @api.model
    def _ie_day_float_fields(self):
        """The day's figures: 0 when a rebuild gives none, compared to 4 decimals."""
        return DAY_FLOATS

    @api.model
    def _ie_family_float_fields(self):
        """The same for the family lines."""
        return FAMILY_FLOATS

    @api.model
    def _ie_workers(self, periods):
        """Workers with credits booked in the periods, or with worker-days in them."""
        credits = self.env["mes.credit"].sudo().search([("ie_period_id", "in", periods.ids)])
        days = self.sudo().search([("period_id", "in", periods.ids)])
        return (credits.employee_id | days.employee_id).sorted("id")

    @api.model
    def _ie_rebuild_worker(self, employee, periods):
        """One worker's bundle minutes, then their days in each period, writing only differences."""
        employee = employee.sudo()
        periods = periods.sudo().sorted("date_from")
        self.env["mes.credit"]._ie_bundle_minutes(employee, periods)
        company = periods[:1].company_id
        yesterday = company._ie_today() - ONE_DAY
        first = periods[0].date_from
        last = min(periods[-1].date_to, yesterday)
        attendance = (
            employee._attendance_days(first, last)[employee.id] if first <= last else {}
        )
        for period in periods:
            self._ie_rebuild_period(employee, period, attendance, yesterday)

    @api.model
    def _ie_rebuild_period(self, employee, period, attendance, yesterday):
        Day = self.sudo()
        Credit = self.env["mes.credit"].sudo()
        existing = {day.date: day for day in Day.search([("employee_id", "=", employee.id), ("period_id", "=", period.id)])}
        last = min(period.date_to, yesterday)
        day_ids = {}
        if last < period.date_from or not self._ie_in_scope(employee, period):
            Day.browse([day.id for day in existing.values()]).unlink()
            self._ie_link_grants(employee, period, day_ids)
            return
        first = period.date_from

        # Approved grants (only approved grants count, D3)
        os_by_day = defaultdict(lambda: defaultdict(float))
        for grant in self.env["ie.offstandard"].sudo().search(
            [
                ("employee_id", "=", employee.id),
                ("state", "=", "approved"),
                ("date", ">=", first),
                ("date", "<=", last),
            ]
        ):
            os_by_day[grant.date][grant.code_id] += grant.minutes

        # Earned minutes on the booking date; bundle minutes on the credit date (D5)
        earned = Credit.search(
            [
                ("employee_id", "=", employee.id),
                ("ie_method_id", "!=", False),
                ("ie_date", ">=", first),
                ("ie_date", "<=", last),
            ]
        )
        timed = Credit.search(
            [
                ("employee_id", "=", employee.id),
                ("credit_date", ">=", first),
                ("credit_date", "<=", last),
                ("ie_bundle_minutes", "!=", 0),
            ]
        )
        em_by_day = defaultdict(float)
        repair_by_day = defaultdict(float)
        qty_by_day = defaultdict(float)
        line_em = defaultdict(lambda: defaultdict(float))
        fam = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0.0]))  # date -> family -> em, qty, bm
        fam_repair = defaultdict(lambda: defaultdict(float))
        for credit in earned:
            # D14: production and repair credits both earn; only production pieces are credited pieces.
            if credit.kind == "repair":
                repair_by_day[credit.ie_date] += credit.ie_em_gross
                fam_repair[credit.ie_date][credit.ie_family_id] += credit.ie_em_gross
            else:
                em_by_day[credit.ie_date] += credit.ie_em_gross
                qty_by_day[credit.ie_date] += credit.qty
                fam[credit.ie_date][credit.ie_family_id][1] += credit.qty
            if credit.line_id:
                line_em[credit.ie_date][credit.line_id] += credit.ie_em_gross
            fam[credit.ie_date][credit.ie_family_id][0] += credit.ie_em_gross
        bm_by_day = defaultdict(float)
        for credit in timed:
            bm_by_day[credit.credit_date] += credit.ie_bundle_minutes
            if credit.ie_family_id:
                fam[credit.credit_date][credit.ie_family_id][2] += credit.ie_bundle_minutes

        # Earned minutes besides the credits' (D13), before the lines and the shares are worked out
        extras = self._ie_day_extras(employee, period, first, last)
        further_by_day = defaultdict(float)
        for date, extra in extras.items():
            for (family_id, line_id), minutes in extra.get("earned", {}).items():
                further_by_day[date] += minutes
                line_em[date][self.env["mrp.workcenter"].sudo().browse(line_id)] += minutes
                fam[date][self.env["ie.family"].sudo().browse(family_id)][0] += minutes

        # The line of each day with earned minutes: the most of them (D5, spec §7.2)
        day_lines = {
            date: max(lines.items(), key=lambda item: (item[1], -item[0].id))[0]
            for date, lines in line_em.items()
        }

        def line_of(date):
            if date in day_lines:
                return day_lines[date]
            if not day_lines:
                return self.env["mrp.workcenter"]
            nearest = min(day_lines, key=lambda other: (abs((other - date).days), other))
            return day_lines[nearest]

        through = period.attendance_through
        dates = set(os_by_day) | set(em_by_day) | set(repair_by_day) | set(bm_by_day) | set(extras)
        dates |= {
            date
            for date, figures in attendance.items()
            if first <= date <= last
            and (figures["normal_hours"] + figures["overtime_hours"] if through and date <= through else figures["expected_hours"])
        }
        dates = {date for date in dates if first <= date <= last}

        for date in sorted(dates):
            final = bool(through and date <= through)
            figures = attendance.get(date)
            if not figures:
                paid = 0.0
            elif final:
                paid = (figures["normal_hours"] + figures["overtime_hours"]) * 60
            else:
                paid = figures["expected_hours"] * 60
            codes = os_by_day.get(date, {})
            os_minutes = sum(codes.values())
            nam = max(0.0, paid - os_minutes)
            em_production = em_by_day.get(date, 0.0)
            em_repair = repair_by_day.get(date, 0.0)
            em_gross = em_production + em_repair + further_by_day.get(date, 0.0)
            bundle = bm_by_day.get(date, 0.0)
            families = fam.get(date, {})
            total_bm = sum(values[2] for values in families.values())
            total_em = sum(values[0] for values in families.values())
            family_values = {}
            for family, (fam_em, fam_qty, fam_bm) in families.items():
                if not family:
                    continue
                if total_bm:
                    share = nam * fam_bm / total_bm
                elif total_em:
                    share = nam * fam_em / total_em
                else:
                    share = 0.0
                family_values[family.id] = {
                    "em_gross": fam_em,
                    "em_repair": fam_repair.get(date, {}).get(family, 0.0),
                    "qty": fam_qty,
                    "bundle_minutes": fam_bm,
                    "nam_share": share,
                }
            extra = extras.get(date, {})
            for family_id, values in extra.get("families", {}).items():
                family_values.setdefault(family_id, {}).update(values)
            vals = {
                "employee_id": employee.id,
                "date": date,
                "period_id": period.id,
                "company_id": period.company_id.id,
                "line_id": line_of(date).id,
                "provisional": not final,
                "paid_minutes": paid,
                "os_minutes": os_minutes,
                "os_over_paid": float_compare(os_minutes, paid, precision_digits=4) > 0,
                "nam": nam,
                "em_production": em_production,
                "em_repair": em_repair,
                "em_gross": em_gross,
                "em_net": em_gross,
                "qty": qty_by_day.get(date, 0.0),
                "bundle_minutes": bundle,
                "idle_minutes": max(0.0, paid - os_minutes - bundle),
            }
            for field in self._ie_day_float_fields():
                vals.setdefault(field, 0.0)
            vals.update(extra.get("vals", {}))
            self._ie_finish_day(vals)
            os_values = {code.id: minutes for code, minutes in codes.items()}
            day_ids[date] = self._ie_write_day(existing.pop(date, Day), vals, os_values, family_values).id
        if existing:
            Day.browse([day.id for day in existing.values()]).unlink()
        self._ie_link_grants(employee, period, day_ids)

    @api.model
    def _ie_link_grants(self, employee, period, day_ids):
        """Each grant of the worker in the period gets its worker-day, and so its line (D12)."""
        Grant = self.env["ie.offstandard"].sudo().with_context(**{IE_GRANT_ACTION: True})
        targets = defaultdict(lambda: Grant.browse())
        for grant in Grant.search([("employee_id", "=", employee.id), ("period_id", "=", period.id)]):
            day_id = day_ids.get(grant.date, False)
            if grant.day_id.id != day_id:
                targets[day_id] |= grant
        for day_id, grants in targets.items():
            grants.write({"day_id": day_id})

    @api.model
    def _ie_write_day(self, day, vals, os_values, family_values):
        """Create the day, or write only what differs from it, its lines included."""
        Os = self.env["ie.worker.day.os"].sudo()
        Family = self.env["ie.worker.day.family"].sudo()
        os_commands = [
            {"code_id": code_id, "minutes": minutes} for code_id, minutes in sorted(os_values.items())
        ]
        family_fields = self._ie_family_float_fields()
        family_commands = [
            dict({field: values.get(field, 0.0) for field in family_fields}, family_id=family_id)
            for family_id, values in sorted(family_values.items())
        ]
        if not day:
            day = self.sudo().create(vals)
            if os_commands:
                Os.create([dict(line, day_id=day.id) for line in os_commands])
            if family_commands:
                Family.create([dict(line, day_id=day.id) for line in family_commands])
            return day
        changed = {}
        day_floats = self._ie_day_float_fields()
        for key, value in vals.items():
            current = day[key]
            if key in day_floats:
                if _differs(current, value):
                    changed[key] = value
            elif hasattr(current, "id"):
                if current.id != (value or False) and (current.id or value):
                    changed[key] = value
            elif current != value:
                changed[key] = value
        if changed:
            day.write(changed)
        current_os = {line.code_id.id: line.minutes for line in day.os_line_ids}
        if current_os.keys() != os_values.keys() or any(
            _differs(current_os[key], os_values[key]) for key in os_values
        ):
            day.os_line_ids.unlink()
            if os_commands:
                Os.create([dict(line, day_id=day.id) for line in os_commands])
        current_family = {line.family_id.id: line for line in day.family_line_ids}
        if current_family.keys() != family_values.keys() or any(
            _differs(current_family[command["family_id"]][field], command[field])
            for command in family_commands
            for field in family_fields
        ):
            day.family_line_ids.unlink()
            if family_commands:
                Family.create([dict(line, day_id=day.id) for line in family_commands])
        return day


class IeWorkerDayOs(models.Model):
    _name = "ie.worker.day.os"
    _description = "Worker-Day Off-Standard Line"
    _order = "day_id, code_id"

    day_id = fields.Many2one(
        comodel_name="ie.worker.day", required=True, index=True, ondelete="cascade", readonly=True
    )
    code_id = fields.Many2one(comodel_name="ie.offstandard.code", string="Code", readonly=True)
    minutes = fields.Float(digits=(16, 4), readonly=True)
    employee_id = fields.Many2one(related="day_id.employee_id", string="Worker", store=True, index=True)
    date = fields.Date(related="day_id.date", store=True, index=True)
    line_id = fields.Many2one(related="day_id.line_id", string="Line", store=True)
    period_id = fields.Many2one(related="day_id.period_id", string="IE Period", store=True)
    company_id = fields.Many2one(related="day_id.company_id", store=True, index=True)


class IeWorkerDayFamily(models.Model):
    _name = "ie.worker.day.family"
    _description = "Worker-Day Family Line"
    _order = "day_id, family_id"

    day_id = fields.Many2one(
        comodel_name="ie.worker.day", required=True, index=True, ondelete="cascade", readonly=True
    )
    family_id = fields.Many2one(comodel_name="ie.family", string="Family", readonly=True)
    em_gross = fields.Float(string="Earned (Gross)", digits=(16, 4), readonly=True)
    em_repair = fields.Float(string="Repair EM", digits=(16, 4), readonly=True)
    qty = fields.Float(string="Pieces", digits=(16, 4), readonly=True)
    bundle_minutes = fields.Float(digits=(16, 4), readonly=True)
    nam_share = fields.Float(
        string="NAM Share", digits=(16, 4), readonly=True, help="The day's NAM shared by bundle minutes."
    )

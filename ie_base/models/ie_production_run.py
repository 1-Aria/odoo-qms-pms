# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime

from odoo import api, fields, models

RAMP_CLASSES = [("R0", "R0 – no ramp"), ("R1", "R1"), ("R2", "R2"), ("R3", "R3")]
STYLE_CLASSES = [("R1", "R1"), ("R2", "R2"), ("R3", "R3")]
LOWER = {"R3": "R2", "R2": "R1", "R1": "R0", "R0": "R0"}
ONE_DAY = datetime.timedelta(days=1)

# A production day: an active production credit with a method, booked on its own date (late credits
# never count). Repair credits never make a day (step 3.3).
PRODUCTION_CREDIT = """
    active AND kind = 'production' AND line_id = %(line)s AND ie_method_id IS NOT NULL
    AND ie_period_id IS NOT NULL
    AND ie_date = credit_date
"""


class IeProductionRun(models.Model):
    _name = "ie.production.run"
    _description = "Production Run"
    _inherit = ["mail.thread"]
    _order = "date_start desc, line_id"
    _check_company_auto = True

    name = fields.Char(compute="_compute_name", store=True)
    line_id = fields.Many2one(
        comodel_name="mrp.workcenter", string="Line", required=True, readonly=True, index=True
    )
    product_tmpl_id = fields.Many2one(
        comodel_name="product.template", string="Style", required=True, readonly=True, index=True
    )
    date_start = fields.Date(string="First Day", required=True, readonly=True)
    date_last = fields.Date(string="Last Day", required=True, readonly=True)
    day_count = fields.Integer(string="Days", readonly=True)
    style_class = fields.Selection(selection=STYLE_CLASSES, readonly=True)
    familiarity = fields.Selection(
        selection=[("new", "New"), ("return", "Return"), ("repeat", "Repeat"), ("start", "Start")],
        readonly=True,
    )
    earlier_runs = fields.Integer(
        readonly=True, help="The line's earlier runs of the style within the return window."
    )
    ramp_class = fields.Selection(selection=RAMP_CLASSES, readonly=True, tracking=True)
    class_source = fields.Selection(
        selection=[("style", "Style"), ("default", "Default"), ("override", "Override")],
        readonly=True,
        tracking=True,
    )
    override_reason = fields.Text(readonly=True, tracking=True)
    curve = fields.Json(readonly=True)
    day_ids = fields.One2many(comodel_name="ie.production.run.day", inverse_name="run_id")
    credit_ids = fields.One2many(comodel_name="mes.credit", inverse_name="ie_run_id")
    company_id = fields.Many2one(
        comodel_name="res.company", required=True, readonly=True, index=True
    )

    _sql_constraints = [
        (
            "run_unique",
            "UNIQUE (line_id, product_tmpl_id, date_start)",
            "A line has one run of a style starting on a day.",
        ),
    ]

    @api.depends("line_id.name", "product_tmpl_id.name", "date_start")
    def _compute_name(self):
        for run in self:
            run.name = " · ".join(
                str(part)
                for part in (run.line_id.name, run.product_tmpl_id.name, run.date_start)
                if part
            )

    # ------------------------------------------------------------------
    # Production days
    # ------------------------------------------------------------------

    @api.model
    def _ie_production_days(self, line, date_from):
        """[(date, [style ids])] of the line's production days from a date, in order."""
        self.env["mes.credit"].flush_model()
        self.env.cr.execute(
            f"""
            SELECT credit_date, array_agg(DISTINCT product_tmpl_id ORDER BY product_tmpl_id)
              FROM mes_credit
             WHERE {PRODUCTION_CREDIT} AND credit_date >= %(date_from)s
             GROUP BY credit_date
             ORDER BY credit_date
            """,
            {"line": line.id, "date_from": date_from},
        )
        return self.env.cr.fetchall()

    @api.model
    def _ie_days_between(self, line, after, before):
        """The number of the line's production days strictly between two dates."""
        self.env.cr.execute(
            f"""
            SELECT count(DISTINCT credit_date)
              FROM mes_credit
             WHERE {PRODUCTION_CREDIT} AND credit_date > %(after)s AND credit_date < %(before)s
            """,
            {"line": line.id, "after": after, "before": before},
        )
        return self.env.cr.fetchone()[0]

    # ------------------------------------------------------------------
    # Building (D17 to D19)
    # ------------------------------------------------------------------

    @api.model
    def _ie_rebuild(self, line, date_from):
        """Rebuild the line's runs, for all its styles, from a date."""
        company = line.company_id
        if not company.ie_start_date:
            return
        Run = self.sudo().with_context(tracking_disable=True, mail_create_nolog=True)
        Credit = self.env["mes.credit"].sudo().with_context(active_test=False)
        closed = self.env["ie.period"]._ie_closed_through(company, closed_only=True)
        starts = [date_from, company.ie_start_date] + ([closed + ONE_DAY] if closed else [])
        date_from = max(starts)
        params = {}

        def param(code, date):
            key = (code, date)
            if key not in params:
                params[key] = self.env["base.time.parameter"]._strict_get(code, date, company)
            return params[key]

        # Runs starting from date_from are set aside, without their days, until reused.
        aside_runs = Run.search([("line_id", "=", line.id), ("date_start", ">=", date_from)])
        aside = {(run.product_tmpl_id.id, run.date_start): run for run in aside_runs}
        aside_runs.day_ids.unlink()
        spanning = Run.search(
            [
                ("line_id", "=", line.id),
                ("date_start", "<", date_from),
                ("date_last", ">=", date_from),
            ]
        )
        Day = Run.env["ie.production.run.day"]
        Day.search([("run_id", "in", spanning.ids), ("date", ">=", date_from)]).unlink()
        for run in spanning:
            kept = Day.search([("run_id", "=", run.id)])
            run.write({"date_last": max(kept.mapped("date")), "day_count": len(kept)})
        Credit.search(
            [
                ("line_id", "=", line.id),
                ("credit_date", ">=", date_from),
                ("ie_run_id", "!=", False),
            ]
        ).write({"ie_run_id": False})

        walk = Run.browse()

        def visible(style, before):
            """The line's runs of a style starting before a date, latest first, that this walk may see."""
            return Run.search(
                [
                    ("line_id", "=", line.id),
                    ("product_tmpl_id", "=", style),
                    ("date_start", "<", before),
                    "|",
                    ("date_start", "<", date_from),
                    ("id", "in", walk.ids),
                ],
                order="date_start desc",
            )

        for date, styles in self._ie_production_days(line, date_from):
            for style in styles:
                earlier = visible(style, date)
                run = earlier[:1]
                if not run or self._ie_days_between(line, run.date_last, date) > param(
                    "ie.run_break_days", run.date_start
                ):
                    run = self._ie_new_run(line, style, date, earlier, aside.pop((style, date), None), param)
                    walk |= run
                day_number = run.day_count + 1
                curve = run.curve or []
                Day.create(
                    {
                        "run_id": run.id,
                        "date": date,
                        "day_number": day_number,
                        "r": curve[day_number - 1] if day_number <= len(curve) else 1.0,
                    }
                )
                run.write({"date_last": date, "day_count": day_number})
                Credit.search(
                    [
                        ("line_id", "=", line.id),
                        ("product_tmpl_id", "=", style),
                        ("credit_date", "=", date),
                        ("active", "=", True),
                        ("kind", "=", "production"),
                        ("ie_method_id", "!=", False),
                    ]
                ).filtered(lambda credit: credit.ie_date == credit.credit_date).write(
                    {"ie_run_id": run.id}
                )
        Run.browse([run.id for run in aside.values()]).unlink()
        self._ie_link_late_credits(line)

    @api.model
    def _ie_new_run(self, line, style, date, earlier, existing, param):
        """Start a run (or reuse the record set aside for it): its class from difficulty and familiarity.

        The style class is fixed when a run is created: a reused record keeps its own, so a change to the
        style's ramp class reaches only runs that start afterwards.
        """
        company = line.company_id
        template = self.env["product.template"].browse(style)
        if existing and existing.style_class:
            style_class, source = existing.style_class, existing.class_source
        else:
            style_class = template.ie_ramp_class or param("ie.default_class", date)
            source = "style" if template.ie_ramp_class else "default"
        repeat_days = param("ie.repeat_days", date)
        return_days = param("ie.return_days", date)
        in_window = earlier.filtered(lambda run: (date - run.date_last).days <= return_days)
        latest = earlier[:1]
        ramp_class = style_class
        if (date - company.ie_start_date).days < repeat_days:
            familiarity, ramp_class = "start", "R0"
        elif latest and (date - latest.date_last).days <= repeat_days:
            familiarity, ramp_class = "repeat", "R0"
        elif in_window:
            familiarity = "return"
            for _run in in_window:
                ramp_class = LOWER[ramp_class]
        else:
            familiarity = "new"
        vals = {
            "line_id": line.id,
            "product_tmpl_id": style,
            "date_start": date,
            "date_last": date,
            "day_count": 0,
            "style_class": style_class,
            "familiarity": familiarity,
            "earlier_runs": len(in_window),
            "company_id": company.id,
        }
        if existing and existing.class_source == "override":
            ramp_class = existing.ramp_class
        else:
            vals.update(
                {
                    "ramp_class": ramp_class,
                    "class_source": source,
                    "override_reason": False,
                }
            )
        vals["curve"] = param("ie.ramp_curves", date).get(ramp_class, [])
        if existing:
            existing.write(vals)
            return existing
        return self.sudo().with_context(tracking_disable=True, mail_create_nolog=True).create(vals)

    @api.model
    def _ie_link_late_credits(self, line):
        """Late credits of the line booked in open periods take the run of their credit date, if any."""
        Credit = self.env["mes.credit"].sudo()
        Day = self.env["ie.production.run.day"].sudo()
        late = Credit.search(
            [
                ("line_id", "=", line.id),
                ("ie_late", "=", True),
                ("kind", "=", "production"),
                ("ie_period_id.state", "=", "open"),
                ("ie_method_id", "!=", False),
            ]
        )
        for credit in late:
            day = Day.search(
                [
                    ("run_id.line_id", "=", line.id),
                    ("run_id.product_tmpl_id", "=", credit.product_tmpl_id.id),
                    ("date", "=", credit.credit_date),
                ],
                limit=1,
            )
            if credit.ie_run_id != day.run_id:
                credit.write({"ie_run_id": day.run_id.id})

    def _ie_apply_curve(self):
        """Read the applied class's curve on the run's first day and recompute its days' r."""
        for run in self.sudo():
            curves = self.env["base.time.parameter"]._strict_get(
                "ie.ramp_curves", run.date_start, run.company_id
            )
            curve = curves.get(run.ramp_class, [])
            run.curve = curve
            for day in run.day_ids:
                day.r = curve[day.day_number - 1] if day.day_number <= len(curve) else 1.0

    def action_override(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Override Ramp"),
            "res_model": "ie.production.run.override",
            "view_mode": "form",
            "target": "new",
            "context": {"default_run_id": self.id},
        }


class IeProductionRunDay(models.Model):
    _name = "ie.production.run.day"
    _description = "Production Run Day"
    _order = "run_id, date"

    run_id = fields.Many2one(
        comodel_name="ie.production.run", required=True, ondelete="cascade", index=True
    )
    date = fields.Date(required=True)
    day_number = fields.Integer(string="Day")
    r = fields.Float(string="Ramp Share", digits=(16, 4))

    _sql_constraints = [
        ("run_date_unique", "UNIQUE (run_id, date)", "A run has one day per date."),
    ]

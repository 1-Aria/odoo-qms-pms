# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime

from odoo import Command, api, fields, models
from odoo.exceptions import AccessError, UserError

GRADES = [("G1", "G1"), ("G2", "G2"), ("G3", "G3"), ("G4", "G4")]


class IeWorkerPeriod(models.Model):
    """The monthly record of a worker, its skill part. Written by the close, the worker-day rebuild and
    the IE's decisions, always with elevated rights: no user writes it (D10)."""

    _name = "ie.worker.period"
    _description = "Worker Month"
    _order = "date_from desc, employee_id"

    employee_id = fields.Many2one(
        comodel_name="hr.employee", string="Worker", required=True, readonly=True, index=True
    )
    period_id = fields.Many2one(
        comodel_name="ie.period",
        string="IE Period",
        required=True,
        readonly=True,
        index=True,
        ondelete="restrict",
    )
    date_from = fields.Date(related="period_id.date_from", string="Period Start", store=True)
    period_state = fields.Selection(related="period_id.state", string="Period Status")
    grade = fields.Selection(
        selection=GRADES,
        string="Approved Grade",
        required=True,
        readonly=True,
        default="G1",
        help="The grade payroll reads. It changes by a decision of the IE, or by inactivity.",
    )
    profile_grade = fields.Selection(
        selection=GRADES,
        string="Profile's Grade",
        required=True,
        readonly=True,
        default="G1",
        help="The grade the worker's proven families give, after the previous period's close.",
    )
    proven_family_ids = fields.Many2many(
        comodel_name="ie.family",
        string="Proven Families",
        readonly=True,
        help="The skill-evaluated families proven on the period's first day.",
    )
    proposal = fields.Selection(
        selection=[("upgrade", "Upgrade"), ("downgrade", "Downgrade")], readonly=True
    )
    proposal_grade = fields.Selection(selection=GRADES, string="Proposed Grade", readonly=True)
    inactive = fields.Boolean(
        readonly=True,
        help="No work for the inactivity time before this period: the profile started again at G1.",
    )
    decision_ids = fields.One2many(
        comodel_name="ie.grade.decision",
        inverse_name="worker_period_id",
        string="Decisions of the Month",
        readonly=True,
    )
    history_ids = fields.Many2many(
        comodel_name="ie.grade.decision", string="Grade History", compute="_compute_history_ids"
    )
    evaluation_ids = fields.Many2many(
        comodel_name="ie.skill.evaluation",
        string="Evaluations at the Last Close",
        compute="_compute_evaluation_ids",
    )
    company_id = fields.Many2one(
        comodel_name="res.company", required=True, readonly=True, index=True
    )

    _sql_constraints = [
        (
            "employee_period_unique",
            "UNIQUE (employee_id, period_id)",
            "A worker has one record per IE period.",
        ),
    ]

    @api.depends("employee_id", "period_id")
    def _compute_display_name(self):
        for record in self:
            names = (record.employee_id.name, record.period_id.name)
            record.display_name = " · ".join(name for name in names if name)

    @api.depends("employee_id", "decision_ids")
    def _compute_history_ids(self):
        Decision = self.env["ie.grade.decision"]
        for record in self:
            record.history_ids = Decision.search(
                [("employee_id", "=", record.employee_id.id), ("company_id", "=", record.company_id.id)]
            )

    @api.depends("employee_id", "period_id")
    def _compute_evaluation_ids(self):
        """The evaluations of the period before: what the record's proposal comes from."""
        Evaluation = self.env["ie.skill.evaluation"]
        for record in self:
            before = record.date_from and record.date_from - datetime.timedelta(days=1)
            record.evaluation_ids = Evaluation.search(
                [
                    ("employee_id", "=", record.employee_id.id),
                    ("company_id", "=", record.company_id.id),
                    ("period_id.date_to", "=", before),
                ]
            )

    # ------------------------------------------------------------------
    # Records (D9)
    # ------------------------------------------------------------------

    @api.model
    def _ie_ensure(self, employee, period):
        """The worker's record of the period, created with the last record's grade when missing."""
        Record = self.sudo()
        period = period.sudo()
        record = Record.search(
            [("employee_id", "=", employee.id), ("period_id", "=", period.id)], limit=1
        )
        if record:
            return record
        last = Record.search(
            [
                ("employee_id", "=", employee.id),
                ("company_id", "=", period.company_id.id),
                ("date_from", "<", period.date_from),
            ],
            order="date_from desc",
            limit=1,
        )
        profile, families = self.env["ie.skill.family"]._ie_profile(
            employee, period.date_from, period.company_id
        )[employee.id]
        return Record.create(
            {
                "employee_id": employee.id,
                "period_id": period.id,
                "company_id": period.company_id.id,
                "grade": last.grade or "G1",
                "profile_grade": profile,
                "proven_family_ids": [Command.set(families.ids)],
            }
        )

    def _ie_is_decided(self):
        """Whether the month's grade was decided in the month: such a grade stands at a close."""
        self.ensure_one()
        return any(decision.kind in ("approve", "manual") for decision in self.decision_ids)

    # ------------------------------------------------------------------
    # The close (D5, D6)
    # ------------------------------------------------------------------

    @api.model
    def _ie_active_workers(self, employees, period):
        """The workers with a credit, or a grade set by hand, in the inactivity time up to the period's
        last day. A grade set by hand after that day counts too."""
        company = period.company_id
        days = self.env["base.time.parameter"]._strict_get("ie.inactive_days", period.date_from, company)
        since = period.date_to - datetime.timedelta(days=days - 1)
        Credit = self.env["mes.credit"].sudo()
        credited = Credit._read_group(
            [
                ("employee_id", "in", employees.ids),
                ("credit_date", ">=", since),
                ("credit_date", "<=", period.date_to),
            ],
            ["employee_id"],
        )
        active = self.env["hr.employee"].sudo().union(*(employee for (employee,) in credited))
        decisions = self.env["ie.grade.decision"].sudo().search(
            [
                ("employee_id", "in", employees.ids),
                ("company_id", "=", company.id),
                ("kind", "=", "manual"),
                # a day early, for the time zone; the local date decides below
                ("decided_at", ">=", since - datetime.timedelta(days=1)),
            ]
        )
        for decision in decisions:
            if Credit._mes_local_date(decision.decided_at, company) >= since:
                active |= decision.employee_id
        return active

    @api.model
    def _ie_close(self, period, evaluations):
        """After the evaluation: apply inactivity, then prepare the next period's records."""
        Record = self.sudo()
        Skill = self.env["ie.skill.family"]
        period = period.sudo()
        company = period.company_id
        following = self._ie_following_period(period)
        records = Record.search([("period_id", "=", period.id)])
        employees = records.employee_id | evaluations.sudo().employee_id
        if not employees:
            return
        idle = records.employee_id - self._ie_active_workers(records.employee_id, period)
        stopped = records.filtered("inactive").employee_id & idle
        newly_inactive = idle - stopped
        if newly_inactive:
            Skill._ie_reset(newly_inactive, period)
        employees -= stopped
        profiles = Skill._ie_profile(employees, period.date_from, company)
        by_employee = {record.employee_id: record for record in records}
        for employee in employees:
            current = by_employee.get(employee, Record)
            record = self._ie_ensure(employee, following)
            inactive = employee in newly_inactive
            decided = record._ie_is_decided()
            carried = current.grade or record.grade
            if decided:
                grade = record.grade
            else:
                grade = "G1" if inactive else carried
            profile, families = profiles[employee.id]
            proposal = profile != grade and employee.active
            vals = {
                "grade": grade,
                "profile_grade": profile,
                "proven_family_ids": [Command.set(families.ids)],
                "proposal": proposal and ("upgrade" if profile > grade else "downgrade"),
                "proposal_grade": proposal and profile,
                "inactive": inactive,
            }
            record.write(vals)
            if inactive and not decided:
                self.env["ie.grade.decision"].sudo().create(
                    {
                        "worker_period_id": record.id,
                        "kind": "inactivity",
                        "grade_from": carried,
                        "grade_to": "G1",
                        "decided_at": fields.Datetime.now(),
                    }
                )
            record._ie_carry_grade()

    @api.model
    def _ie_following_period(self, period):
        """The company's period after this one."""
        Period = self.env["ie.period"].sudo()
        domain = [("company_id", "=", period.company_id.id), ("date_from", ">", period.date_from)]
        following = Period.search(domain, order="date_from", limit=1)
        if not following:
            Period._ie_ensure_periods(period.company_id)
            following = Period.search(domain, order="date_from", limit=1)
        return following

    def _ie_carry_grade(self):
        """The grade passes to the worker's later records, up to one with a decision of its own."""
        self.ensure_one()
        later = self.sudo().search(
            [
                ("employee_id", "=", self.employee_id.id),
                ("company_id", "=", self.company_id.id),
                ("date_from", ">", self.date_from),
            ],
            order="date_from",
        )
        for record in later:
            if record._ie_is_decided():
                break
            if record.grade != self.grade:
                record.grade = self.grade

    # ------------------------------------------------------------------
    # The IE's decisions (D7, D8)
    # ------------------------------------------------------------------

    @api.model
    def _ie_check_engineer(self):
        if not self.env.su and not self.env.user.has_group("ie_base.group_ie_engineer"):
            raise AccessError(self.env._("Only IE engineers decide on grades."))

    @api.model
    def _ie_current_period(self, company):
        """The company's period holding today, locked against a close until the decision is saved."""
        periods = self.env["ie.period"].sudo().search(
            [("company_id", "=", company.id), ("state", "!=", "closed")]
        )
        periods._ie_lock("share")
        if any(period.state == "closing" for period in periods):
            raise UserError(self.env._("A period is being closed. Try again in a few minutes."))
        today = company.sudo()._ie_today()
        current = periods.filtered(lambda period: period.date_from <= today <= period.date_to)
        if not current:
            raise UserError(self.env._("The company has no open IE period for today."))
        return current

    def _ie_check_decidable(self, proposal=True):
        """The records on screen: their periods not closed and, for a proposal's decision, a proposal."""
        for record in self.sudo():
            if record.period_id.state == "closed":
                raise UserError(
                    self.env._(
                        "%(record)s: the period is closed and its grade is final.", record=record.display_name
                    )
                )
            if proposal and not record.proposal:
                raise UserError(
                    self.env._("%(record)s: there is no proposal to decide.", record=record.display_name)
                )

    def _ie_decide(self, kind, grade, reason=False):
        """Write one decision on the worker's record of the current period, and clear their proposals."""
        self.ensure_one()
        record = self.sudo()
        self.env["ie.grade.decision"].sudo().create(
            {
                "worker_period_id": record.id,
                "kind": kind,
                "grade_from": record.grade,
                "grade_to": grade,
                "reason": reason,
                "decided_by_id": self.env.uid,
                "decided_at": fields.Datetime.now(),
            }
        )
        if kind != "reject":
            record.grade = grade
            record._ie_carry_grade()
        record.search(
            [
                ("employee_id", "=", record.employee_id.id),
                ("company_id", "=", record.company_id.id),
                ("period_id.state", "!=", "closed"),
                ("proposal", "!=", False),
            ]
        ).write({"proposal": False, "proposal_grade": False})

    def _ie_decide_proposals(self, kind, reason=False):
        """Decide the records' proposals, for the current period of each company; all or none."""
        self._ie_check_engineer()
        self.check_access("read")
        for company, records in self.sudo().grouped("company_id").items():
            period = self._ie_current_period(company)
            records._ie_check_decidable()
            proposed = [(record.employee_id, record.proposal_grade) for record in records]
            for employee, grade in proposed:
                self._ie_ensure(employee, period)._ie_decide(kind, grade, reason)

    def _ie_reject(self, reason):
        self.ensure_one()
        self._ie_decide_proposals("reject", reason)

    @api.model
    def _ie_set_grade(self, employee, company, grade, reason, source=None):
        """A grade by hand; ``source`` is the record it was asked from, if any."""
        self._ie_check_engineer()
        period = self._ie_current_period(company)
        if source:
            source._ie_check_decidable(proposal=False)
        if not employee.sudo().active:
            raise UserError(self.env._("Grades are set for active workers only."))
        if not grade:
            raise UserError(self.env._("Choose the new grade."))
        record = self._ie_ensure(employee, period)
        if record.grade == grade:
            raise UserError(self.env._("The worker already has grade %(grade)s.", grade=grade))
        record._ie_decide("manual", grade, reason)

    def action_ie_approve(self):
        self._ie_decide_proposals("approve")
        return True

    def _ie_open_decide(self, kind, name):
        self.ensure_one()
        self._ie_check_engineer()
        self._ie_check_decidable(proposal=kind == "reject")
        action = self.env["ir.actions.act_window"]._for_xml_id("ie_skill.action_ie_grade_decide")
        action["name"] = name
        action["context"] = {
            "default_kind": kind,
            "default_worker_period_id": self.id,
            "default_employee_id": self.employee_id.id,
            "default_company_id": self.company_id.id,
        }
        return action

    def action_ie_reject(self):
        return self._ie_open_decide("reject", self.env._("Reject Proposal"))

    def action_ie_set_grade(self):
        return self._ie_open_decide("manual", self.env._("Set Grade"))

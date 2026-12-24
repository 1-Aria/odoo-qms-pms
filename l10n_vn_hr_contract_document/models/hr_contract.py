# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime

from dateutil.relativedelta import relativedelta
from markupsafe import Markup

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import is_html_empty

from .hr_contract_type import FORM_KINDS

# set only by approval (and, from step 3, amendments): the one key that passes the lock
UNLOCK = "l10n_vn_contract_unlock"

TITLES = {
    "labour": "HỢP ĐỒNG LAO ĐỘNG",
    "probation": "HỢP ĐỒNG THỬ VIỆC",
    # tập nghề only (D72)
    "training": "HỢP ĐỒNG TẬP NGHỀ",
}
ABBREVIATIONS = {"labour": "HĐLĐ", "probation": "HĐTV", "training": "HĐTN"}
GENDERS = {"male": "Nam", "female": "Nữ", "other": "Khác"}
PROBATION_JOBS = {
    "manager": "công việc của người quản lý doanh nghiệp",
    "college": (
        "công việc có chức danh nghề nghiệp cần trình độ chuyên môn, kỹ thuật từ cao đẳng "
        "trở lên"
    ),
    "vocational": (
        "công việc có chức danh nghề nghiệp cần trình độ chuyên môn, kỹ thuật trung cấp, công "
        "nhân kỹ thuật, nhân viên nghiệp vụ"
    ),
    "other": "công việc khác",
}
TRAINING_KINDS = {"practice": "tập nghề", "apprenticeship": "học nghề"}
# the schedule sentence (D64)
WEEKDAYS = ["thứ Hai", "thứ Ba", "thứ Tư", "thứ Năm", "thứ Sáu", "thứ Bảy", "Chủ nhật"]
PERIODS = {"morning": "sáng", "afternoon": "chiều"}
# the default sentence of a variable component without its own text (D62)
VARIABLE_TEXT = "theo Quy chế trả lương của Công ty."
POINTS = "abcdefghijklmnopqrstuvwxyz"
# fixed articles of each form before the extra articles (D17, D67, D74)
FIXED_ARTICLES = {"labour": 11, "probation": 7, "training": 7}
# the terms an approved contract keeps (D28); date_end has its own rule
LOCKED_FIELDS = [
    "employee_id",
    "company_id",
    "contract_type_id",
    "date_start",
    "trial_date_end",
    "job_id",
    "l10n_vn_work_address_id",
    "l10n_vn_participant_type_id",
    "l10n_vn_probation_form",
    "l10n_vn_probation_job",
    "l10n_vn_training_kind",
    "l10n_vn_commitment_months",
    "l10n_vn_training_cost",
    "l10n_vn_training_cost_items",
    "l10n_vn_individual_terms",
    # step 4 (D65)
    "resource_calendar_id",
    "l10n_vn_piece_pay",
    "l10n_vn_previous_contract_id",
    # step 5 (D77)
    "l10n_vn_instructor_id",
]
# written only by approval and amendments
APPROVAL_FIELDS = ("l10n_vn_approved", "l10n_vn_version_id", "l10n_vn_amendment_id")
# what an amendment unlocks (D40); the pay lines follow D41
AMENDABLE_FIELDS = (
    "job_id",
    "l10n_vn_work_address_id",
    "l10n_vn_participant_type_id",
    "l10n_vn_commitment_months",
    "l10n_vn_training_cost",
    "l10n_vn_training_cost_items",
    "l10n_vn_individual_terms",
    # step 4 (D65): a change of schedule or piece pay is an annex
    "resource_calendar_id",
    "l10n_vn_piece_pay",
    "l10n_vn_instructor_id",
)
ANNEX_TITLES = {
    "labour": "PHỤ LỤC HỢP ĐỒNG LAO ĐỘNG",
    "probation": "PHỤ LỤC HỢP ĐỒNG THỬ VIỆC",
    "training": "PHỤ LỤC HỢP ĐỒNG TẬP NGHỀ",
}
FORM_NAMES = {"labour": "lao động", "probation": "thử việc", "training": "tập nghề"}
# the article each group fills on each form (D43)
GROUP_ARTICLES = {
    "labour": {"work": 2, "salary": 3, "bonus": 4, "hours": 6, "insurance": 8},
    # forms 05 and 06 (D80)
    "probation": {"work": 1, "salary": 3, "hours": 4},
    "training": {"work": 1, "training": 2, "salary": 3, "hours": 4},
}
ARTICLE_TITLES = {
    ("labour", 2): "Công việc và địa điểm làm việc",
    ("labour", 3): "Tiền lương, phụ cấp lương và các khoản bổ sung khác",
    ("labour", 4): "Tiền thưởng và phúc lợi",
    ("labour", 6): "Thời giờ làm việc, thời giờ nghỉ ngơi",
    ("labour", 8): "Bảo hiểm xã hội, bảo hiểm y tế, bảo hiểm thất nghiệp",
    ("probation", 1): "Công việc và địa điểm làm việc",
    ("probation", 3): "Tiền lương thử việc",
    ("probation", 4): "Thời giờ làm việc, thời giờ nghỉ ngơi",
    ("training", 1): "Nghề, công việc tập nghề; thời hạn và địa điểm",
    ("training", 2): "Nội dung và tổ chức tập nghề",
    ("training", 3): "Tiền lương trong thời gian tập nghề",
    ("training", 4): "Thời giờ tập nghề, thời giờ nghỉ ngơi",
}


def _rows(rows):
    return tuple((row["name"], row["amount_text"], row["unit"]) for row in rows or [])


def _clock(hour):
    """7.5 -> "07 giờ 30"; 24.0 -> "24 giờ 00" (D64)."""
    hours, minutes = divmod(round(hour * 60), 60)
    return f"{hours:02d} giờ {minutes:02d}"


def _hours(value):
    """8.0 -> "08", 11.5 -> "11,5" (D64)."""
    value = round(value, 2)
    if value == int(value):
        return f"{int(value):02d}"
    return f"{value:g}".replace(".", ",")


def _percent(rate):
    """0.175 -> "17,5"; 0.08 -> "8" (D66)."""
    value = round(rate * 100, 2)
    if value == int(value):
        return str(int(value))
    return f"{value:g}".replace(".", ",")


def _capitalize(text):
    return text[:1].upper() + text[1:]


def _variable_rows(rows):
    return tuple((row["name"], row["text"]) for row in rows or [])


def _insurance(t):
    insurance = t.get("insurance") or {}
    return (t.get("insured"),) + tuple(
        insurance.get(key) for key in ("si_base_text",) + INSURANCE_RATES
    )


# the printed rates of article 8 (D66)
INSURANCE_RATES = ("er_si", "er_hi", "er_ui", "ee_si", "ee_hi", "ee_ui")

# what each group compares (D43, D68); keys added by step 4 are read with .get (D70)
GROUP_KEYS = {
    "work": lambda t: (t.get("job"), t.get("workplace"), t.get("department")),
    "salary": lambda t: (
        _rows(t.get("salary")),
        _rows(t.get("allowances")),
        _rows(t.get("supplements")),
        tuple(t.get("variable") or ()),
        _variable_rows(t.get("variable_rows")),
        bool(t.get("piece_pay")),
        t.get("payment_text"),
    ),
    "bonus": lambda t: _rows(t.get("welfare")),
    "hours": lambda t: ((t.get("hours") or {}).get("schedule"), (t.get("hours") or {}).get("rest")),
    "insurance": _insurance,
    # the instructor (D77, D78)
    "training": lambda t: (
        (t.get("training") or {}).get("instructor"),
        (t.get("training") or {}).get("instructor_title"),
    ),
}


class HrContract(models.Model):
    _inherit = "hr.contract"

    l10n_vn_document_kind = fields.Selection(related="contract_type_id.l10n_vn_document_kind")
    l10n_vn_work_address_id = fields.Many2one(
        "res.partner",
        string="Workplace",
        compute="_compute_l10n_vn_work_address",
        store=True,
        readonly=False,
        tracking=True,
    )
    l10n_vn_sign_date = fields.Date(
        string="Signing Date",
        help="Printed at the top of the contract; left empty, it is written by hand.",
    )
    l10n_vn_training_kind = fields.Selection(
        [
            ("practice", "Practice (tập nghề)"),
            ("apprenticeship", "Apprenticeship (học nghề)"),
        ],
        string="Training",
        default="practice",
    )
    l10n_vn_commitment_months = fields.Integer(
        string="Commitment (months)",
        help="Months the trainee commits to work after the labour contract. "
        "Empty: no repayment article.",
    )
    l10n_vn_training_cost = fields.Monetary(string="Training Cost")
    l10n_vn_training_cost_items = fields.Text(string="Training Cost Items")
    # step 5 (D77); the commitment and cost fields above are no longer used (D78)
    l10n_vn_instructor_id = fields.Many2one(
        "hr.employee",
        string="Instructor",
        domain="[('company_id', '=', company_id)]",
        help="Who guides the apprentice; printed in article 2 of the apprenticeship contract.",
    )
    l10n_vn_individual_terms = fields.Html(
        string="Individual Terms",
        help="Terms agreed with this employee only, printed as their own article.",
    )
    # step 4 (D59, D62)
    l10n_vn_piece_pay = fields.Boolean(
        string="Piece Pay",
        help="The employee is also paid by pieces produced; the contract says so in article 3.",
        tracking=True,
    )
    l10n_vn_previous_contract_id = fields.Many2one(
        "hr.contract",
        string="Previous Contract",
        domain="[('employee_id', '=', employee_id), ('id', '!=', id)]",
        copy=False,
        help="The contract this one follows; an indefinite labour contract names it.",
    )
    l10n_vn_document_missing = fields.Text(
        string="Before Approval",
        compute="_compute_l10n_vn_document_missing",
        compute_sudo=True,
    )
    # step 2: approval (D20-D34)
    l10n_vn_version_ids = fields.One2many(
        "l10n_vn.contract.version",
        "contract_id",
        string="Versions",
        copy=False,
        groups="payroll.group_payroll_user",
    )
    l10n_vn_version_id = fields.Many2one(
        "l10n_vn.contract.version", string="Approved Version", copy=False, readonly=True
    )
    l10n_vn_approved = fields.Boolean(
        string="Approved", copy=False, readonly=True, tracking=True
    )
    l10n_vn_number = fields.Char(
        string="Contract Number", compute="_compute_l10n_vn_number", compute_sudo=True
    )
    # step 3: amendments (D39-D44)
    l10n_vn_amendment_id = fields.Many2one(
        "l10n_vn.contract.version", string="Amendment in Progress", copy=False, readonly=True
    )
    l10n_vn_amendment_date = fields.Date(related="l10n_vn_amendment_id.effective_date")
    l10n_vn_amendment_reason = fields.Char(related="l10n_vn_amendment_id.reason")
    l10n_vn_company_approval = fields.Boolean(
        related="company_id.l10n_vn_contract_approval"
    )

    @api.depends("l10n_vn_version_ids.number", "l10n_vn_version_ids.state")
    def _compute_l10n_vn_number(self):
        # the contract's own number: version 0's, not an annex's (D45)
        for contract in self:
            contract.l10n_vn_number = contract._l10n_vn_version_zero().number or False

    @api.depends("employee_id")
    def _compute_l10n_vn_work_address(self):
        # follows the employee like core's job and department (D13)
        for contract in self.filtered("employee_id"):
            contract.l10n_vn_work_address_id = contract.employee_id.address_id

    @api.depends(
        "contract_type_id.l10n_vn_document_kind",
        "company_id.l10n_vn_legal_rep_id",
        "company_id.l10n_vn_legal_rep_title",
        "employee_id.birthday",
        "employee_id.gender",
        "employee_id.l10n_vn_personal_id",
        "employee_id.l10n_vn_id_issue_date",
        "employee_id.l10n_vn_id_issue_place",
        "employee_id.l10n_vn_permanent_address",
        "job_id",
        "l10n_vn_work_address_id",
        "date_start",
        "date_end",
        "trial_date_end",
        "l10n_vn_probation_form",
        "l10n_vn_probation_job",
        "l10n_vn_line_ids",
        "l10n_vn_approved",
        "l10n_vn_amendment_id",
        "resource_calendar_id",
    )
    def _compute_l10n_vn_document_missing(self):
        for contract in self:
            # everything approval checks, not only the missing data (D36); during an
            # amendment, on its effective date (D51)
            if contract.l10n_vn_amendment_id:
                problems = contract._l10n_vn_approval_problems(contract.l10n_vn_amendment_date)
            elif contract.l10n_vn_approved:
                problems = []
            else:
                problems = contract._l10n_vn_approval_problems()
            contract.l10n_vn_document_missing = "\n".join(problems) if problems else False

    # ------------------------------------------------------------------ helpers
    def _l10n_vn_document_kind_value(self):
        kind = self.sudo().contract_type_id.l10n_vn_document_kind
        return kind if kind in FORM_KINDS else False

    def _l10n_vn_has_probation(self, kind):
        return kind == "probation" or (
            kind == "labour" and self.sudo().l10n_vn_probation_form == "clause"
        )

    def _l10n_vn_probation_end(self, kind):
        return self.date_end if kind == "probation" else self.trial_date_end

    def _l10n_vn_version_zero(self):
        return self.sudo().l10n_vn_version_ids.filtered(
            lambda version: version.sequence == 0 and version.state == "approved"
        )[:1]

    def _l10n_vn_document_missing(self, date=None):
        """Labels of what the contract's form still needs (D9, D10), pay read on ``date``."""
        self.ensure_one()
        contract = self.sudo()
        kind = contract._l10n_vn_document_kind_value()
        if not kind or not contract.date_start:
            return []
        date = date or contract.date_start
        fields_model = self.env["ir.model.fields"]
        missing = []

        def need(record, model, name):
            if not record[name]:
                missing.append(fields_model._get(model, name).field_description)

        company = contract.company_id
        for name in ("l10n_vn_legal_rep_id", "l10n_vn_legal_rep_title", "vat", "street"):
            need(company, "res.company", name)
        if not (company.state_id or company.city):
            missing.append(fields_model._get("res.company", "state_id").field_description)
        employee = contract.employee_id
        if not employee:
            need(contract, "hr.contract", "employee_id")
        else:
            need(employee, "hr.employee", "birthday")
            need(employee, "hr.employee", "gender")
            personal_id = (employee.l10n_vn_personal_id or "").strip()
            if not personal_id:
                need(employee, "hr.employee", "l10n_vn_personal_id")
            elif not (personal_id.isdigit() and len(personal_id) == 12):
                missing.append(self.env._("Personal ID No. (CCCD) must have 12 digits"))
            for name in (
                "l10n_vn_id_issue_date",
                "l10n_vn_id_issue_place",
                "l10n_vn_permanent_address",
            ):
                need(employee, "hr.employee", name)
        need(contract, "hr.contract", "job_id")
        need(contract, "hr.contract", "l10n_vn_work_address_id")
        if kind == "labour":
            # article 6 prints the schedule (D64)
            need(contract, "hr.contract", "resource_calendar_id")
        lines = contract.l10n_vn_line_ids._l10n_vn_in_force(date)
        if not lines.filtered(lambda line: line.component_id.l10n_vn_contract_print == "amount"):
            missing.append(
                self.env._("A pay line in force on the start date with an amount in the contract")
            )
        # amounts the form prints but cannot read on the start date (D4)
        for line in lines.filtered(
            lambda line: line.component_id.l10n_vn_contract_print in ("amount", "welfare")
            and line.component_id.legal_nature != "bonus"
        ):
            error = contract._l10n_vn_read_amount(line, date)[1]
            if error:
                missing.append(error)
        if contract._l10n_vn_has_probation(kind):
            need(contract, "hr.contract", "l10n_vn_probation_job")
            need(contract, "hr.contract", "date_end" if kind == "probation" else "trial_date_end")
            error = contract._l10n_vn_probation_rate(date)[1]
            if error:
                missing.append(error)
        if kind == "training":
            need(contract, "hr.contract", "date_end")
        return missing

    def _l10n_vn_read_amount(self, line, date):
        """(amount, None), or (None, the reason) when the amount cannot be read (D4)."""
        try:
            return self.currency_id.round(line._l10n_vn_amount_on(date)), None
        except UserError as error:
            return None, f"{line.component_id.code}: {error.args[0]}"

    def _l10n_vn_probation_rate(self, date):
        """(rate, None), or (None, the reason) when the parameter cannot be read (D4)."""
        try:
            rate = self.env["base.time.parameter"].sudo()._strict_get(
                "vn.policy.probation_rate", date, company=self.company_id
            )
            return rate, None
        except UserError as error:
            return None, error.args[0]

    def _l10n_vn_probation_days(self, start, end, working_days):
        if working_days and self.resource_calendar_id and self.employee_id:
            return self.env["l10n_vn.payroll.check"]._scheduled_dates(self, start, end)
        return (end - start).days + 1

    def _l10n_vn_length(self, start, end, working_days=False):
        """A length as printed (D11)."""
        if not end:
            return ""
        if working_days and self.resource_calendar_id and self.employee_id:
            return f"{self._l10n_vn_probation_days(start, end, True)} ngày làm việc"
        if not working_days:
            span = relativedelta(end + datetime.timedelta(days=1), start)
            months = span.years * 12 + span.months
            if months and not span.days:
                return f"{months} tháng"
        return f"{(end - start).days + 1} ngày"

    # ------------------------------------------------------------------ step 4 values
    def _l10n_vn_fixed_term_number(self):
        """1 + the employee's earlier fixed-term contracts of the labour form (D58)."""
        self.ensure_one()
        contract = self.sudo()
        if not contract.employee_id or not contract.date_start:
            return 1
        earlier = self.env["hr.contract"].sudo().search_count(
            [
                ("id", "!=", contract.id),
                ("employee_id", "=", contract.employee_id.id),
                ("company_id", "=", contract.company_id.id),
                ("state", "in", ("open", "close")),
                ("date_start", "<", contract.date_start),
                ("date_end", "!=", False),
                ("contract_type_id.l10n_vn_document_kind", "=", "labour"),
            ]
        )
        return earlier + 1

    def _l10n_vn_notice(self):
        """The notice of article 13.2 (D60, Labour Code Art. 35.1)."""
        self.ensure_one()
        if not self.date_end:
            return "45 ngày"
        span = relativedelta(self.date_end + datetime.timedelta(days=1), self.date_start)
        return "30 ngày" if span.years * 12 + span.months >= 12 else "03 ngày làm việc"

    def _l10n_vn_root_department(self):
        """The name of the top of the contract's department (D61)."""
        self.ensure_one()
        department = self.department_id or self.employee_id.department_id
        if not department:
            return ""
        root_id = int(department.parent_path.split("/")[0]) if department.parent_path else department.id
        return self.env["hr.department"].sudo().with_context(lang="vi_VN").browse(root_id).name or ""

    def _l10n_vn_schedule_text(self, date):
        """(schedule, rest): articles 6.1 and 6.2 from the contract's calendar (D64)."""
        self.ensure_one()
        calendar = self.sudo().resource_calendar_id
        if not calendar:
            return "", ""
        if calendar.flexible_hours:
            return (
                f"theo thời gian làm việc linh hoạt, {_hours(calendar.hours_per_day)} giờ/ngày",
                "",
            )
        week_type = str(self.env["resource.calendar.attendance"].get_week_type(date))
        resource = self.employee_id.resource_id
        days = []
        for weekday in range(7):
            work, breaks = [], []
            for line in calendar.attendance_ids.sorted("hour_from"):
                if (
                    line.dayofweek != str(weekday)
                    or line.display_type
                    or (calendar.two_weeks_calendar and line.week_type != week_type)
                    or (line.date_from and line.date_from > date)
                    or (line.date_to and line.date_to < date)
                    or (line.resource_id and line.resource_id != resource)
                ):
                    continue
                target = breaks if line.day_period == "lunch" else work
                target.append((line.hour_from, line.hour_to, line.day_period))
            # a weekday with lunch lines only is a rest day (D64)
            days.append((tuple(work), tuple(breaks) if work else ()))
        runs = []
        for weekday, key in enumerate(days):
            if not key[0]:
                continue
            if runs and runs[-1][1] == weekday - 1 and runs[-1][2] == key:
                runs[-1][1] = weekday
            else:
                runs.append([weekday, weekday, key])
        if not runs:
            return "", ""
        parts, week = [], 0.0
        for first, last, (work, breaks) in runs:
            if last - first >= 2:
                name = f"từ {WEEKDAYS[first]} đến {WEEKDAYS[last]}"
            elif last > first:
                name = f"{WEEKDAYS[first]} và {WEEKDAYS[last]}"
            else:
                name = WEEKDAYS[first]
            shifts = len(work) > 1 and all(
                work[index][1] == work[index + 1][0] for index in range(len(work) - 1)
            )
            if shifts:
                text = (
                    "làm việc theo ca: "
                    + ", ".join(
                        f"ca {index + 1} từ {_clock(start)} đến {_clock(end)}"
                        for index, (start, end, _period) in enumerate(work)
                    )
                    + ", theo phân ca của Công ty"
                )
                day_hours, unit = max(end - start for start, end, _period in work), "ca"
            else:
                text = ", ".join(
                    " ".join(
                        part
                        for part in (PERIODS.get(period, ""), f"từ {_clock(start)} đến {_clock(end)}")
                        if part
                    )
                    for start, end, period in work
                )
                day_hours, unit = sum(end - start for start, end, _period in work), "ngày"
            week += day_hours * (last - first + 1)
            pause = ""
            if breaks:
                pause = (
                    "; nghỉ giữa giờ "
                    + ", ".join(f"từ {_clock(start)} đến {_clock(end)}" for start, end, _p in breaks)
                    + ", không tính vào thời giờ làm việc"
                )
            parts.append((name, text, day_hours, unit, pause))
        if len(parts) == 1:
            name, text, day_hours, unit, pause = parts[0]
            schedule = (
                f"{name}; {text} ({_hours(day_hours)} giờ/{unit}, {_hours(week)} giờ/tuần){pause}"
            )
        else:
            schedule = "; ".join(
                f"{name}: {text} ({_hours(day_hours)} giờ/{unit}){pause}"
                for name, text, day_hours, unit, pause in parts
            ) + f"; tổng cộng {_hours(week)} giờ/tuần"
        rest_days = [WEEKDAYS[weekday] for weekday, key in enumerate(days) if not key[0]]
        if len(rest_days) > 1:
            rest = ", ".join(rest_days[:-1]) + " và " + rest_days[-1]
        else:
            rest = rest_days[0] if rest_days else ""
        return _capitalize(schedule), _capitalize(rest)

    def _l10n_vn_insurance_terms(self, date, lines):
        """The insurance base and the rates of article 8 (D66); "" for what cannot be read."""
        self.ensure_one()
        doc = self.env["l10n_vn.contract.document"]
        amounts = [
            self._l10n_vn_read_amount(line, date)[0]
            for line in lines.filtered(lambda line: line.component_id.in_si_base)
        ]
        base_text = (
            doc._money(sum(amounts)) if amounts and all(a is not None for a in amounts) else ""
        )
        participant = self.l10n_vn_participant_type_id
        Param = self.env["base.time.parameter"].sudo()

        def rate(codes):
            if not codes:
                return ""
            try:
                value = sum(Param._strict_get(code, date, self.company_id) for code in codes)
            except UserError:
                return ""
            return _percent(value)

        er_si = [
            code
            for code, fund in (
                ("vn.rate.er.pension", participant.fund_pension),
                ("vn.rate.er.sickness", participant.fund_sickness),
                ("vn.rate.er.accident", participant.fund_accident),
            )
            if fund
        ]
        return {
            "si_base_text": base_text,
            "er_si": rate(er_si),
            "er_hi": rate(["vn.rate.er.hi"] if participant.fund_hi else []),
            "er_ui": rate(["vn.rate.er.ui"] if participant.fund_ui else []),
            "ee_si": rate(["vn.rate.ee.si"] if participant.fund_pension else []),
            "ee_hi": rate(["vn.rate.ee.hi"] if participant.fund_hi else []),
            "ee_ui": rate(["vn.rate.ee.ui"] if participant.fund_ui else []),
        }

    # ------------------------------------------------------------------ values
    def _l10n_vn_document_terms(self, date=None):
        """The terms the form prints, read live on ``date``, default the start (D4, D24)."""
        self.ensure_one()
        contract = self.sudo().with_context(lang="vi_VN")
        kind = contract._l10n_vn_document_kind_value()
        doc = self.env["l10n_vn.contract.document"]
        date = date or contract.date_start
        currency = contract.currency_id

        salary, allowances, supplements, variable, welfare = [], [], [], [], []
        variable_rows = []
        lines = contract.l10n_vn_line_ids._l10n_vn_in_force(date).sorted(
            lambda line: (line.component_id.sequence, line.component_id.code)
        )
        for line in lines:
            component = line.component_id
            mode = component.l10n_vn_contract_print
            if mode == "reference":
                variable.append(component.name)
                # its own sentence, else the pay regulation (D62)
                variable_rows.append(
                    {
                        "name": component.name,
                        "text": (component.l10n_vn_contract_text or "").strip() or VARIABLE_TEXT,
                    }
                )
                continue
            if mode not in ("amount", "welfare"):
                continue
            amount = None
            if mode == "amount" or component.legal_nature != "bonus":
                # an amount that cannot be read prints as a blank (D4)
                amount = contract._l10n_vn_read_amount(line, date)[0]
            row = {
                "name": component.name,
                "amount": amount,
                "amount_text": doc._money(amount) if amount else "",
                "words": doc._words(amount) if amount else "",
                "unit": "ngày" if component.proration == "per_day" else "tháng",
                "probation": component.probation_applies,
                # the apprenticeship form splits its pay by the SI base (D76)
                "si": component.in_si_base,
            }
            if mode == "welfare":
                welfare.append(row)
            elif component.legal_nature == "job_salary":
                salary.append(row)
            elif component.legal_nature == "fixed_allowance":
                allowances.append(row)
            else:
                supplements.append(row)

        probation = None
        if contract._l10n_vn_has_probation(kind):
            end = contract._l10n_vn_probation_end(kind)
            rate = contract._l10n_vn_probation_rate(date)[0]
            job = contract.l10n_vn_probation_job
            rows = [row for row in salary + allowances if row["probation"]]
            probation_amount = None
            percent = None
            if rate is not None:
                percent = round(rate * 100, 2)
                percent = int(percent) if percent == int(percent) else percent
                if all(row["amount"] is not None for row in rows):
                    probation_amount = currency.round(sum(row["amount"] for row in rows) * rate)
            probation = {
                "date_end": doc._date(end),
                "length": contract._l10n_vn_length(
                    contract.date_start, end, working_days=job == "other"
                ),
                "rate": percent,
                "job": PROBATION_JOBS.get(job, ""),
                "amount": probation_amount,
                "amount_text": doc._money(probation_amount),
                "words": doc._words(probation_amount),
            }

        participant = contract.l10n_vn_participant_type_id
        party_b = {"probation": "NGƯỜI THỬ VIỆC", "training": "NGƯỜI TẬP NGHỀ"}.get(
            kind, "NGƯỜI LAO ĐỘNG"
        )  # D72
        instructor = contract.l10n_vn_instructor_id
        individual = contract.l10n_vn_individual_terms
        previous = contract.l10n_vn_previous_contract_id
        schedule, rest = contract._l10n_vn_schedule_text(date)
        return {
            "kind": kind,
            "title": TITLES[kind],
            "party_b": party_b,
            "term": {
                "fixed": bool(contract.date_end),
                "length": contract._l10n_vn_length(contract.date_start, contract.date_end),
                "date_start": doc._date(contract.date_start),
                "date_end": doc._date(contract.date_end),
                # step 4 (D58-D60)
                "fixed_term_number": contract._l10n_vn_fixed_term_number(),
                "notice": contract._l10n_vn_notice(),
                "previous": {
                    "number": previous.l10n_vn_number or "",
                    "date_end": doc._date(previous.date_end),
                }
                if previous
                else None,
            },
            "probation": probation,
            "job": contract.job_id.name or "",
            "department": contract._l10n_vn_root_department(),
            "workplace": doc._address(contract.l10n_vn_work_address_id),
            "salary": salary,
            "allowances": allowances,
            "supplements": supplements,
            "variable": variable,
            # step 4 (D62, D63): the points of clause 3.3 are the supplements, then the
            # variable rows, then piece pay
            "variable_rows": variable_rows,
            "variable_point": POINTS[len(supplements)] if variable_rows else None,
            "piece_pay": contract.l10n_vn_piece_pay,
            "piece_point": POINTS[len(supplements) + len(variable_rows)],
            "welfare": welfare,
            "paid_by_transfer": participant.paid_by_transfer,
            "payment_text": (
                "trả qua tài khoản ngân hàng mang tên Bên B do Bên B đăng ký với Công ty. "
                "Bên A chịu các khoản phí liên quan đến việc mở tài khoản và chuyển tiền lương"
                if participant.paid_by_transfer
                else "trả bằng tiền mặt"
            ),
            "hours": {"schedule": schedule, "rest": rest},
            "insurance": contract._l10n_vn_insurance_terms(date, lines),
            "insured": any(
                participant[name]
                for name in (
                    "fund_pension",
                    "fund_sickness",
                    "fund_accident",
                    "fund_hi",
                    "fund_ui",
                )
            ),
            # form 06: the instructor and the term in days (D76-D78)
            "training": {
                "instructor": instructor.name or "",
                "instructor_title": instructor.job_id.with_context(lang="vi_VN").name
                or instructor.job_title
                or "",
                "days": (contract.date_end - contract.date_start).days + 1
                if contract.date_end
                else None,
            },
            "individual_terms_body": None if is_html_empty(individual) else str(individual),
        }

    def _l10n_vn_pay_lines_changed(self, raw_before):
        """Whether the pay lines differ from those kept when the amendment opened (D84)."""
        self.ensure_one()

        def keys(lines):
            return {
                (line["id"], line["component_id"], line["date_from"], line["date_to"])
                for line in lines
            }

        before = keys(raw_before.get("pay_lines") or [])
        return before != keys(self._l10n_vn_document_raw()["pay_lines"])

    def _l10n_vn_document_raw(self):
        """The locked values and pay lines, for step 3's comparison and cancellation (D24)."""
        self.ensure_one()
        contract = self.sudo()
        raw = {}
        for name in LOCKED_FIELDS + ["date_end"]:
            field = contract._fields[name]
            value = contract[name]
            if field.type == "many2one":
                raw[name] = value.id or False
            elif field.type == "date":
                raw[name] = fields.Date.to_string(value) if value else False
            else:
                raw[name] = str(value) if field.type == "html" and value else value
        raw["pay_lines"] = [
            {
                "id": line.id,
                "component_id": line.component_id.id,
                "date_from": fields.Date.to_string(line.date_from),
                "date_to": fields.Date.to_string(line.date_to) if line.date_to else False,
            }
            for line in contract.l10n_vn_line_ids.filtered(
                lambda line: not line.date_to or line.date_to >= contract.date_start
            )
        ]
        return raw

    def _l10n_vn_article_numbers(self, terms):
        """{extra, termination, individual, closing} (D17; D67 for the labour form)."""
        kind = terms["kind"]
        wording = self.env["l10n_vn.contract.wording"]._for_company(self.sudo().company_id)
        number = FIXED_ARTICLES[kind]
        extra_articles = []
        for article in wording.article_ids.filtered(
            lambda article: article.active and article.kind == kind
        ).sorted(lambda article: (article.sequence, article.id)):
            number += 1
            extra_articles.append(
                {"number": number, "title": article.title, "body": article.body}
            )
        termination = None
        if kind == "labour":
            # termination, then Thỏa thuận khác always, then the closing article (D67)
            number += 1
            termination = number
        individual_number = None
        if kind == "labour" or terms.get("individual_terms_body"):
            number += 1
            individual_number = number
        return {
            "extra": extra_articles,
            "termination": termination,
            "individual": individual_number,
            "closing": number + 1,
        }

    @api.model
    def _l10n_vn_terms_defaults(self, terms):
        """Fill the keys step 4 added, for snapshots approved before it (D70); in place."""
        terms["term"] = dict(terms.get("term") or {})
        for key, value in (("fixed_term_number", None), ("notice", ""), ("previous", None)):
            terms["term"].setdefault(key, value)
        terms.setdefault("department", "")
        supplements = terms.get("supplements") or []
        rows = terms.setdefault(
            "variable_rows",
            [{"name": name, "text": VARIABLE_TEXT} for name in terms.get("variable") or []],
        )
        terms.setdefault("variable_point", POINTS[len(supplements)] if rows else None)
        terms.setdefault("piece_pay", False)
        terms.setdefault("piece_point", POINTS[len(supplements) + len(rows)])
        terms.setdefault("hours", {"schedule": "", "rest": ""})
        terms.setdefault("insurance", {})
        terms.setdefault("training", {})
        # form 06 article 3 splits the pay by the SI base (D76)
        salary = terms.get("salary") or []
        terms["training_base_rows"] = [row for row in salary if row.get("si")]
        terms["training_other_rows"] = (
            [row for row in salary if not row.get("si")]
            + (terms.get("allowances") or [])
            + supplements
        )
        return terms

    def _l10n_vn_document_values(self, terms=None):
        """Everything the forms print (D8, D25); ``terms`` given by an annex (D46)."""
        if not self.env.su and not self.env.user.has_group("payroll.group_payroll_user"):
            raise AccessError(
                self.env._("Only payroll users print contract documents, which show pay.")
            )
        self.ensure_one()
        contract = self.sudo().with_context(lang="vi_VN")
        if not contract._l10n_vn_document_kind_value():
            raise UserError(
                self.env._("Contract %(contract)s has no contract document.", contract=self.name)
            )
        version_zero = contract._l10n_vn_version_zero()
        if terms is not None:
            terms = dict(terms)
        elif contract.l10n_vn_approved and version_zero.terms:
            # the contract prints version 0; an annex prints itself (D45)
            terms = dict(version_zero.terms["render"])
        else:
            terms = contract._l10n_vn_document_terms()
        kind = terms["kind"]
        doc = self.env["l10n_vn.contract.document"]
        company = contract.company_id
        partner = company.partner_id
        employee = contract.employee_id

        current_address = ", ".join(
            part.strip()
            for part in (
                employee.private_street,
                employee.private_street2,
                employee.private_city,
                employee.private_state_id.name,
            )
            if part and part.strip()
        )
        permanent_address = (employee.l10n_vn_permanent_address or "").strip()
        if current_address == permanent_address:
            current_address = ""

        wording = self.env["l10n_vn.contract.wording"]._for_company(company)
        contract._l10n_vn_terms_defaults(terms)
        numbers = contract._l10n_vn_article_numbers(terms)
        individual_terms = None
        if numbers["individual"]:
            # sanitized when saved on the contract (D25); on the labour form the article
            # is always there, with "Không." when empty (D67)
            body = terms.get("individual_terms_body")
            individual_terms = {
                "number": numbers["individual"],
                "body": Markup(body) if body else None,
            }
        return dict(
            terms,
            sign_place=partner.state_id.name or partner.city or "",
            sign_date=doc._date_parts(contract.l10n_vn_sign_date),
            company={
                "name": company.name,
                "vat": company.vat or "",
                "address": doc._address(partner),
                "phone": partner.phone or "",
                "email": partner.email or "",
                "rep_name": company.l10n_vn_legal_rep_id.name or "",
                "rep_title": company.l10n_vn_legal_rep_title or "",
            },
            employee={
                "name": employee.name or "",
                "gender": GENDERS.get(employee.gender, ""),
                "birthday": doc._date(employee.birthday),
                "nationality": employee.country_id.name or "Việt Nam",
                "personal_id": employee.l10n_vn_personal_id or "",
                "id_issue_date": doc._date(employee.l10n_vn_id_issue_date),
                "id_issue_place": employee.l10n_vn_id_issue_place or "",
                "permanent_address": permanent_address,
                "current_address": current_address,
                "phone": employee.private_phone or "",
                "email": employee.private_email or "",
            },
            wording=wording,
            extra_articles=numbers["extra"],
            individual_terms=individual_terms,
            termination_number=numbers["termination"],
            closing_number=numbers["closing"],
            number=version_zero.number or "",
            draft=not contract.l10n_vn_approved,
        )

    # ------------------------------------------------------------------ approval
    def _l10n_vn_approval_problems(self, date=None):
        """What stops the approval: missing data on ``date`` and the legal limits (D22)."""
        self.ensure_one()
        contract = self.sudo()
        kind = contract._l10n_vn_document_kind_value()
        if not kind:
            return []
        problems = contract._l10n_vn_document_missing(date)
        start = contract.date_start
        Param = self.env["base.time.parameter"].sudo()
        _ = self.env._
        if contract._l10n_vn_has_probation(kind):
            end = contract._l10n_vn_probation_end(kind)
            job = contract.l10n_vn_probation_job
            if end and job:
                try:
                    limits = Param._strict_get("vn.probation.max_days", start, contract.company_id)
                except UserError as error:
                    problems.append(error.args[0])
                else:
                    length = contract._l10n_vn_probation_days(start, end, job == "other")
                    if job in limits and length > limits[job]:
                        problems.append(
                            _(
                                "Probation of %(length)s days is longer than the %(limit)s "
                                "allowed for this job.",
                                length=length,
                                limit=limits[job],
                            )
                        )
            rate = contract._l10n_vn_probation_rate(start)[0]
            if rate is not None:
                try:
                    minimum = Param._strict_get("vn.probation.min_rate", start, contract.company_id)
                except UserError as error:
                    problems.append(error.args[0])
                else:
                    if rate < minimum:
                        problems.append(
                            _(
                                "The probation rate %(rate)s is below the legal minimum "
                                "%(minimum)s.",
                                rate=rate,
                                minimum=minimum,
                            )
                        )
        after_end = contract.date_end and contract.date_end + datetime.timedelta(days=1)
        if kind == "labour" and after_end and after_end > start + relativedelta(months=36):
            problems.append(_("A fixed-term labour contract lasts at most 36 months."))
        if kind == "labour" and contract.date_end and contract._l10n_vn_fixed_term_number() >= 3:
            # the third must be indefinite (D58)
            problems.append(
                _(
                    "A third fixed-term labour contract must be indefinite "
                    "(Labour Code Art. 20.2c)."
                )
            )
        if kind == "training" and after_end and after_end > start + relativedelta(months=3):
            problems.append(_("A training contract lasts at most 3 months."))
        return problems

    def _l10n_vn_next_number(self, kind):
        """The contract's number from the company's sequence of its form (D23)."""
        self.ensure_one()
        Sequence = self.env["ir.sequence"].sudo()
        code = f"l10n_vn.contract.{kind}"
        sequence = Sequence.search(
            [("code", "=", code), ("company_id", "=", self.company_id.id)], limit=1
        )
        if not sequence:
            sequence = Sequence.create(
                {
                    "name": f"Contract numbers ({kind})",
                    "code": code,
                    "company_id": self.company_id.id,
                    "padding": 4,
                    "use_date_range": True,
                    # a failed approval in a selection must not leave a gap
                    "implementation": "no_gap",
                }
            )
        number = sequence.next_by_id(sequence_date=self.date_start)
        result = f"{number}/{self.date_start.year}/{ABBREVIATIONS[kind]}"
        if self.company_id.l10n_vn_contract_code:
            result += f"-{self.company_id.l10n_vn_contract_code}"
        return result

    def _l10n_vn_approve_one(self):
        """Approve one contract (D21), as superuser."""
        self.ensure_one()
        _ = self.env._
        contract = self.sudo().with_context(**{UNLOCK: True})
        if contract.l10n_vn_approved:
            raise UserError(_("Contract %(contract)s is already approved.", contract=self.name))
        if contract.state not in ("draft", "open"):
            raise UserError(
                _("Contract %(contract)s is expired or cancelled.", contract=self.name)
            )
        kind = contract._l10n_vn_document_kind_value()
        problems = contract._l10n_vn_approval_problems()
        if problems:
            raise UserError(
                _("Contract %(contract)s cannot be approved:", contract=self.name)
                + "\n"
                + "\n".join(f"- {problem}" for problem in problems)
            )
        number = contract._l10n_vn_next_number(kind) if kind else False
        version = self.env["l10n_vn.contract.version"].sudo().create(
            {
                "contract_id": contract.id,
                "sequence": 0,
                "kind": "contract",
                "number": number,
                "effective_date": contract.date_start,
                "state": "approved",
                "terms": {
                    "render": contract._l10n_vn_document_terms() if kind else {},
                    "raw": contract._l10n_vn_document_raw(),
                },
                "approved_by": self.env.uid,
                "approved_at": fields.Datetime.now(),
            }
        )
        vals = {"l10n_vn_approved": True, "l10n_vn_version_id": version.id}
        if contract.state == "draft":
            if contract.date_start <= fields.Date.context_today(contract):
                vals["state"] = "open"
            else:
                vals["kanban_state"] = "done"
        contract.write(vals)
        contract.message_post(
            body=_("Contract approved: %(number)s", number=number)
            if number
            else _("Contract approved")
        )

    def action_l10n_vn_approve(self):
        """Approve the contracts (D21); a selection lists its failures (D31)."""
        self._l10n_vn_check_manager()
        if len(self) == 1:
            self._l10n_vn_approve_one()
            return False
        failures = []
        for contract in self:
            try:
                with self.env.cr.savepoint():
                    contract._l10n_vn_approve_one()
            except (UserError, ValidationError) as error:
                failures.append(error.args[0])
        if not failures:
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "type": "success",
                    "message": self.env._("%(count)s contracts approved.", count=len(self)),
                    "next": {"type": "ir.actions.client", "tag": "reload"},
                },
            }
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "warning",
                "sticky": True,
                "title": self.env._(
                    "%(failed)s of %(count)s contracts not approved",
                    failed=len(failures),
                    count=len(self),
                ),
                "message": "\n\n".join(failures),
                "next": {"type": "ir.actions.client", "tag": "reload"},
            },
        }

    # ------------------------------------------------------------------ amendments
    def _l10n_vn_check_manager(self):
        """Approving and amending: contract administration and payroll rights (D53)."""
        user = self.env.user
        if not self.env.su and not (
            user.has_group("hr_contract.group_hr_contract_manager")
            and user.has_group("payroll.group_payroll_user")
        ):
            raise AccessError(
                self.env._(
                    "Only contract administrators with payroll rights approve or change contracts."
                )
            )

    def _l10n_vn_paid_until(self):
        """The last day of the contract's payslips in approved runs, or False (D39)."""
        self.ensure_one()
        payslips = self.env["hr.payslip"].sudo().search([("contract_id", "=", self.id)])
        locked = payslips.filtered(lambda payslip: payslip._l10n_vn_locked())
        return max(locked.mapped("date_to")) if locked else False

    def _l10n_vn_changes(self, old, new, kind):
        """What an annex changes: the printed groups that differ, with their articles (D43)."""
        changes = []
        articles = GROUP_ARTICLES.get(kind, {})
        for group, number in sorted(articles.items(), key=lambda item: item[1]):
            if GROUP_KEYS[group](old) != GROUP_KEYS[group](new):
                title = ARTICLE_TITLES.get((kind, number))
                changes.append(
                    {"group": group, "number": number, "title": title, "action": "modify"}
                )
        old_body, new_body = old.get("individual_terms_body"), new.get("individual_terms_body")
        if (old_body or None) != (new_body or None):
            source = old if old_body else new
            number = self._l10n_vn_article_numbers(source)["individual"]
            if kind == "labour":
                # the article is always there: a change is a modification (D68)
                action = "modify"
            else:
                action = "modify" if old_body and new_body else ("remove" if old_body else "add")
            changes.append(
                {
                    "group": "individual",
                    "number": number,
                    "title": "Thỏa thuận khác",
                    "action": action,
                }
            )
        return changes

    def _l10n_vn_amend(self, date, reason, legal_basis=False):
        """Open an amendment from ``date`` (D39), as superuser; ``legal_basis`` (D81)."""
        self.ensure_one()
        self._l10n_vn_check_manager()
        _ = self.env._
        contract = self.sudo().with_context(**{UNLOCK: True})
        if not contract.l10n_vn_approved:
            raise UserError(_("Contract %(contract)s is not approved.", contract=self.name))
        if contract.l10n_vn_amendment_id:
            raise UserError(
                _("Contract %(contract)s already has an amendment in progress.", contract=self.name)
            )
        if contract.state not in ("draft", "open"):
            raise UserError(
                _("Contract %(contract)s is expired or cancelled.", contract=self.name)
            )
        if date < contract.date_start or (contract.date_end and date > contract.date_end):
            raise UserError(
                _("The effective date must fall within contract %(contract)s.", contract=self.name)
            )
        paid_until = contract._l10n_vn_paid_until()
        if paid_until and date <= paid_until:
            raise UserError(
                _(
                    "Contract %(contract)s is paid until %(date)s in an approved run: correct a "
                    "paid month through payroll, and amend from a later date.",
                    contract=self.name,
                    date=paid_until,
                )
            )
        version = self.env["l10n_vn.contract.version"].sudo().create(
            {
                "contract_id": contract.id,
                "sequence": max(contract.l10n_vn_version_ids.mapped("sequence") or [0]) + 1,
                "kind": "annex",
                "state": "draft",
                "effective_date": date,
                "reason": reason,
                "legal_basis": legal_basis or False,
                "terms": {"raw_before": contract._l10n_vn_document_raw()},
            }
        )
        contract.write({"l10n_vn_amendment_id": version.id})
        contract.message_post(
            body=_("Amendment opened from %(date)s: %(reason)s", date=date, reason=reason)
        )
        return version

    def _l10n_vn_approve_amendment_one(self):
        """Approve the amendment in progress as the contract's next version (D42)."""
        self.ensure_one()
        _ = self.env._
        contract = self.sudo().with_context(**{UNLOCK: True})
        version = contract.l10n_vn_amendment_id
        if not version:
            raise UserError(_("Contract %(contract)s has no amendment in progress.", contract=self.name))
        date = version.effective_date
        kind = contract._l10n_vn_document_kind_value()
        render, changes, number = {}, [], False
        if kind:
            problems = contract._l10n_vn_approval_problems(date)
            if problems:
                raise UserError(
                    _("The amendment of contract %(contract)s cannot be approved:", contract=self.name)
                    + "\n"
                    + "\n".join(f"- {problem}" for problem in problems)
                )
            render = contract._l10n_vn_document_terms(date)
            current = (contract.l10n_vn_version_id.terms or {}).get("render") or {}
            changes = contract._l10n_vn_changes(current, render, kind)
            raw_before = (version.terms or {}).get("raw_before") or {}
            # D84: a change of pay lines alone is approved unprinted
            if not changes and not contract._l10n_vn_pay_lines_changed(raw_before):
                raise UserError(
                    _(
                        "Nothing printed in contract %(contract)s changes on %(date)s.",
                        contract=self.name,
                        date=date,
                    )
                )
            contract_number = contract._l10n_vn_version_zero().number
            if contract_number and changes:
                # D84: annexes are counted, so an unnumbered version leaves no gap
                printed = contract.l10n_vn_version_ids.filtered(
                    lambda other: other.kind == "annex"
                    and other.state == "approved"
                    and other.number
                    and other != version
                )
                number = f"{len(printed) + 1:02d}/{contract_number}"
        version.write(
            {
                "number": number,
                "state": "approved",
                "terms": dict(
                    version.terms or {},
                    render=render,
                    raw=contract._l10n_vn_document_raw(),
                    changes=changes,
                ),
                "approved_by": self.env.uid,
                "approved_at": fields.Datetime.now(),
            }
        )
        contract.write({"l10n_vn_version_id": version.id, "l10n_vn_amendment_id": False})
        contract.message_post(
            body=_("Annex approved: %(number)s", number=number) if number else _("Amendment approved")
        )
        return version

    def _l10n_vn_document_payslips(self):
        """The employee's payslips, not rejected, whose period meets the contract's (D88)."""
        self.ensure_one()
        contract = self.sudo()
        domain = [
            ("employee_id", "=", contract.employee_id.id),
            ("state", "!=", "cancel"),
            ("date_to", ">=", contract.date_start),
        ]
        if contract.date_end:
            domain.append(("date_from", "<=", contract.date_end))
        return self.env["hr.payslip"].sudo().search(domain)

    def action_l10n_vn_cancel_contract(self):
        """Cancel contracts made by mistake that no payslip has used (D88)."""
        self._l10n_vn_check_manager()
        _ = self.env._
        for contract in self.sudo():
            if contract.state not in ("draft", "open"):
                raise UserError(
                    _("Contract %(contract)s is expired or cancelled.", contract=contract.name)
                )
            if contract.l10n_vn_amendment_id:
                raise UserError(
                    _(
                        "Contract %(contract)s has an amendment in progress: cancel the "
                        "amendment first.",
                        contract=contract.name,
                    )
                )
            payslip = contract._l10n_vn_document_payslips()[:1]
            if payslip:
                raise UserError(
                    _(
                        "Contract %(contract)s cannot be cancelled: payslip %(payslip)s covers its "
                        "period. Set its end date instead, or remove the payslip first.",
                        contract=contract.name,
                        payslip=payslip.display_name,
                    )
                )
            contract.with_context(**{UNLOCK: True}).write({"state": "cancel"})
            contract._message_log(body=_("Contract cancelled: made by mistake, no payslip used it."))
        return False

    def action_l10n_vn_amend(self):
        self.ensure_one()
        self._l10n_vn_check_manager()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Amend Contract"),
            "res_model": "l10n_vn.contract.amend.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_contract_id": self.id},
        }

    def action_l10n_vn_approve_amendment(self):
        self._l10n_vn_check_manager()
        for contract in self:
            contract._l10n_vn_approve_amendment_one()
        return False

    def action_l10n_vn_cancel_amendment(self):
        """Put the contract back as it was when the amendment opened (D44)."""
        self._l10n_vn_check_manager()
        for contract in self.sudo().with_context(**{UNLOCK: True}):
            version = contract.l10n_vn_amendment_id
            if not version:
                continue
            raw = (version.terms or {}).get("raw_before") or {}
            vals = {}
            for name in LOCKED_FIELDS + ["date_end"]:
                if name not in raw:
                    continue
                field = contract._fields[name]
                value = raw[name]
                current = contract[name]
                if field.type == "many2one":
                    if current.id != (value or False):
                        vals[name] = value or False
                elif field.type == "date":
                    if (fields.Date.to_string(current) if current else False) != value:
                        vals[name] = value or False
                elif field.type == "html":
                    if str(current or "") != (value or ""):
                        vals[name] = value or False
                elif current != value:
                    vals[name] = value
            vals["l10n_vn_amendment_id"] = False
            contract.write(vals)
            kept = {line["id"]: line for line in raw.get("pay_lines", [])}
            # the new lines first, so the old ones can run on again without overlap
            contract.l10n_vn_line_ids.filtered(lambda line: line.id not in kept).unlink()
            for line in contract.l10n_vn_line_ids:
                date_to = kept[line.id]["date_to"]
                if (fields.Date.to_string(line.date_to) if line.date_to else False) != date_to:
                    line.date_to = date_to or False
            version.unlink()
            contract.message_post(body=self.env._("Amendment cancelled"))
        return False

    def action_l10n_vn_next_contract(self):
        self.ensure_one()
        self._l10n_vn_check_manager()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Next Contract"),
            "res_model": "l10n_vn.contract.next.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_contract_id": self.id},
        }

    def _l10n_vn_next_contract(self, date_start, contract_type, date_end=False):
        """The next contract from ``date_start`` (D50)."""
        self.ensure_one()
        self._l10n_vn_check_manager()
        contract = self.sudo()
        last_day = date_start - datetime.timedelta(days=1)
        if last_day < contract.date_start:
            raise UserError(
                self.env._(
                    "The next contract must start after contract %(contract)s starts.",
                    contract=self.name,
                )
            )
        lines = contract.l10n_vn_line_ids._l10n_vn_in_force(last_day)
        if not contract.date_end or contract.date_end > last_day:
            contract.date_end = last_day
        values = {
            "date_start": date_start,
            "date_end": date_end or False,
            "contract_type_id": contract_type.id,
            "state": "draft",
            "kanban_state": "normal",
            "l10n_vn_probation_form": "none",
            "trial_date_end": False,
            "l10n_vn_line_ids": [],
            # core does not copy the calendar; the new contract names this one (D59)
            "resource_calendar_id": contract.resource_calendar_id.id,
            "l10n_vn_previous_contract_id": contract.id,
        }
        participant = contract_type.sudo().l10n_vn_participant_type_id
        if participant:
            values["l10n_vn_participant_type_id"] = participant.id
        new = contract.copy(values)
        Line = self.env["l10n_vn.payroll.contract.line"].sudo()
        for line in lines:
            Line.create(
                {
                    "contract_id": new.id,
                    "component_id": line.component_id.id,
                    "amount": line.amount,
                    "scale_key": line.scale_key,
                    "in_cell": line.in_cell,
                    "granted_by": line.granted_by.id,
                    "review_date": line.review_date,
                    "note": line.note,
                    "date_from": date_start,
                }
            )
        return new.with_env(self.env)

    # ------------------------------------------------------------------ lock
    def _l10n_vn_locked_fields(self):
        if self.sudo().l10n_vn_amendment_id:
            return [name for name in LOCKED_FIELDS if name not in AMENDABLE_FIELDS]
        return list(LOCKED_FIELDS)

    def _l10n_vn_check_running(self, vals):
        """D27: Running only through approval where the company says so."""
        if vals.get("state") != "open":
            return
        blocked = self.sudo().filtered(
            lambda contract: contract.company_id.l10n_vn_contract_approval
            and not contract.l10n_vn_approved
            and contract.state != "open"
        )
        if blocked:
            raise ValidationError(
                self.env._(
                    "Contract %(contract)s must be approved before it runs.",
                    contract=blocked[0].name,
                )
            )

    def _l10n_vn_check_lock(self, vals):
        """D28, D29: an approved contract keeps its terms."""
        if any(name in vals for name in APPROVAL_FIELDS):
            raise ValidationError(self.env._("Only the approval sets a contract approved."))
        fields_model = self.env["ir.model.fields"]
        for contract in self.sudo().filtered("l10n_vn_approved"):
            changed = []
            for name in contract._l10n_vn_locked_fields():
                if name not in vals:
                    continue
                field = contract._fields[name]
                new = field.convert_to_record(field.convert_to_cache(vals[name], contract), contract)
                old = contract[name]
                if field.type == "html":
                    new, old = str(new or ""), str(old or "")
                if new != old:
                    changed.append(name)
            if "date_end" in vals and contract.date_end:
                new_end = fields.Date.to_date(vals["date_end"])
                if not new_end or new_end > contract.date_end:
                    changed.append("date_end")
            if changed:
                labels = ", ".join(
                    fields_model._get("hr.contract", name).field_description for name in changed
                )
                raise ValidationError(
                    self.env._(
                        "Contract %(contract)s is approved: %(fields)s cannot change. Use an "
                        "amendment or a new contract.",
                        contract=contract.name,
                        fields=labels,
                    )
                )

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.context.get(UNLOCK) and any(
            name in vals for vals in vals_list for name in APPROVAL_FIELDS
        ):
            raise ValidationError(self.env._("Only the approval sets a contract approved."))
        contracts = super().create(vals_list)
        if not self.env.context.get(UNLOCK):
            blocked = contracts.sudo().filtered(
                lambda contract: contract.state == "open"
                and contract.company_id.l10n_vn_contract_approval
                and not contract.l10n_vn_approved
            )
            if blocked:
                raise ValidationError(
                    self.env._(
                        "Contract %(contract)s must be approved before it runs.",
                        contract=blocked[0].name,
                    )
                )
        return contracts

    def write(self, vals):
        if not self.env.context.get(UNLOCK):
            self._l10n_vn_check_running(vals)
            self._l10n_vn_check_lock(vals)
        return super().write(vals)

    def unlink(self):
        approved = self.sudo().filtered("l10n_vn_approved")
        if approved:
            raise UserError(
                self.env._(
                    "Contract %(contract)s is approved and cannot be deleted; cancel it instead.",
                    contract=approved[0].name,
                )
            )
        return super().unlink()

    # ------------------------------------------------------------------ actions
    def action_l10n_vn_print(self):
        for contract in self:
            if not contract._l10n_vn_document_kind_value():
                raise UserError(
                    self.env._(
                        "Contract %(contract)s has no contract document.", contract=contract.name
                    )
                )
        # config=False: the forms do not use the company's document layout, so an
        # administrator is not sent to the layout wizard first
        return self.env.ref(
            "l10n_vn_hr_contract_document.action_report_contract"
        ).report_action(self, config=False)

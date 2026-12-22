# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import SQL, float_compare

# The context key under which the booking and the rebuild write (with elevated rights only).
IE_ATTRIBUTION_REFRESH = "ie_attribution_refresh"
# Inspection states in which QC edits attributions.
EDITABLE_STATES = ("plan", "draft", "ready")
# States whose result is final, and those in which repairs can be recorded.
FINAL_STATES = ("success", "failed")
CONFIRMED_STATES = ("waiting", *FINAL_STATES)
DETECTION_POINTS = [
    ("inline", "Inline"),
    ("end_of_line", "End of Line"),
    ("final_audit", "Final Audit"),
]
# Written only by the system: the booking, then what each rebuild derives from the credits.
BOOKING_FIELDS = ("ie_date", "ie_period_id")
DERIVED_NOTHING = {
    "credit_id": False,
    "employee_id": False,
    "family_id": False,
    "sam": 0.0,
    "k_def": 0.0,
    "dd": 0.0,
}
# The usage decision, written only by its actions (D14).
NO_DECISION = {"disposition_id": False, "disposition_by_id": False, "disposition_at": False}
SYSTEM_FIELDS = {*BOOKING_FIELDS, *DERIVED_NOTHING, *NO_DECISION}
# Dispositions that do not end a defect: its repair and QC's result say the same.
NOT_CLOSING_CODES = ("accept_rework", "reinspect")


class IeDefectAttribution(models.Model):
    _name = "ie.defect.attribution"
    _description = "Defect Attribution"
    _order = "id"

    inspection_id = fields.Many2one(
        comodel_name="qc.inspection", required=True, index=True, ondelete="cascade"
    )
    inspection_line_id = fields.Many2one(
        comodel_name="qc.inspection.line",
        string="Defect",
        required=True,
        index=True,
        ondelete="cascade",
        help="The failed line of the inspection these pieces come from.",
    )
    inspection_state = fields.Selection(related="inspection_id.state", string="Inspection Status")
    defect_code_id = fields.Many2one(
        related="inspection_line_id.qms_defect_code_id", store=True, string="Defect Code"
    )
    detection_point = fields.Selection(related="inspection_id.ie_detection_point", store=True)
    coupon = fields.Char(
        store=False,
        search="_search_coupon",
        help="Scan the bundle's coupon: it fills the bundle and the operation.",
    )
    bundle_domain = fields.Binary(compute="_compute_bundle_domain", exportable=False)
    operation_domain = fields.Binary(compute="_compute_operation_domain", exportable=False)
    bundle_id = fields.Many2one(
        comodel_name="mes.bundle", required=True, index=True, ondelete="restrict"
    )
    operation_id = fields.Many2one(
        comodel_name="mrp.routing.workcenter", string="Operation", ondelete="restrict"
    )
    qty = fields.Float(
        string="Pieces", digits="Product Unit of Measure", required=True, default=1.0
    )
    responsibility = fields.Selection(
        selection=[
            ("operator", "Operator"),
            ("material", "Material"),
            ("cutting", "Cutting"),
            ("machine", "Machine"),
            ("unknown", "Unknown"),
        ],
        required=True,
        default="operator",
    )
    line_id = fields.Many2one(related="bundle_id.line_id", string="Line", store=True)
    company_id = fields.Many2one(related="bundle_id.company_id", store=True, index=True)

    # The booking: set when the inspection's result is final (D7)
    ie_date = fields.Date(string="Booking Date", readonly=True, copy=False, index=True)
    ie_period_id = fields.Many2one(
        comodel_name="ie.period",
        string="IE Period",
        readonly=True,
        copy=False,
        index=True,
        ondelete="restrict",
    )
    # Derived by each rebuild while the period is open, frozen by its close (D7)
    credit_id = fields.Many2one(
        comodel_name="mes.credit", readonly=True, copy=False, ondelete="set null"
    )
    employee_id = fields.Many2one(
        comodel_name="hr.employee",
        string="Attributed To",
        readonly=True,
        copy=False,
        index=True,
        help="The worker who holds the credit of the bundle operation.",
    )
    family_id = fields.Many2one(
        comodel_name="ie.family", string="Family", readonly=True, copy=False, ondelete="restrict"
    )
    sam = fields.Float(string="SAM", digits=(16, 4), readonly=True, copy=False)
    k_def = fields.Float(string="Factor", digits=(16, 4), readonly=True, copy=False)
    dd = fields.Float(
        string="Deduction",
        digits=(16, 4),
        readonly=True,
        copy=False,
        help="Pieces × SAM × the defect factor, in minutes; 0 without a worker.",
    )
    # From the repairs (D11)
    repair_ids = fields.One2many(
        comodel_name="ie.repair", inverse_name="attribution_id", string="Repairs"
    )
    repaired_qty = fields.Float(
        string="Repaired",
        digits="Product Unit of Measure",
        compute="_compute_repairs",
        store=True,
        help="Pieces whose repair passed.",
    )
    failures = fields.Integer(string="Failed Repairs", compute="_compute_repairs", store=True)
    # The outcome (D14)
    disposition_id = fields.Many2one(
        comodel_name="qms.disposition",
        string="Usage Decision",
        readonly=True,
        copy=False,
        ondelete="restrict",
        help="What became of the pieces that were not repaired. It changes no figure and moves no stock.",
    )
    disposition_by_id = fields.Many2one(
        comodel_name="res.users", string="Decided By", readonly=True, copy=False
    )
    disposition_at = fields.Datetime(string="Decided On", readonly=True, copy=False)
    open_qty = fields.Float(
        string="Open Pieces",
        digits="Product Unit of Measure",
        compute="_compute_repairs",
        store=True,
        help="Pieces with neither a pending or passed repair nor a usage decision.",
    )
    closed_qty = fields.Float(
        string="Closed Pieces",
        digits="Product Unit of Measure",
        compute="_compute_repairs",
        store=True,
        help="Pieces not repaired, covered by the usage decision.",
    )
    status = fields.Selection(
        selection=[
            ("open", "Open"),
            ("repair", "Under Repair"),
            ("repaired", "Repaired"),
            ("closed", "Closed"),
        ],
        compute="_compute_repairs",
        store=True,
        index=True,
    )

    _sql_constraints = [
        ("qty_positive", "CHECK (qty > 0)", "The attributed pieces must be positive."),
        (
            "operator_operation",
            "CHECK (responsibility <> 'operator' OR operation_id IS NOT NULL)",
            "An operator's defect needs its operation.",
        ),
    ]

    @api.depends("bundle_id", "operation_id", "defect_code_id")
    def _compute_display_name(self):
        for attribution in self:
            defect = attribution.sudo()
            names = (defect.bundle_id.name, defect.operation_id.name, defect.defect_code_id.name)
            attribution.display_name = " · ".join(name for name in names if name) or self.env._("New")

    # ------------------------------------------------------------------
    # Entry (D3)
    # ------------------------------------------------------------------

    @api.depends("inspection_id")
    def _compute_bundle_domain(self):
        for attribution in self:
            attribution.bundle_domain = attribution.inspection_id._ie_bundle_domain()

    @api.depends("bundle_id")
    def _compute_operation_domain(self):
        for attribution in self:
            bundle = attribution.bundle_id.sudo()
            operations = bundle._mes_operations() if bundle else self.env["mrp.routing.workcenter"]
            attribution.operation_domain = [("id", "in", operations.ids)]

    @api.model
    def _ie_parse_coupon(self, code):
        """The bundle and the operation of a coupon, as a terminal would read it."""
        parsed = self.env["mes.bundle"]._mes_parse_coupon(code)
        if parsed:
            bundle = self.env["mes.bundle"].sudo().browse(parsed[0]).exists()
            operation = self.env["mrp.routing.workcenter"].sudo().browse(parsed[1]).exists()
            if bundle and operation and operation in bundle._mes_operations():
                return bundle, operation
        raise UserError(self.env._("Unknown coupon %(code)s.", code=code))

    @api.onchange("coupon")
    def _onchange_coupon(self):
        if not self.coupon:
            return None
        coupon, self.coupon = self.coupon, False
        try:
            bundle, operation = self._ie_parse_coupon(coupon)
        except UserError as error:
            return {"warning": {"title": self.env._("Coupon"), "message": str(error)}}
        self.bundle_id = bundle.id
        self.operation_id = operation.id
        return None

    @api.model
    def _ie_entry_vals(self, vals):
        """The values a user enters, with a coupon read into its bundle and operation.

        A bundle or an operation given with the coupon stands: it was corrected after the scan."""
        vals = dict(vals)
        coupon = vals.pop("coupon", False)
        if coupon:
            bundle, operation = self._ie_parse_coupon(coupon)
            vals.setdefault("bundle_id", bundle.id)
            vals.setdefault("operation_id", operation.id)
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [
            {key: value for key, value in self._ie_entry_vals(vals).items() if key not in SYSTEM_FIELDS}
            for vals in vals_list
        ]
        attributions = super().create(vals_list)
        attributions._ie_check_editable()
        attributions._ie_check_bundle()
        attributions._ie_check_bundle_limit()
        return attributions

    def write(self, vals):
        if self._ie_is_refresh():
            return super().write(vals)
        vals = self._ie_entry_vals(vals)
        if SYSTEM_FIELDS & vals.keys():
            raise UserError(
                self.env._("The booking, the deduction and the usage decision of a defect are not entered.")
            )
        self._ie_check_editable()
        res = super().write(vals)
        if "inspection_id" in vals:
            self._ie_check_editable()
        if {"inspection_id", "inspection_line_id", "bundle_id", "operation_id"} & vals.keys():
            self._ie_check_bundle()
        if {"inspection_id", "bundle_id", "operation_id", "qty"} & vals.keys():
            self._ie_check_bundle_limit()
        return res

    def unlink(self):
        self._ie_check_editable()
        return super().unlink()

    # ------------------------------------------------------------------
    # Repairs (D11)
    # ------------------------------------------------------------------

    @api.depends("qty", "disposition_id", "repair_ids.qty", "repair_ids.result")
    def _compute_repairs(self):
        for attribution in self:
            pieces = {"pending": 0.0, "pass": 0.0, "fail": 0.0}
            failures = 0
            for repair in attribution.repair_ids:
                pieces[repair.result] += repair.qty
                failures += repair.result == "fail"
            decided = bool(attribution.disposition_id)
            open_qty = 0.0 if decided else attribution.qty - pieces["pending"] - pieces["pass"]
            attribution.repaired_qty = pieces["pass"]
            attribution.failures = failures
            attribution.open_qty = open_qty
            attribution.closed_qty = attribution.qty - pieces["pass"] if decided else 0.0
            if float_compare(open_qty, 0.0, precision_digits=4) > 0:
                attribution.status = "open"
            elif pieces["pending"]:
                attribution.status = "repair"
            else:
                attribution.status = "closed" if decided else "repaired"

    @api.model
    def _search_coupon(self, operator, value):
        """The defects of a scanned coupon's bundle and operation; none for an unknown coupon."""
        if operator not in ("=", "like", "ilike", "=like", "=ilike") or not isinstance(value, str):
            raise UserError(self.env._("Defects can only be searched by a whole coupon."))
        try:
            bundle, operation = self._ie_parse_coupon(value)
        except UserError:
            return [(0, "=", 1)]
        return [("bundle_id", "=", bundle.id), ("operation_id", "=", operation.id)]

    def _ie_touch(self):
        """Update the rows without changing them, so that a concurrent change fails and is retried.

        As for the bundles (TD-78): a plain lock would still read the older snapshot."""
        if not self:
            return
        self.env.flush_all()
        for attribution_id in sorted(self.ids):
            self.env.cr.execute(
                SQL("UPDATE ie_defect_attribution SET id = id WHERE id = %s", attribution_id)
            )

    def action_ie_record_repair(self):
        """A new repair of this defect, in a dialog."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Record Repair"),
            "res_model": "ie.repair",
            "view_mode": "form",
            "views": [(self.env.ref("ie_quality.ie_repair_view_form_record").id, "form")],
            "target": "new",
            "context": {"default_attribution_id": self.id, "default_qty": self.open_qty},
        }

    # ------------------------------------------------------------------
    # The usage decision (D14)
    # ------------------------------------------------------------------

    def _ie_check_qc(self):
        if not (
            self.env.su
            or self.env.user.has_group("quality_control_oca.group_quality_control_user")
        ):
            raise AccessError(
                self.env._("Only quality control users can decide what becomes of a defect.")
            )

    def _ie_check_closable(self):
        """Only defects of confirmed inspections with open pieces and no repair in progress close."""
        _ = self.env._
        for attribution in self.sudo():
            if attribution.inspection_id.state not in CONFIRMED_STATES:
                raise UserError(_("Confirm the inspection before closing its defects."))
            if any(repair.result == "pending" for repair in attribution.repair_ids):
                raise UserError(_("Set the result of the pending repairs first."))
            if attribution.status != "open":
                raise UserError(_("These defects have no open pieces."))

    def action_ie_close(self):
        """Ask for the usage decision of the defects' open pieces."""
        self._ie_check_qc()
        self._ie_check_closable()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Close Without Repair"),
            "res_model": "ie.defect.close",
            "view_mode": "form",
            "target": "new",
            "context": {"default_attribution_ids": [(6, 0, self.ids)]},
        }

    def _ie_close(self, disposition):
        """Give the defects their usage decision, all or none."""
        self._ie_check_qc()
        self._ie_touch()
        self._ie_check_closable()
        if not disposition or disposition.code in NOT_CLOSING_CODES:
            raise UserError(self.env._("Choose a decision that ends the defect."))
        self._ie_system_write(
            {
                "disposition_id": disposition.id,
                "disposition_by_id": self.env.uid,
                "disposition_at": fields.Datetime.now(),
            }
        )

    def action_ie_reopen(self):
        """Remove the usage decision."""
        self._ie_check_qc()
        if any(not attribution.disposition_id for attribution in self):
            raise UserError(self.env._("Only closed defects can be reopened."))
        self._ie_system_write(NO_DECISION)
        return True

    # ------------------------------------------------------------------
    # Checks
    # ------------------------------------------------------------------

    def _ie_is_refresh(self):
        return self.env.su and self.env.context.get(IE_ATTRIBUTION_REFRESH)

    def _ie_check_editable(self):
        """Attributions follow their inspection: locked once it is confirmed (D5)."""
        if any(attribution.inspection_id.state not in EDITABLE_STATES for attribution in self):
            raise UserError(
                self.env._(
                    "The inspection is confirmed: cancel it and return it to draft to correct "
                    "its attributions."
                )
            )

    def _ie_check_bundle(self):
        """The defect is the inspection's own, the bundle one it checks, the operation the bundle's."""
        _ = self.env._
        for attribution in self.sudo():
            inspection = attribution.inspection_id
            bundle = attribution.bundle_id
            if attribution.inspection_line_id.inspection_id != inspection:
                raise UserError(_("The defect must be a line of the same inspection."))
            if not bundle.filtered_domain(inspection._ie_bundle_domain()):
                raise UserError(
                    _(
                        "Bundle %(bundle)s does not belong to what this inspection checks.",
                        bundle=bundle.name,
                    )
                )
            if attribution.operation_id and attribution.operation_id not in bundle._mes_operations():
                raise UserError(
                    _(
                        "%(operation)s is not an operation of bundle %(bundle)s.",
                        operation=attribution.operation_id.name,
                        bundle=bundle.name,
                    )
                )

    def _ie_check_bundle_limit(self):
        """A bundle operation has at most the bundle's quantity of defective pieces (D6)."""
        attributions = self.sudo()
        bundles = attributions.bundle_id.sorted("id")
        self.env.flush_all()
        for bundle in bundles:
            # Touched, not only locked: under repeatable read a transaction that waited on a plain
            # lock still misses the attribution just committed. On a touched row it fails, and Odoo
            # retries it on a fresh snapshot (TD-78).
            self.env.cr.execute(SQL("UPDATE mes_bundle SET id = id WHERE id = %s", bundle.id))
        totals = {
            (bundle.id, operation.id): total
            for bundle, operation, total in self.sudo()._read_group(
                [("bundle_id", "in", bundles.ids), ("inspection_id.state", "!=", "canceled")],
                ["bundle_id", "operation_id"],
                ["qty:sum"],
            )
        }
        for attribution in attributions:
            bundle, operation = attribution.bundle_id, attribution.operation_id
            total = totals.get((bundle.id, operation.id), 0.0)
            if float_compare(total, bundle.qty, precision_digits=4) > 0:
                raise UserError(
                    self.env._(
                        "%(operation)s of bundle %(bundle)s would have %(total)s defective pieces; "
                        "the bundle has %(qty)s.",
                        operation=operation.name or self.env._("No operation"),
                        bundle=bundle.name,
                        total=f"{total:g}",
                        qty=f"{bundle.qty:g}",
                    )
                )

    # ------------------------------------------------------------------
    # Booking and derived fields (D7)
    # ------------------------------------------------------------------

    def _ie_system_write(self, vals):
        self.sudo().with_context(**{IE_ATTRIBUTION_REFRESH: True}).write(vals)

    @api.model
    def _ie_refresh(self, periods):
        """Derive credit, worker, family, SAM and deduction of the attributions booked in the periods.

        The worker is the current holder of the bundle operation's credit (spec §6.2)."""
        attributions = self.sudo().search([("ie_period_id", "in", periods.ids)])
        credits = {
            (credit.bundle_id.id, credit.operation_id.id): credit
            for credit in self.env["mes.credit"]
            .sudo()
            .search([("bundle_id", "in", attributions.bundle_id.ids)])
        }
        factors = {}
        for attribution in attributions:
            company, date = attribution.company_id, attribution.ie_date
            if (company, date) not in factors:
                factors[(company, date)] = self.env["base.time.parameter"]._strict_get(
                    "ie.k_def", date, company
                )
            k_def = factors[(company, date)]
            credit = credits.get(
                (attribution.bundle_id.id, attribution.operation_id.id), self.env["mes.credit"]
            )
            if credit.ie_method_id:
                family, sam = credit.ie_family_id, credit.ie_sam
            else:
                method = attribution.operation_id.ie_method_id
                family = method.family_id
                sam = method._ie_sam_at(date).sam if method else 0.0
            employee = credit.employee_id if attribution.responsibility == "operator" else False
            vals = {
                "credit_id": credit.id,
                "employee_id": employee.id if employee else False,
                "family_id": family.id,
                "sam": sam,
                "k_def": k_def,
                "dd": attribution.qty * sam * k_def if employee else 0.0,
            }
            changed = {
                field: value
                for field, value in vals.items()
                if (
                    float_compare(attribution[field], value, precision_digits=4)
                    if field in ("sam", "k_def", "dd")
                    else attribution[field].id != value
                )
            }
            if changed:
                attribution._ie_system_write(changed)

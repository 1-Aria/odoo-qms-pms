# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.tools import float_compare


class IeMethod(models.Model):
    _name = "ie.method"
    _description = "Library Method"
    _order = "code"
    _rec_names_search = ["code", "name"]

    code = fields.Char(required=True, help="The library operation code, as in timeSSD.")
    name = fields.Char(required=True, translate=True)
    family_id = fields.Many2one(
        comodel_name="ie.family", required=True, ondelete="restrict", index=True
    )
    machine_type_id = fields.Many2one(related="family_id.machine_type_id", store=True)
    grade = fields.Selection(related="family_id.grade")
    tst = fields.Float(string="TST", digits=(16, 4), help="For reference.")
    allowance = fields.Float(digits=(16, 4), help="For reference.")
    sam_version_ids = fields.One2many(comodel_name="ie.sam.version", inverse_name="method_id")
    sam = fields.Float(string="Current SAM", digits=(16, 4), compute="_compute_sam")
    operation_ids = fields.One2many(
        comodel_name="mrp.routing.workcenter", inverse_name="ie_method_id"
    )
    operation_count = fields.Integer(compute="_compute_operation_count")
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("code_unique", "UNIQUE (code)", "This method code already exists."),
    ]

    @api.depends("code", "name")
    def _compute_display_name(self):
        for method in self:
            method.display_name = f"[{method.code}] {method.name}"

    @api.depends("sam_version_ids.date_from", "sam_version_ids.sam")
    def _compute_sam(self):
        today = fields.Date.context_today(self)
        for method in self:
            method.sam = method._ie_sam_at(today).sam

    def _compute_operation_count(self):
        Operation = self.env["mrp.routing.workcenter"].sudo()
        for method in self:
            method.operation_count = Operation.search_count([("ie_method_id", "=", method.id)])

    def write(self, vals):
        res = super().write(vals)
        if "family_id" in vals:
            self._ie_flag_open_credits()
        return res

    def _ie_flag_open_credits(self):
        """Make the methods' credits booked in open periods wait for enrichment again."""
        if not self:
            return
        credits = (
            self.env["mes.credit"]
            .sudo()
            .with_context(active_test=False)
            .search(
                [
                    ("ie_period_id.state", "=", "open"),
                    "|",
                    ("ie_method_id", "in", self.ids),
                    ("operation_id.ie_method_id", "in", self.ids),
                ]
            )
        )
        credits.filtered(lambda credit: not credit.ie_to_enrich).write({"ie_to_enrich": True})

    def _ie_sam_at(self, date):
        """The SAM version in force on a date: the latest one dated on or before it."""
        self.ensure_one()
        return self.sam_version_ids.filtered(lambda version: version.date_from <= date).sorted(
            "date_from", reverse=True
        )[:1]

    def _ie_refresh_operation_times(self):
        """Bring the expected durations of the methods' operations in line with their current SAM."""
        if not self:
            return
        Operation = self.env["mrp.routing.workcenter"].sudo().with_context(tracking_disable=True)
        operations = Operation.search([("ie_method_id", "in", self.ids)])
        today = fields.Date.context_today(self)
        sams = {}
        for operation in operations:
            method = operation.ie_method_id
            if method.id not in sams:
                sams[method.id] = method.sudo()._ie_sam_at(today).sam
            sam = sams[method.id]
            if sam <= 0:
                continue
            if operation.time_mode != "manual" or float_compare(
                operation.time_cycle_manual, sam, precision_digits=4
            ):
                operation.write({"time_mode": "manual", "time_cycle_manual": sam})

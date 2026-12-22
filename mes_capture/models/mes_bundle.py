# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import re

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import SQL

COUPON_RE = re.compile(r"M(\d{1,9})-(\d{1,9})")


class MesBundle(models.Model):
    _name = "mes.bundle"
    _description = "Bundle"
    _inherit = ["mail.thread"]
    _order = "production_id desc, number"
    _check_company_auto = True

    name = fields.Char(
        string="Bundle", required=True, readonly=True, copy=False, index="trigram"
    )
    production_id = fields.Many2one(
        comodel_name="mrp.production",
        string="Manufacturing Order",
        required=True,
        readonly=True,
        index=True,
        ondelete="restrict",
        check_company=True,
        tracking=True,
    )
    number = fields.Integer(required=True, readonly=True, copy=False)
    product_id = fields.Many2one(
        related="production_id.product_id", store=True, index=True
    )
    product_tmpl_id = fields.Many2one(
        string="Style", related="product_id.product_tmpl_id", store=True, index=True
    )
    product_uom_id = fields.Many2one(related="production_id.product_uom_id")
    production_state = fields.Selection(string="MO Status", related="production_id.state")
    production_qty = fields.Float(string="MO Quantity", related="production_id.product_qty")
    qty = fields.Float(
        string="Quantity", required=True, digits="Product Unit of Measure", tracking=True
    )
    shade = fields.Char(
        tracking=True, help="Shade or dye lot of the cut panels, for information."
    )
    line_id = fields.Many2one(
        comodel_name="mrp.workcenter",
        string="Line",
        required=True,
        check_company=True,
        tracking=True,
    )
    state = fields.Selection(
        selection=[("open", "Open"), ("cancelled", "Cancelled")],
        required=True,
        default="open",
        readonly=True,
        copy=False,
        tracking=True,
    )
    cancel_reason = fields.Char(readonly=True, copy=False, tracking=True)
    printed_at = fields.Datetime(string="First Printed", readonly=True, copy=False)
    operation_count = fields.Integer(
        string="Operations", compute="_compute_operation_count"
    )
    company_id = fields.Many2one(
        related="production_id.company_id", store=True, index=True
    )
    credit_ids = fields.One2many(comodel_name="mes.credit", inverse_name="bundle_id", string="Credits")
    credited_count = fields.Integer(string="Credited", compute="_compute_credited_count")
    review_count = fields.Integer(string="Open Review Items", compute="_compute_review_count")

    _sql_constraints = [
        (
            "production_number_unique",
            "UNIQUE (production_id, number)",
            "A bundle number is used only once per manufacturing order.",
        ),
        ("qty_positive", "CHECK (qty > 0)", "A bundle's quantity must be positive."),
    ]

    def _compute_operation_count(self):
        for bundle in self:
            bundle.operation_count = len(bundle._mes_operations())

    def _compute_credited_count(self):
        for bundle in self:
            bundle.credited_count = len(bundle._mes_operations() & bundle._mes_credited_operations())

    def _compute_review_count(self):
        groups = self.env["mes.review"]._read_group(
            [("bundle_id", "in", self.ids), ("state", "=", "open")], ["bundle_id"], ["__count"]
        )
        counts = {bundle.id: count for bundle, count in groups}
        for bundle in self:
            bundle.review_count = counts.get(bundle.id, 0)

    def _mes_credits(self, active_only=True):
        """The bundles' production credits: repair credits never make an operation credited."""
        Credit = self.env["mes.credit"].sudo()
        if not active_only:
            Credit = Credit.with_context(active_test=False)
        return Credit.search([("bundle_id", "in", self.ids), ("kind", "=", "production")])

    def _mes_credited_operations(self):
        return self._mes_credits().operation_id

    @api.model_create_multi
    def create(self, vals_list):
        next_number = {}
        for vals in vals_list:
            production = self.env["mrp.production"].browse(vals.get("production_id"))
            if not production:
                continue
            if production.id not in next_number:
                existing = (
                    self.sudo()
                    .search([("production_id", "=", production.id)])
                    .mapped("number")
                )
                next_number[production.id] = max(existing, default=0)
            if vals.get("number"):
                next_number[production.id] = max(next_number[production.id], vals["number"])
            else:
                next_number[production.id] += 1
                vals["number"] = next_number[production.id]
            vals["name"] = "%s-%02d" % (production.sudo().name, vals["number"])
        return super(MesBundle, self.with_context(mail_create_nolog=True)).create(vals_list)

    def write(self, vals):
        if "qty" in vals:
            printed = self.filtered("printed_at")
            if printed:
                raise UserError(
                    self.env._(
                        "The quantity of %(bundles)s cannot change: the ticket is printed. "
                        "Cancel the bundle and generate a new one.",
                        bundles=", ".join(printed.mapped("name")),
                    )
                )
            credited = self._mes_credits().bundle_id
            if credited:
                raise UserError(
                    self.env._(
                        "The quantity of %(bundles)s cannot change: operations are credited.",
                        bundles=", ".join(credited.mapped("name")),
                    )
                )
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_except_used(self):
        printed = self.filtered("printed_at")
        if printed:
            raise UserError(
                self.env._(
                    "%(bundles)s cannot be deleted: the ticket is printed. "
                    "Cancel the bundle instead.",
                    bundles=", ".join(printed.mapped("name")),
                )
            )
        used = (
            self._mes_credits(active_only=False).bundle_id
            | self.env["mes.scan"].sudo().search([("bundle_id", "in", self.ids)]).bundle_id
        )
        if used:
            raise UserError(
                self.env._(
                    "%(bundles)s cannot be deleted: they have scans or credits. "
                    "Cancel them instead.",
                    bundles=", ".join(used.mapped("name")),
                )
            )

    @api.model
    def _mes_production_operations(self, production):
        """The operations of the MO's BoM that apply to its variant, in OB order."""
        product = production.product_id
        return production.bom_id.operation_ids.filtered(
            lambda op: not op._skip_operation_line(product)
        ).sorted(lambda op: (op.sequence, op.id))

    def _mes_operations(self):
        self.ensure_one()
        return self._mes_production_operations(self.production_id)

    def _mes_tickets(self):
        """One ticket per section, in the order of each section's first operation."""
        self.ensure_one()
        tickets = {}
        for number, operation in enumerate(self._mes_operations(), start=1):
            section = operation.mes_section_id
            key = section.id or 0
            if key not in tickets:
                tickets[key] = {
                    "section": section,
                    "title": section.name if section else self.product_tmpl_id.name,
                    "lines": [],
                }
            tickets[key]["lines"].append((number, operation))
        result = list(tickets.values())
        for index, ticket in enumerate(result, start=1):
            ticket["index"] = index
            ticket["count"] = len(result)
        return result

    def _mes_coupon(self, operation):
        self.ensure_one()
        return "M%d-%d" % (self.id, operation.id)

    @api.model
    def _mes_parse_coupon(self, code):
        if not isinstance(code, str):
            return None
        match = COUPON_RE.fullmatch(code.strip())
        if not match:
            return None
        return int(match.group(1)), int(match.group(2))

    def _mes_cancel(self, reason):
        if self.filtered(lambda bundle: bundle.state != "open"):
            raise UserError(self.env._("Only open bundles can be cancelled."))
        credited = self._mes_credits().bundle_id
        if credited and not self.env.context.get("mes_mo_cancel"):
            raise UserError(
                self.env._(
                    "%(bundles)s cannot be cancelled: they have credits. "
                    "Move or remove the credits first.",
                    bundles=", ".join(credited.mapped("name")),
                )
            )
        self.write({"state": "cancelled", "cancel_reason": reason})
        for bundle in credited:
            # Cancelled with its MO: the work was done, so its credits stay.
            bundle._message_log(body=self.env._("Cancelled with its MO; its credits stay."))

    def _mes_stays_on_done_mo(self):
        """Whether the bundle stays on its MO when the MO is done with a backorder:
        when its last operation has an active credit."""
        self.ensure_one()
        return self._mes_operations()[-1:] <= self._mes_credited_operations()

    def action_cancel(self):
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Cancel Bundles"),
            "res_model": "mes.bundle.cancel",
            "view_mode": "form",
            "target": "new",
            "context": {"default_bundle_ids": self.ids},
        }

    def _mes_lock(self):
        """Lock the bundles' rows, so that a coupon is judged by one transaction at a time."""
        if self.ids:
            self.env.cr.execute(
                SQL("SELECT id FROM mes_bundle WHERE id IN %s FOR UPDATE", tuple(self.ids))
            )

    def _mes_flag_unscanned(self):
        """Open an item for each operation without a credit, once the bundle should be complete."""
        self.ensure_one()
        operations = self._mes_operations()
        credited = self._mes_credited_operations()
        if not operations:
            return
        if self.production_id.state != "done" and not operations[-1:] <= credited:
            return
        today = self.env["mes.credit"]._mes_local_date(fields.Datetime.now(), self.company_id)
        for operation in operations - credited:
            self.env["mes.review"]._mes_open(
                {
                    "review_type": "unscanned",
                    "bundle_id": self.id,
                    "operation_id": operation.id,
                    "date": today,
                    "company_id": self.company_id.id,
                }
            )

    def action_credit_by_hand(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Credit by Hand"),
            "res_model": "mes.credit.change",
            "view_mode": "form",
            "target": "new",
            "context": {"default_action": "assign", "default_bundle_id": self.id},
        }

    def _mes_view(self, xmlid, extra_context=None):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(xmlid)
        action["domain"] = [("bundle_id", "=", self.id)]
        action["context"] = dict(extra_context or {})
        return action

    def action_view_credits(self):
        return self._mes_view("mes_capture.action_mes_credit")

    def action_view_scans(self):
        return self._mes_view("mes_capture.action_mes_scan")

    def action_view_reviews(self):
        return self._mes_view("mes_capture.action_mes_review", {"search_default_open": 1})

    def action_print_ticket(self):
        self._mes_check_printable()
        return self.env.ref("mes_capture.action_report_bundle_ticket").report_action(
            self, config=False
        )

    def _mes_check_printable(self):
        if self.filtered(lambda bundle: bundle.state == "cancelled"):
            raise UserError(self.env._("Tickets of cancelled bundles cannot be printed."))

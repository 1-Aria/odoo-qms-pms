# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools.sql import index_exists

# write_date is the writing transaction's start time: a sync that began before a run and committed after
# it is older than the run's watermark, so each run reads back this far.
UNSCANNED_LOOKBACK = datetime.timedelta(minutes=10)

REVIEW_TYPES = [
    ("conflict", "Conflict"),
    ("unknown_badge", "Unknown Badge"),
    ("unknown_coupon", "Unknown Ticket"),
    ("cancelled_bundle", "Cancelled Bundle"),
    ("clock", "Unverified Clock"),
    ("unscanned", "Unscanned"),
    ("repair_not_cleared", "Not Cleared for Repair"),
    ("error", "Error"),
]


class MesReview(models.Model):
    _name = "mes.review"
    _description = "MES Review Item"
    _order = "state, date desc, id desc"
    _check_company_auto = True

    review_type = fields.Selection(
        selection=REVIEW_TYPES, string="Type", required=True, readonly=True
    )
    scan_id = fields.Many2one(comodel_name="mes.scan", string="Scan", readonly=True, index=True)
    bundle_id = fields.Many2one(comodel_name="mes.bundle", readonly=True, index=True)
    operation_id = fields.Many2one(
        comodel_name="mrp.routing.workcenter", string="Operation", readonly=True
    )
    employee_id = fields.Many2one(comodel_name="hr.employee", string="Worker", readonly=True)
    terminal_id = fields.Many2one(related="scan_id.terminal_id")
    badge = fields.Char(related="scan_id.badge")
    coupon = fields.Char(related="scan_id.coupon")
    scan_time = fields.Datetime(related="scan_id.scan_time")
    credit_id = fields.Many2one(
        comodel_name="mes.credit", string="Current Credit", compute="_compute_credit_id"
    )
    date = fields.Date(required=True, readonly=True)
    state = fields.Selection(
        selection=[("open", "Open"), ("resolved", "Resolved"), ("dismissed", "Dismissed")],
        required=True,
        default="open",
        readonly=True,
    )
    resolved_by = fields.Many2one(comodel_name="res.users", readonly=True)
    resolved_at = fields.Datetime(readonly=True)
    note = fields.Char(readonly=True)
    company_id = fields.Many2one(
        comodel_name="res.company", required=True, readonly=True, index=True
    )

    def init(self):
        cr = self.env.cr
        if not index_exists(cr, "mes_review_scan_uniq"):
            cr.execute(
                "CREATE UNIQUE INDEX mes_review_scan_uniq "
                "ON mes_review (review_type, scan_id) WHERE scan_id IS NOT NULL"
            )
        if not index_exists(cr, "mes_review_unscanned_uniq"):
            cr.execute(
                "CREATE UNIQUE INDEX mes_review_unscanned_uniq "
                "ON mes_review (bundle_id, operation_id) WHERE review_type = 'unscanned'"
            )

    @api.depends("bundle_id", "operation_id")
    def _compute_credit_id(self):
        Credit = self.env["mes.credit"]
        for item in self:
            item.credit_id = (
                Credit.search(
                    [
                        ("bundle_id", "=", item.bundle_id.id),
                        ("operation_id", "=", item.operation_id.id),
                        ("kind", "=", "production"),
                    ],
                    limit=1,
                )
                if item.bundle_id and item.operation_id
                else False
            )

    @api.model
    def _mes_open(self, vals):
        """Open an item unless one exists for the same key; reopen it if the system resolved it."""
        Review = self.sudo()
        if vals.get("scan_id"):
            domain = [("review_type", "=", vals["review_type"]), ("scan_id", "=", vals["scan_id"])]
        else:
            domain = [
                ("review_type", "=", vals["review_type"]),
                ("bundle_id", "=", vals.get("bundle_id")),
                ("operation_id", "=", vals.get("operation_id")),
            ]
        item = Review.search(domain, limit=1)
        if item:
            if item.state == "resolved" and not item.resolved_by:
                item.write({"state": "open", "resolved_at": False, "note": False})
            return item
        return Review.create(vals)

    def _mes_resolve(self, note, by_user=True):
        self.filtered(lambda item: item.state == "open").write(
            {
                "state": "resolved",
                "resolved_by": self.env.uid if by_user else False,
                "resolved_at": fields.Datetime.now(),
                "note": note,
            }
        )

    @api.model
    def _mes_detect_unscanned(self):
        """Scheduled: flag operations left unscanned on bundles touched since the last run."""
        params = self.env["ir.config_parameter"].sudo()
        now = fields.Datetime.now()
        watermark = params.get_param("mes_capture.unscanned_watermark")
        since = fields.Datetime.to_datetime(watermark) - UNSCANNED_LOOKBACK if watermark else False
        Credit = self.env["mes.credit"].sudo().with_context(active_test=False)
        credit_domain = [("write_date", ">=", since)] if since else []
        bundles = Credit.search(credit_domain).bundle_id
        mo_domain = [("state", "=", "done")]
        if since:
            mo_domain.append(("date_finished", ">=", since))
        bundles |= self.env["mrp.production"].sudo().search(mo_domain).mes_bundle_ids
        for bundle in bundles.filtered(lambda bundle: bundle.state == "open"):
            bundle._mes_flag_unscanned()
        params.set_param("mes_capture.unscanned_watermark", fields.Datetime.to_string(now))

    def action_dismiss(self):
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Dismiss Review Items"),
            "res_model": "mes.review.dismiss",
            "view_mode": "form",
            "target": "new",
            "context": {"default_review_ids": self.ids},
        }

    def action_credit_by_hand(self):
        self.ensure_one()
        if not (self.bundle_id and self.operation_id):
            raise UserError(self.env._("This item names no bundle operation to credit."))
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Credit by Hand"),
            "res_model": "mes.credit.change",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_action": "repair" if self.review_type == "repair_not_cleared" else "assign",
                "default_bundle_id": self.bundle_id.id,
                "default_operation_id": self.operation_id.id,
                "default_employee_id": self.employee_id.id,
                "default_review_id": self.id,
            },
        }

    def action_give_credit(self):
        self.ensure_one()
        if not self.credit_id:
            raise UserError(self.env._("This operation has no credit to move."))
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Give Credit to This Worker"),
            "res_model": "mes.credit.change",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_action": "move",
                "default_credit_id": self.credit_id.id,
                "default_bundle_id": self.bundle_id.id,
                "default_employee_id": self.employee_id.id,
                "default_review_id": self.id,
            },
        }

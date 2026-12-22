# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import pytz

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools.sql import create_index, index_exists


class MesCredit(models.Model):
    _name = "mes.credit"
    _description = "MES Credit"
    _order = "date_start desc, id desc"
    _check_company_auto = True

    bundle_id = fields.Many2one(
        comodel_name="mes.bundle",
        required=True,
        readonly=True,
        index=True,
        ondelete="restrict",
        check_company=True,
    )
    operation_id = fields.Many2one(
        comodel_name="mrp.routing.workcenter",
        string="Operation",
        required=True,
        readonly=True,
        ondelete="restrict",
    )
    production_id = fields.Many2one(
        related="bundle_id.production_id", store=True, index=True
    )
    product_tmpl_id = fields.Many2one(
        string="Style", related="bundle_id.product_tmpl_id", store=True
    )
    line_id = fields.Many2one(comodel_name="mrp.workcenter", string="Line", readonly=True)
    qty = fields.Float(
        string="Quantity", digits="Product Unit of Measure", readonly=True
    )
    employee_id = fields.Many2one(
        comodel_name="hr.employee",
        string="Worker",
        required=True,
        readonly=True,
        index=True,
        ondelete="restrict",
    )
    source = fields.Selection(
        selection=[("scan", "Scan"), ("manual", "By Hand")], required=True, readonly=True
    )
    kind = fields.Selection(
        selection=[("production", "Production"), ("repair", "Repair")],
        required=True,
        default="production",
        readonly=True,
        index=True,
        help="A repair credit is for pieces cleared for repair (MES-26); its quantity is those pieces.",
    )
    fixed = fields.Boolean(
        string="Set by Supervisor",
        readonly=True,
        help="Set, moved or removed by a supervisor: scans no longer change the worker.",
    )
    removed = fields.Boolean(readonly=True, help="Removed by a supervisor; its scans cannot recreate it.")
    start_scan_id = fields.Many2one(comodel_name="mes.scan", string="Start Scan", readonly=True)
    finish_scan_id = fields.Many2one(comodel_name="mes.scan", string="Finish Scan", readonly=True)
    date_start = fields.Datetime(string="Started", required=True, readonly=True)
    date_finish = fields.Datetime(string="Finished", readonly=True)
    credit_date = fields.Date(required=True, readonly=True, index=True)
    set_by_id = fields.Many2one(comodel_name="res.users", string="Set By", readonly=True)
    set_at = fields.Datetime(string="Set On", readonly=True)
    note = fields.Char(string="Reason", readonly=True)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(related="bundle_id.company_id", store=True, index=True)

    def init(self):
        cr = self.env.cr
        # One active production credit per coupon; repair credits are not limited (step 2.2).
        if index_exists(cr, "mes_credit_active_uniq"):
            cr.execute("DROP INDEX mes_credit_active_uniq")
        if not index_exists(cr, "mes_credit_active_production_uniq"):
            cr.execute(
                "CREATE UNIQUE INDEX mes_credit_active_production_uniq "
                "ON mes_credit (bundle_id, operation_id) WHERE active AND kind = 'production'"
            )
        create_index(cr, "mes_credit_employee_date_index", self._table, ["employee_id", "date_start"])

    @api.depends("bundle_id", "operation_id", "employee_id")
    def _compute_display_name(self):
        for credit in self:
            credit.display_name = " · ".join(
                name
                for name in (
                    credit.bundle_id.name,
                    credit.operation_id.name,
                    credit.employee_id.name,
                )
                if name
            )

    @api.model
    def _mes_local_date(self, dt, company):
        """The date of a UTC datetime in the time zone of the company's working calendar."""
        if not dt:
            return False
        tz = pytz.timezone(company.resource_calendar_id.tz or "UTC")
        return pytz.utc.localize(dt).astimezone(tz).date()

    def _mes_change_refusal(self):
        """False, or the reason a change to the credit is refused. ie_base refuses closed periods."""
        return False

    def _mes_can_change(self):
        return not self._mes_change_refusal()

    # ------------------------------------------------------------------
    # Repairs (step 2.2, MES-26): IE answers these
    # ------------------------------------------------------------------

    @api.model
    def _mes_repair_clearance(self, bundle, operation, ignore):
        """The pieces of the coupon cleared for repair, not counting those the repair credits
        ``ignore`` hold. None here: ie_quality answers it."""
        return 0.0

    def _mes_repair_decided(self):
        """Whether a repair credit has a result, and so stands. Never here: ie_quality answers it."""
        return False

    @api.model
    def _mes_set_repair(self, bundle, operation, employee, note):
        """A repair credited by hand, for the pieces cleared for repair (R9)."""
        bundle = bundle.sudo()
        bundle._mes_lock()
        qty = self._mes_repair_clearance(bundle, operation, self.browse())
        if qty <= 0:
            raise UserError(
                self.env._(
                    "Nothing of %(operation)s on bundle %(bundle)s is cleared for repair.",
                    operation=operation.name,
                    bundle=bundle.name,
                )
            )
        now = fields.Datetime.now()
        return self.sudo().create(
            {
                "bundle_id": bundle.id,
                "operation_id": operation.id,
                "employee_id": employee.id,
                "line_id": bundle.line_id.id,
                "qty": qty,
                "kind": "repair",
                "source": "manual",
                "fixed": True,
                "date_start": now,
                "credit_date": self._mes_local_date(now, bundle.company_id),
                "set_by_id": self.env.uid,
                "set_at": now,
                "note": note,
            }
        )

    @api.model_create_multi
    def create(self, vals_list):
        credits = super().create(vals_list)
        credits.filtered("active")._mes_resolve_unscanned()
        return credits

    def write(self, vals):
        res = super().write(vals)
        if vals.get("active") or "employee_id" in vals:
            self.filtered("active")._mes_resolve_unscanned()
        return res

    def _mes_resolve_unscanned(self):
        if not self:
            return
        keys = {
            (credit.bundle_id.id, credit.operation_id.id)
            for credit in self
            if credit.kind == "production"
        }
        items = (
            self.env["mes.review"]
            .sudo()
            .search(
                [
                    ("review_type", "=", "unscanned"),
                    ("state", "=", "open"),
                    ("bundle_id", "in", self.bundle_id.ids),
                ]
            )
        )
        items.filtered(lambda item: (item.bundle_id.id, item.operation_id.id) in keys)._mes_resolve(
            self.env._("Credited"), by_user=False
        )

    def _mes_open_change(self, action):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Change Credit"),
            "res_model": "mes.credit.change",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_action": action,
                "default_credit_id": self.id,
                "default_bundle_id": self.bundle_id.id,
            },
        }

    def action_move(self):
        return self._mes_open_change("move")

    def action_remove(self):
        return self._mes_open_change("remove")

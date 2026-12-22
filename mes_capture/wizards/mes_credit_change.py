# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import UserError


class MesCreditChange(models.TransientModel):
    _name = "mes.credit.change"
    _description = "Change Credit"

    action = fields.Selection(
        selection=[
            ("assign", "Credit by Hand"),
            ("repair", "Credit a Repair"),
            ("move", "Move"),
            ("remove", "Remove"),
        ],
        required=True,
    )
    bundle_id = fields.Many2one(comodel_name="mes.bundle")
    allowed_operation_ids = fields.Many2many(
        comodel_name="mrp.routing.workcenter", compute="_compute_allowed_operation_ids"
    )
    operation_id = fields.Many2one(
        comodel_name="mrp.routing.workcenter",
        string="Operation",
        domain="[('id', 'in', allowed_operation_ids)]",
    )
    credit_id = fields.Many2one(comodel_name="mes.credit", string="Credit")
    company_id = fields.Many2one(comodel_name="res.company", compute="_compute_company_id")
    employee_id = fields.Many2one(
        comodel_name="hr.employee",
        string="Worker",
        domain="[('company_id', '=', company_id)]",
    )
    reason = fields.Char(required=True)
    review_id = fields.Many2one(comodel_name="mes.review", string="Review Item")

    @api.depends("bundle_id", "action")
    def _compute_allowed_operation_ids(self):
        for wizard in self:
            bundle = wizard.bundle_id.sudo()
            if not bundle:
                wizard.allowed_operation_ids = False
            elif wizard.action == "repair":
                wizard.allowed_operation_ids = bundle._mes_operations()
            else:
                wizard.allowed_operation_ids = bundle._mes_operations() - bundle._mes_credited_operations()

    @api.depends("bundle_id", "credit_id")
    def _compute_company_id(self):
        for wizard in self:
            wizard.company_id = (wizard.bundle_id or wizard.credit_id.bundle_id).company_id

    def action_confirm(self):
        self.ensure_one()
        _ = self.env._
        # The wizard works with elevated rights once the user is known to manage credits.
        self.env["mes.credit"].check_access("write")
        now = fields.Datetime.now()
        Credit = self.env["mes.credit"].sudo()
        trace = {"set_by_id": self.env.uid, "set_at": now, "note": self.reason}
        if self.action == "assign":
            bundle = self.bundle_id.sudo()
            if not (bundle and self.operation_id and self.employee_id):
                raise UserError(_("Choose the bundle, the operation and the worker."))
            if self.operation_id not in bundle._mes_operations():
                raise UserError(_("This operation is not one of the bundle's."))
            if self.operation_id in bundle._mes_credited_operations():
                raise UserError(_("This operation is already credited: move its credit instead."))
            credit = Credit.create(
                dict(
                    trace,
                    bundle_id=bundle.id,
                    operation_id=self.operation_id.id,
                    employee_id=self.employee_id.id,
                    line_id=bundle.line_id.id,
                    qty=bundle.qty,
                    source="manual",
                    fixed=True,
                    date_start=now,
                    credit_date=Credit._mes_local_date(now, bundle.company_id),
                )
            )
            old_name = "—"
            new_name = self.employee_id.name
        elif self.action == "repair":
            bundle = self.bundle_id.sudo()
            if not (bundle and self.operation_id and self.employee_id):
                raise UserError(_("Choose the bundle, the operation and the worker."))
            if self.operation_id not in bundle._mes_operations():
                raise UserError(_("This operation is not one of the bundle's."))
            credit = Credit._mes_set_repair(bundle, self.operation_id, self.employee_id, self.reason)
            old_name = "—"
            new_name = self.employee_id.name
        else:
            credit = self.credit_id.sudo()
            if not credit.active:
                raise UserError(_("Only active credits can be moved or removed."))
            refusal = credit._mes_change_refusal()
            if refusal:
                raise UserError(refusal)
            if credit.kind == "repair" and credit._mes_repair_decided():
                raise UserError(_("This repair has a result: return it to pending first."))
            old_name = credit.employee_id.name
            if self.action == "move":
                if not self.employee_id:
                    raise UserError(_("Choose the worker to give the credit to."))
                credit.write(dict(trace, employee_id=self.employee_id.id, fixed=True))
                new_name = self.employee_id.name
            else:
                credit.write(dict(trace, active=False, removed=True, fixed=True))
                new_name = "—"
            self.env["mes.scan"].sudo()._mes_judge(credit.bundle_id, credit.operation_id)
        bundle = credit.bundle_id
        # The supervisor has decided this coupon: its open conflicts are settled.
        self.env["mes.review"].sudo().search(
            [
                ("bundle_id", "=", bundle.id),
                ("operation_id", "=", credit.operation_id.id),
                ("review_type", "=", "conflict"),
                ("state", "=", "open"),
            ]
        )._mes_resolve(_("Decided by a supervisor"))
        self.review_id.sudo()._mes_resolve(self.reason)
        labels = dict(self._fields["action"]._description_selection(self.env))
        bundle._message_log(
            body=_(
                "%(action)s: %(operation)s, %(old)s → %(new)s, by %(user)s. Reason: %(reason)s",
                action=labels[self.action],
                operation=credit.operation_id.name,
                old=old_name,
                new=new_name,
                user=self.env.user.name,
                reason=self.reason,
            )
        )
        return {"type": "ir.actions.act_window_close"}

# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError

from ..models.ie_production_run import RAMP_CLASSES


class IeProductionRunOverride(models.TransientModel):
    _name = "ie.production.run.override"
    _description = "Override Run Ramp"

    run_id = fields.Many2one(comodel_name="ie.production.run", required=True, readonly=True)
    ramp_class = fields.Selection(
        selection=RAMP_CLASSES,
        required=True,
        compute="_compute_ramp_class",
        store=True,
        readonly=False,
        precompute=True,
    )
    reason = fields.Text(required=True)

    @api.depends("run_id")
    def _compute_ramp_class(self):
        for wizard in self:
            wizard.ramp_class = wizard.run_id.ramp_class or "R0"

    def action_confirm(self):
        self.ensure_one()
        _ = self.env._
        if not (self.env.su or self.env.user.has_group("ie_base.group_ie_engineer")):
            raise AccessError(_("Only IE engineers can override a run's ramp."))
        run = self.run_id.sudo()
        closed = self.env["ie.period"]._ie_closed_through(run.company_id)
        if closed and run.date_start <= closed:
            raise UserError(_("This run started in a closed period."))
        run.write(
            {
                "ramp_class": self.ramp_class,
                "class_source": "override",
                "override_reason": self.reason,
            }
        )
        run._ie_apply_curve()
        return {"type": "ir.actions.act_window_close"}

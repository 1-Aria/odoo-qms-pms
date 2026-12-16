# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError


class IeStart(models.TransientModel):
    _name = "ie.start"
    _description = "Start IE"

    company_id = fields.Many2one(
        comodel_name="res.company",
        required=True,
        readonly=True,
        default=lambda self: self.env.company,
    )
    started = fields.Boolean(compute="_compute_started")
    start_date = fields.Date(
        required=True,
        compute="_compute_start_date",
        store=True,
        readonly=False,
        precompute=True,
    )
    missing_codes = fields.Text(string="Parameters to Create", compute="_compute_missing_codes")

    @api.depends("company_id")
    def _compute_started(self):
        for wizard in self:
            wizard.started = bool(wizard.company_id.ie_start_date)

    @api.depends("company_id")
    def _compute_start_date(self):
        first_of_month = fields.Date.context_today(self).replace(day=1)
        for wizard in self:
            wizard.start_date = wizard.company_id.ie_start_date or first_of_month

    @api.depends("company_id")
    def _compute_missing_codes(self):
        Parameter = self.env["base.time.parameter"]
        for wizard in self:
            codes = Parameter._ie_missing_codes(wizard.company_id) if wizard.company_id else []
            wizard.missing_codes = "\n".join(codes) or self.env._("None.")

    def action_confirm(self):
        self.ensure_one()
        _ = self.env._
        if not (self.env.su or self.env.user.has_group("ie_base.group_ie_manager")):
            raise AccessError(_("Only IE managers can start IE."))
        company = self.company_id
        if not company.ie_start_date:
            if self.start_date.day != 1:
                raise UserError(_("The IE start date must be the first day of a month."))
            company.sudo().ie_start_date = self.start_date
        codes = self.env["base.time.parameter"]._ie_create_missing(company, company.ie_start_date)
        periods = self.env["ie.period"]._ie_ensure_periods(company)
        self.env["mes.credit"]._ie_book_waiting()
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "success",
                "message": _(
                    "IE started on %(date)s: %(periods)s periods and %(params)s parameters created.",
                    date=company.ie_start_date,
                    periods=len(periods),
                    params=len(codes),
                ),
                "next": {"type": "ir.actions.act_window_close"},
            },
        }

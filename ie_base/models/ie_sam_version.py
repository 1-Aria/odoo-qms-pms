# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import UserError


class IeSamVersion(models.Model):
    _name = "ie.sam.version"
    _description = "SAM Version"
    _order = "method_id, date_from desc"

    method_id = fields.Many2one(
        comodel_name="ie.method", required=True, ondelete="cascade", index=True
    )
    date_from = fields.Date(string="Effective From", required=True)
    sam = fields.Float(string="SAM", required=True, digits=(16, 4))
    reason = fields.Selection(
        selection=[
            ("initial", "Initial"),
            ("method_change", "Method or specification change"),
            ("standard_error", "Proven standard error"),
        ],
        required=True,
        default="initial",
    )
    note = fields.Text()

    _sql_constraints = [
        ("method_date_unique", "UNIQUE (method_id, date_from)", "A method has one version per date."),
        ("sam_positive", "CHECK (sam > 0)", "A SAM must be positive."),
    ]

    @api.depends("method_id", "date_from", "sam")
    def _compute_display_name(self):
        for version in self:
            version.display_name = f"{version.method_id.code} · {version.date_from} · {version.sam:g}"

    @api.model
    def _ie_check_open(self, dates):
        """Refuse a version dated in a closed IE period of any company that uses IE."""
        Period = self.env["ie.period"]
        for date in sorted({date for date in dates if date}):
            if Period._ie_closed_for_any(fields.Date.to_date(date)):
                raise UserError(
                    self.env._(
                        "SAM versions dated in a closed IE period cannot be created, changed or "
                        "deleted (%(date)s). Add a new version in the open period instead.",
                        date=date,
                    )
                )

    @api.model_create_multi
    def create(self, vals_list):
        self._ie_check_open([vals.get("date_from") for vals in vals_list])
        versions = super().create(vals_list)
        versions.method_id._ie_refresh_operation_times()
        versions.method_id._ie_flag_open_credits()
        return versions

    def write(self, vals):
        self._ie_check_open(self.mapped("date_from") + [vals.get("date_from")])
        methods = self.method_id
        res = super().write(vals)
        methods |= self.method_id
        methods._ie_refresh_operation_times()
        methods._ie_flag_open_credits()
        return res

    def unlink(self):
        self._ie_check_open(self.mapped("date_from"))
        methods = self.method_id
        res = super().unlink()
        methods = methods.exists()
        methods._ie_refresh_operation_times()
        methods._ie_flag_open_credits()
        return res

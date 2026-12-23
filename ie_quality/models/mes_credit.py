# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.tools import float_compare

from .ie_defect_attribution import CONFIRMED_STATES


class MesCredit(models.Model):
    _inherit = "mes.credit"

    ie_repair_ids = fields.One2many(
        comodel_name="ie.repair", inverse_name="credit_id", string="Repairs", readonly=True
    )
    # Not stored: read from the lines, with elevated rights for supervisors who do not read repairs
    ie_passed_qty = fields.Float(
        string="Passed Pieces",
        digits="Product Unit of Measure",
        compute="_compute_ie_passed_qty",
        help="Of a repair credit's pieces, those quality control passed: only they earn minutes.",
    )

    @api.depends("ie_repair_ids.qty", "ie_repair_ids.result")
    def _compute_ie_passed_qty(self):
        for credit in self:
            passed = credit.sudo().ie_repair_ids.filtered(lambda line: line.result == "pass")
            credit.ie_passed_qty = sum(passed.mapped("qty"))

    # ------------------------------------------------------------------
    # mes_capture's hooks (D16)
    # ------------------------------------------------------------------

    @api.model
    def _ie_repair_attributions(self, bundle, operation):
        """The coupon's defects that can take repairs: confirmed inspection, not closed."""
        return (
            self.env["ie.defect.attribution"]
            .sudo()
            .search(
                [
                    ("bundle_id", "=", bundle.id),
                    ("operation_id", "=", operation.id),
                    ("inspection_id.state", "in", list(CONFIRMED_STATES)),
                    ("disposition_id", "=", False),
                ],
                order="id",
            )
        )

    @api.model
    def _mes_repair_clearance(self, bundle, operation, ignore):
        """The coupon's open pieces, plus those the pending repair credits ``ignore`` hold."""
        attributions = self._ie_repair_attributions(bundle, operation)
        attributions._ie_touch()
        held = sum(
            repair.qty
            for repair in ignore.sudo().ie_repair_ids
            if repair.result == "pending" and repair.attribution_id in attributions
        )
        return sum(attributions.mapped("open_qty")) + held

    def _mes_repair_decided(self):
        return any(repair.result != "pending" for repair in self.sudo().ie_repair_ids)

    # ------------------------------------------------------------------
    # Lines and figures (D17, D18)
    # ------------------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        credits = super().create(vals_list)
        credits.filtered(lambda credit: credit.kind == "repair")._ie_repair_allocate()
        return credits

    def write(self, vals):
        res = super().write(vals)
        repairs = self.filtered(lambda credit: credit.kind == "repair")
        if repairs and "active" in vals and not vals["active"]:
            repairs.sudo().ie_repair_ids.filtered(lambda line: line.result == "pending")._ie_system().unlink()
        elif repairs and "qty" in vals:
            repairs.filtered(lambda credit: not credit._mes_repair_decided())._ie_repair_allocate()
        return res

    def _ie_repair_allocate(self):
        """Give a pending repair credit's pieces to its coupon's open defects, in id order."""
        Repair = self.env["ie.repair"]
        for credit in self.sudo():
            credit.ie_repair_ids._ie_system().unlink()
            self.env.flush_all()
            remaining = credit.qty
            for attribution in self._ie_repair_attributions(credit.bundle_id, credit.operation_id):
                take = min(attribution.open_qty, remaining)
                if float_compare(take, 0.0, precision_digits=4) <= 0:
                    continue
                Repair._ie_system().create(
                    {"credit_id": credit.id, "attribution_id": attribution.id, "qty": take}
                )
                remaining -= take
                if float_compare(remaining, 0.0, precision_digits=4) <= 0:
                    break
        self._ie_repair_refresh()

    def _ie_repair_refresh(self):
        """A repair credit's SAM from its operation, its earned minutes and booking from its passed
        lines (D18). The SAM is set at once: bundle time needs its standard minutes."""
        # A repair credit without lines has nothing to take its figures from.
        for credit in self.sudo().filtered(lambda credit: credit.kind == "repair" and credit.ie_repair_ids):
            method = credit.operation_id.ie_method_id
            version = method._ie_sam_at(credit.credit_date) if method else method.sam_version_ids
            passed = credit.ie_repair_ids.filtered(lambda line: line.result == "pass" and line.ie_date)
            latest = passed.sorted(lambda line: line.ie_date)[-1:]
            vals = {
                "ie_method_id": method.id,
                "ie_family_id": method.family_id.id,
                "ie_sam_version_id": version.id,
                "ie_sam": version.sam,
                "ie_em_gross": sum(passed.mapped("em")),
                "ie_date": latest.ie_date or False,
                "ie_period_id": latest.ie_period_id.id,
                "ie_to_enrich": False,
            }
            changed = {}
            for key, value in vals.items():
                current = credit[key]
                current = current.id if hasattr(current, "id") else current
                if isinstance(value, float):
                    if float_compare(current or 0.0, value, precision_digits=4):
                        changed[key] = value
                elif (current or False) != (value or False):
                    changed[key] = value
            if changed:
                credit.write(changed)

    # ------------------------------------------------------------------
    # ie_base's booking and enrichment, for repair credits (D18)
    # ------------------------------------------------------------------

    def _ie_book(self):
        repairs = self.filtered(lambda credit: credit.kind == "repair")
        super(MesCredit, self - repairs)._ie_book()
        repairs._ie_repair_refresh()

    def _ie_enrich(self, periods=None):
        credits = super()._ie_enrich(periods=periods)
        credits.filtered(lambda credit: credit.kind == "repair")._ie_repair_refresh()
        return credits

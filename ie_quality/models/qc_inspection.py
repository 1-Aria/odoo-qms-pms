# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare

from .ie_defect_attribution import (
    CONFIRMED_STATES,
    DERIVED_NOTHING,
    DETECTION_POINTS,
    FINAL_STATES,
    NO_DECISION,
)


class QcInspection(models.Model):
    _inherit = "qc.inspection"

    ie_detection_point = fields.Selection(
        selection=DETECTION_POINTS,
        string="Detection Point",
        help="Where the defects were found. Needed when defects are attributed.",
    )
    ie_attribution_ids = fields.One2many(
        comodel_name="ie.defect.attribution",
        inverse_name="inspection_id",
        string="Defect Attributions",
    )
    ie_repair_ids = fields.One2many(
        comodel_name="ie.repair", inverse_name="inspection_id", string="Repairs", readonly=True
    )

    def write(self, vals):
        if "state" in vals:
            self._ie_check_booked_open()
            self._ie_check_repairs(vals["state"])
        res = super().write(vals)
        if "state" in vals:
            self._ie_book_attributions()
        return res

    def action_confirm(self):
        self._ie_check_attributions()
        return super().action_confirm()

    # ------------------------------------------------------------------
    # Attributions
    # ------------------------------------------------------------------

    def _ie_bundle_domain(self):
        """The bundles this inspection can attribute defects to (D3)."""
        inspection = self.sudo()
        production = inspection.production_id._origin
        domain = []
        if inspection.company_id:
            domain.append(("company_id", "=", inspection.company_id._origin.id))
        if production:
            # Bundles move to the backorder when their MO is done (TD-63).
            group = production.procurement_group_id
            productions = production | group.mrp_production_ids
            domain.append(("production_id", "in", productions.ids))
        elif inspection.product_id:
            domain.append(("product_id", "=", inspection.product_id._origin.id))
        return domain

    def _ie_check_attributions(self):
        """What must hold when an inspection is confirmed (D4)."""
        _ = self.env._
        for inspection in self.sudo():
            attributions = inspection.ie_attribution_ids
            if not attributions:
                continue
            if inspection.qms_reinspection:
                raise UserError(
                    _(
                        "%(inspection)s is a re-inspection: its defects were deducted when they were "
                        "first found, so it carries no attributions.",
                        inspection=inspection.name,
                    )
                )
            if not inspection.ie_detection_point:
                raise UserError(
                    _("%(inspection)s: set the detection point.", inspection=inspection.name)
                )
            for line in attributions.inspection_line_id:
                if line.success:
                    raise UserError(
                        _("%(line)s passed: only failed lines carry attributions.", line=line.name)
                    )
                total = sum(line.ie_attribution_ids.mapped("qty"))
                if float_compare(total, line.qms_qty_failed, precision_digits=4) > 0:
                    raise UserError(
                        _(
                            "%(line)s: %(total)s pieces attributed, %(failed)s failed.",
                            line=line.name,
                            total=f"{total:g}",
                            failed=f"{line.qms_qty_failed:g}",
                        )
                    )
            attributions._ie_check_bundle_limit()

    def _ie_check_booked_open(self):
        """An inspection whose defects are booked in a closed period keeps its state (D5)."""
        periods = self.sudo().ie_attribution_ids.ie_period_id
        periods._ie_lock("share")
        for period in periods:
            if period.state in ("closing", "closed"):
                raise UserError(
                    self.env._(
                        "This inspection's defects are booked in closed IE period %(period)s.",
                        period=period.name,
                    )
                )

    def _ie_check_repairs(self, state):
        """An inspection with repairs only moves on to its final result (D11)."""
        inspections = self.sudo()
        # Touched first, so that a repair recorded at the same time is not missed.
        inspections.ie_attribution_ids._ie_touch()
        for inspection in inspections:
            if inspection.ie_attribution_ids.repair_ids and not (
                inspection.state == "waiting" and state in FINAL_STATES
            ):
                raise UserError(
                    self.env._("This inspection has repairs: delete them before correcting it.")
                )

    def _ie_book_attributions(self):
        """Book the attributions on the day the result became final; unbook them otherwise (D7).

        The repairs already decided are booked with them (D10). An inspection that is no longer
        confirmed loses its defects' usage decisions (D14)."""
        Period = self.env["ie.period"]
        Credit = self.env["mes.credit"]
        for inspection in self.sudo():
            final = inspection.state in FINAL_STATES and inspection.date_done
            for attribution in inspection.ie_attribution_ids:
                date, period = False, Period
                if final:
                    company = attribution.company_id
                    day = Credit._mes_local_date(inspection.date_done, company)
                    date, period = Period._ie_booking(day, company)
                vals = {"ie_date": date, "ie_period_id": period.id}
                if not period:
                    vals.update(DERIVED_NOTHING)
                if inspection.state not in CONFIRMED_STATES:
                    vals.update(NO_DECISION)
                attribution._ie_system_write(vals)
            repairs = inspection.ie_attribution_ids.repair_ids
            repairs.filtered(lambda repair: repair.result != "pending")._ie_book()


class QcInspectionLine(models.Model):
    _inherit = "qc.inspection.line"

    ie_attribution_ids = fields.One2many(
        comodel_name="ie.defect.attribution",
        inverse_name="inspection_line_id",
        string="Defect Attributions",
    )

    def unlink(self):
        # The database cascade would delete the attributions past their lock.
        self.sudo().ie_attribution_ids._ie_check_editable()
        return super().unlink()

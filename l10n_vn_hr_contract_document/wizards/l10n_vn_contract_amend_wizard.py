# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class L10nVnContractAmendWizard(models.TransientModel):
    """Open an amendment on an approved contract (D39)."""

    _name = "l10n_vn.contract.amend.wizard"
    _description = "Amend Contract"

    contract_id = fields.Many2one("hr.contract", required=True, ondelete="cascade")
    effective_date = fields.Date(required=True, default=fields.Date.context_today)
    reason = fields.Char(required=True)
    legal_basis = fields.Char(
        string="Legal Basis",
        help="A line printed among the annex's legal bases, as typed, e.g. Căn cứ Nghị định số 399/2026/NĐ-CP … ;",
    )

    def action_open_amendment(self):
        self.ensure_one()
        self.contract_id._l10n_vn_amend(self.effective_date, self.reason, self.legal_basis)
        return {"type": "ir.actions.act_window_close"}

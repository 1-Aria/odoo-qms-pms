# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    """The bank transfer template joins the payment lists' Export Excel action (D30).

    It is noupdate, so the data file does not reach it on an existing database.
    """
    env = api.Environment(cr, SUPERUSER_ID, {})
    template = env.ref("l10n_vn_payroll_payment.xlsx_bank_transfer", raise_if_not_found=False)
    if template and not template.export_action_id:
        template.export_action_id = env.ref("l10n_vn_payroll_payment.action_export_excel")

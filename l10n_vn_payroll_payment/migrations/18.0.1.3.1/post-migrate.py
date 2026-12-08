# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    """Delete the step 2 cell lines an upgrade recreated over the bank's form (D31).

    They were noupdate data: deleted by the bank form's script, they came back at the next upgrade,
    because noupdate only stops existing records from being overwritten. The data file no longer
    holds them.
    """
    env = api.Environment(cr, SUPERUSER_ID, {})
    for number in range(1, 15):
        line = env.ref(
            f"l10n_vn_payroll_payment.xlsx_bank_transfer_line_{number}", raise_if_not_found=False
        )
        if line:
            line.unlink()

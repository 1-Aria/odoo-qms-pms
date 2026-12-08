# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).


def migrate(cr, version):
    """The bank transfer template becomes ordinary data (D31).

    The module no longer holds a bank form. The template stays, with its file, cell lines and export
    action, but loses its XML id, so no upgrade or uninstall of this module touches it.
    """
    cr.execute(
        """
        DELETE FROM ir_model_data
         WHERE module = 'l10n_vn_payroll_payment'
           AND model = 'xlsx.template'
           AND name = 'xlsx_bank_transfer'
        """
    )

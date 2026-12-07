# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).


def migrate(cr, version):
    """Unpaid lines take their employee's bank account, cash lines included (D28)."""
    cr.execute(
        """
        UPDATE l10n_vn_payroll_payment_line line
           SET bank_account_id = employee.bank_account_id
          FROM hr_employee employee
         WHERE employee.id = line.employee_id
           AND line.state = 'to_pay'
           AND line.bank_account_id IS NULL
           AND employee.bank_account_id IS NOT NULL
        """
    )

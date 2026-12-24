# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).


def migrate(cr, version):
    """Step 7.1: the lock no longer has a company switch; its column goes (Odoo keeps removed columns)."""
    cr.execute("ALTER TABLE res_company DROP COLUMN IF EXISTS l10n_vn_contract_lock_all_lines")

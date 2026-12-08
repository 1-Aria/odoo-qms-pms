# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).


def migrate(cr, version):
    """Attendances corrected before the control keep their meaning: marked (D13, D17)."""
    cr.execute(
        """
        UPDATE hr_attendance
           SET changed_by_hand = TRUE
         WHERE COALESCE(correction_reason, '') != ''
        """
    )

# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).


def migrate(cr, version):
    """Step 4 (D22): repairs became lines of repair credits. The repairs recorded on the form before,
    on the test instance only, have no credit: they are deleted, with their chatter."""
    cr.execute("SELECT to_regclass('ie_repair')")
    if not cr.fetchone()[0]:
        return
    cr.execute("DELETE FROM mail_message WHERE model = 'ie.repair'")
    cr.execute("DELETE FROM mail_followers WHERE res_model = 'ie.repair'")
    cr.execute("DELETE FROM ie_repair")

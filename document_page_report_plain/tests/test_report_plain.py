# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests.common import TransactionCase, tagged

REPORT = "document_page.report_document_page"


# post_install: rendering loads the report asset bundle, which lists files of modules
# loaded after this one (website's snippet variables in web._assets_primary_variables);
# at install time they count as not installed and the bundle refuses them.
@tagged("post_install", "-at_install")
class TestReportPlain(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.page = cls.env["document.page"].create(
            {
                "name": "Plain print test page",
                "type": "content",
                "content": "<p>Body of the plain print test</p>",
            }
        )

    def test_paperformat(self):
        report = self.env.ref(REPORT)
        paperformat = self.env.ref(
            "document_page_report_plain.paperformat_document_page_plain"
        )
        self.assertEqual(report.paperformat_id, paperformat)
        self.assertEqual(report.paperformat_id.margin_top, 15)

    def test_render_without_letterhead(self):
        html, _kind = self.env["ir.actions.report"]._render_qweb_html(
            REPORT, self.page.ids
        )
        html = html.decode() if isinstance(html, bytes) else html
        # The module's footer and the page itself (positive control)
        self.assertIn("Plain print test page", html)
        self.assertIn("Body of the plain print test", html)
        self.assertIn('class="footer', html)
        self.assertIn("topage", html)
        # The page and footer carry the class that sets a font with Vietnamese letters
        self.assertIn("o_document_page_plain", html)
        # No company layout (web/views/report_templates.xml:306)
        self.assertNotIn("o_company_", html)

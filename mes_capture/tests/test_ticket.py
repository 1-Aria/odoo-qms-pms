# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime
import re

from psycopg2 import IntegrityError

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import MesCaptureCommon

IMAGE_RE = re.compile(r"data:image/png;base64,([A-Za-z0-9+/=]+)")


@tagged("post_install", "-at_install")
class TestTicket(MesCaptureCommon):
    def _bundle(self, product=None):
        return self._generate(self._mo(product=product), mode="list", qty_list="20")

    def _render(self, bundle):
        html, _format = self.env["ir.actions.report"]._render_qweb_html(
            "mes_capture.action_report_bundle_ticket", bundle.ids
        )
        return html.decode()

    def test_operations_follow_variant(self):
        bundle_s = self._bundle(self.variant_s)
        bundle_m = self._bundle(self.variant_m)
        self.assertEqual(bundle_s._mes_operations(), self.op_1 | self.op_2)
        self.assertEqual(bundle_m._mes_operations(), self.op_1 | self.op_2 | self.op_m)
        self.op_2.active = False
        self.assertEqual(bundle_s._mes_operations(), self.op_1)

    def test_coupon_round_trip(self):
        bundle = self._bundle()
        code = bundle._mes_coupon(self.op_1)
        self.assertEqual(code, "M%d-%d" % (bundle.id, self.op_1.id))
        Bundle = self.env["mes.bundle"]
        self.assertEqual(Bundle._mes_parse_coupon(code), (bundle.id, self.op_1.id))
        self.assertEqual(Bundle._mes_parse_coupon(f"  {code}\n"), (bundle.id, self.op_1.id))
        for bad in ("041123456789", "M12-x", "M12", "m12-3", "", None):
            self.assertIsNone(Bundle._mes_parse_coupon(bad), bad)

    def test_tickets_by_section(self):
        tickets = self._bundle(self.variant_s)._mes_tickets()
        self.assertEqual([t["title"] for t in tickets], ["Front", "Body"])
        self.assertEqual([(t["index"], t["count"]) for t in tickets], [(1, 2), (2, 2)])
        self.assertEqual(tickets[0]["lines"], [(1, self.op_1)])
        self.assertEqual(tickets[1]["lines"], [(2, self.op_2)])
        tickets = self._bundle(self.variant_m)._mes_tickets()
        self.assertEqual([t["title"] for t in tickets], ["Front", "Body", "MES Style"])
        self.assertFalse(tickets[2]["section"])
        self.assertEqual(tickets[2]["lines"], [(3, self.op_m)])

    def test_ticket_order_follows_first_operation(self):
        self.op_1.mes_section_id = self.sec_body
        self.op_2.mes_section_id = self.sec_front
        tickets = self._bundle(self.variant_s)._mes_tickets()
        self.assertEqual(tickets[0]["title"], "Body")
        self.assertEqual(tickets[0]["lines"], [(1, self.op_1)])

    def test_render_ticket(self):
        bundle = self._bundle(self.variant_s)
        html = self._render(bundle)
        for text in ("Placket attach", "Shoulder join", "Front", "Body", "1 / 2", "2 / 2", bundle.name):
            self.assertIn(text, html)
        self.assertEqual(len(IMAGE_RE.findall(html)), 2)
        self.assertTrue(bundle.printed_at)

    def test_render_qr(self):
        bundle = self._bundle(self.variant_s)
        code128_images = set(IMAGE_RE.findall(self._render(bundle)))
        self.company.mes_coupon_symbology = "QR"
        qr_images = set(IMAGE_RE.findall(self._render(bundle)))
        self.assertEqual(len(qr_images), 2)
        self.assertFalse(code128_images & qr_images)

    def test_reprint_keeps_first_print(self):
        bundle = self._bundle()
        self._render(bundle)
        first = fields.Datetime.now() - datetime.timedelta(days=1)
        bundle.printed_at = first
        self._render(bundle)
        self.assertEqual(bundle.printed_at, first)

    def test_cancelled_not_printed(self):
        bundle = self._bundle()
        bundle._mes_cancel("Recut")
        with self.assertRaises(UserError):
            bundle.action_print_ticket()

    def test_section_code_unique(self):
        with mute_logger("odoo.sql_db"), self.assertRaises(IntegrityError), self.env.cr.savepoint():
            self.env["mes.section"].create({"code": self.sec_front.code, "name": "Front again"})
            self.env.flush_all()

# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import re

from lxml import etree

from odoo.tests import TransactionCase
from odoo.tools import file_open

from odoo.addons.mes_terminal.controllers import main

TEXT_KEYS = (
    "scan_badge", "scan_coupon", "unknown_badge", "started", "finished", "already",
    "unknown_ticket", "taken", "badge_first", "undone", "nothing_to_undo", "undo_button",
    "not_set_up", "set_up", "wrong_server", "refused", "invalid", "online", "offline",
    "unsent", "last_sync", "old_unsent", "repair_button", "repair_armed", "repair_cancelled",
    "repair_started", "repair_finished",
)


class TestAssets(TransactionCase):
    def test_every_asset_exists(self):
        for name, (_filename, mimetype) in main.ASSETS.items():
            content, served_type = main.read_asset(name)
            self.assertTrue(content.strip(), name)
            self.assertEqual(served_type, mimetype)
        for name in ("unknown", "../__manifest__", "terminal.html"):
            self.assertIsNone(main.read_asset(name), name)

    def test_shell(self):
        html = main.shell()
        version = main.app_version()
        self.assertIn(f'data-version="{version}"', html)
        self.assertIn(f"/mes/asset/style?v={version}", html)
        scripts = re.findall(r'<script src="/mes/asset/(\w+)\?v=[^"]+"></script>', html)
        self.assertEqual(tuple(scripts), main.SCRIPTS)
        self.assertEqual(html.count("<script"), len(main.SCRIPTS))

    def test_service_worker(self):
        worker = main.service_worker()
        version = main.app_version()
        self.assertIn(f'const VERSION = "{version}";', worker)
        for name in ("style", *main.SCRIPTS):
            self.assertIn(f'"{name}"', worker)
        self.assertIn('url.pathname.startsWith("/mes/api/")', worker)

    def test_coupon_pattern_matches_capture(self):
        scanner = main.read_asset("scanner")[0]
        literal = re.search(r"const COUPON_RE = /(.+)/i;", scanner).group(1)
        pattern = re.compile(literal, re.IGNORECASE)
        parse = self.env["mes.bundle"]._mes_parse_coupon
        for code in ("M12-3", "m12-3", "M12", "M12-x", "041123456789", "M1234567890-1"):
            # The app upper-cases a coupon before sending it.
            self.assertEqual(
                bool(pattern.fullmatch(code)), parse(code.upper()) is not None, code
            )

    def test_texts_complete(self):
        texts = main.read_asset("texts")[0]
        for key in TEXT_KEYS:
            self.assertRegex(texts, rf"\b{key}: \"", key)

    def test_repair_code(self):
        scanner = main.read_asset("scanner")[0]
        self.assertIn('const REPAIR_CODE = "MES-REPAIR";', scanner)
        self.assertIn('kind: "repair"', scanner)
        self.assertIn('repair ? "repair" : "scan"', main.read_asset("app")[0])

    def test_repair_button(self):
        page = etree.HTML(main.shell())
        self.assertEqual(page.xpath("//div[@class='keys']/button/@id"), ["repair", "undo"])

    def test_command_card(self):
        with file_open("mes_terminal/report/mes_terminal_command_card_templates.xml") as file:
            template = file.read()
        self.assertIn("'MES-UNDO'", template)
        self.assertIn("'MES-REPAIR'", template)

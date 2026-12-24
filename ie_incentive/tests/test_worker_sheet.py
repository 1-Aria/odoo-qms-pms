# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import tagged
from odoo.tools import html2plaintext

from .common import D, IeIncentiveCommon

OCT = D(2026, 10, 1)
REPORT = "ie_incentive.report_ie_worker_sheet"


# post_install: rendering loads the report assets, which list files of modules loaded later.
@tagged("post_install", "-at_install")
class TestWorkerSheet(IeIncentiveCommon):
    def _sheet(self, records, user=None):
        """The sheet's text, on one line, as an IE user prints it."""
        reports = self._as(user or self.ie_user)["ir.actions.report"]
        html, _kind = reports._render_qweb_html(REPORT, records.ids)
        return " ".join(html2plaintext(html.decode()).replace("*", "").split())

    def _number(self, value, digits=2):
        lang = self.env["res.lang"]._lang_get("vi_VN")
        return lang.format(f"%.{digits}f", value, grouping=True)

    def _example(self):
        """TC-INC-01."""
        a = self.worker_a
        self._prove(a, self.fam_seam)
        self._month_day(
            a, OCT, 12480, {self.fam_seam: 7200, self.fam_hem: 1800}, {"OS-03": 300, "OS-01": 150}, dd=40
        )
        return self._figures(a, OCT, "G2")

    def test_sheet_figures(self):
        record = self._example()
        a = self.worker_a
        a.department_id = self.env["hr.department"].create(
            {"name": "IE Test Sewing", "company_id": self.company.id}
        )
        text = self._sheet(record)
        for part in ("THÁNG 10/2026", a.name, "G2", "IE Test Sewing", self.line_1.name):
            self.assertIn(part, text)
        for value in (12480, 300, 150, 12030, 9000, 40, 360, 9320, 8421, 899):
            self.assertIn(self._number(value), text)
        self.assertIn(f"{self._number(70, 1)}%", text)
        # the families: hemming not proven, with its support
        values = record._ie_sheet_values()
        self.assertEqual(
            {family["name"]: (family["state"], family["leeway"]) for family in values["families"]},
            {"Seam join": ("proven", 0), "Hemming": ("not_yet", 360)},
        )
        self.assertNotIn("Còn thiếu", text)
        self.assertNotIn("được giảm trong những ngày", text)

    def test_sheet_notes(self):
        record = self._example()
        text = self._sheet(record)
        self.assertIn("Số liệu tạm tính đến hết ngày 01/10/2026", text)
        self.assertIn("Giai đoạn chạy thử", text)
        self.assertNotIn("kiểm tra lại chấm công", text)
        # output above paid time, while it can still be corrected
        record.em_unpaid = 24
        self.assertIn("kiểm tra lại chấm công", self._sheet(record))
        # closed, in live mode: no note left
        period = self._period(OCT)
        period.sudo().write({"state": "closed", "mode": "live"})
        text = self._sheet(record)
        self.assertIn("Phiếu này không phải là phiếu lương", text)
        for note in ("Số liệu tạm tính", "Giai đoạn chạy thử", "kiểm tra lại chấm công"):
            self.assertNotIn(note, text)

    def test_sheet_batch(self):
        # one sheet per worker; below the threshold, on a ramp day, and without any work
        b, y = self.worker_b, self.worker_y
        first = self._example()
        day = self._month_day(b, OCT, 480, {self.fam_button: 100}, theta=35.0)
        day.ramp_day = True
        records = first | self._figures(b, OCT) | self._figures(y, OCT)
        text = self._sheet(records)
        self.assertEqual(text.count("PHIẾU KẾT QUẢ NĂNG SUẤT"), 3)
        for worker in (self.worker_a, b, y):
            self.assertIn(worker.name, text)
        self.assertEqual(text.count("Còn thiếu để đạt mức"), 1)
        self.assertIn(self._number(68), text)
        self.assertEqual(text.count("được giảm trong những ngày"), 1)
        self.assertIn("Không xét", text)

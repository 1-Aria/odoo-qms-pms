# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import tagged

from .common import D, ContractDocumentCase

REPORT = "l10n_vn_hr_contract_document.action_report_contract"
ANNEX_REPORT = "l10n_vn_hr_contract_document.action_report_contract_annex"


@tagged("post_install", "-at_install")
class TestDocumentTrialForms(ContractDocumentCase):
    """Step 5: the probation (form 05) and apprenticeship (form 06) contracts (D71-D80)."""

    def _html(self, report, records):
        html, _kind = self.env["ir.actions.report"]._render_qweb_html(report, records.ids)
        return html.decode()

    def _probation(self, **values):
        return self._doc_contract(
            "probation",
            **dict({"date_end": D(2026, 12, 1), "l10n_vn_probation_job": "college"}, **values),
        )

    def _apprenticeship(self, **values):
        """2 November 2026 to 31 January 2027, base salary, training allowance and PROD."""
        contract = self._doc_contract("training", **dict({"date_end": D(2027, 1, 31)}, **values))
        self.env["l10n_vn.payroll.contract.line"].create(
            {
                "contract_id": contract.id,
                "component_id": self.train.id,
                "amount": 800000,
                "date_from": D(2026, 11, 2),
            }
        )
        return contract

    def test_probation_form(self):
        html = self._html(REPORT, self._probation())
        for text in (
            "HỢP ĐỒNG THỬ VIỆC",
            "BÊN B: NGƯỜI THỬ VIỆC",
            "BÊN B — NGƯỜI THỬ VIỆC",
            "Điều 1. Công việc và địa điểm làm việc",
            "Chức danh công việc thử việc: Test Sewer",
            "Điều 2. Thời gian thử việc",
            "Điều 3. Tiền lương thử việc",
            "bằng 85% mức lương tại khoản 1 Điều này, tức 3.825.000 đồng/tháng",
            f"{self.prod.name} tại điểm a khoản 4 Điều này được tính theo cùng tỷ lệ",
            "theo Điều 48 Bộ luật Lao động",
            "Điều 4. Thời giờ làm việc, thời giờ nghỉ ngơi",
            "Nghỉ hằng tuần:",
            "Điều 5. Trang bị bảo hộ lao động; an toàn, vệ sinh lao động",
            "Điều 6. Quyền và nghĩa vụ của hai bên",
            "Điều 7. Kết thúc thời gian thử việc",
            "Điều 8. Điều khoản thi hành",
        ):
            self.assertIn(text, html)
        # forms 05 and 06 have no annual-leave clause
        self.assertNotIn("Nghỉ hằng năm", html)

    def test_probation_numbering(self):
        wording = self.env["l10n_vn.contract.wording"].create({"company_id": self.company.id})
        self.env["l10n_vn.contract.article"].create(
            {
                "wording_id": wording.id,
                "kind": "probation",
                "title": "Nội quy thử việc",
                "body": "<p>Nội dung.</p>",
            }
        )
        html = self._html(REPORT, self._probation())
        self.assertIn("Điều 8. Nội quy thử việc", html)
        self.assertIn("Điều 9. Điều khoản thi hành", html)

    def test_apprenticeship_form(self):
        html = self._html(REPORT, self._apprenticeship())
        for text in (
            "HỢP ĐỒNG TẬP NGHỀ",
            "BÊN B — NGƯỜI TẬP NGHỀ",
            "Thời hạn tập nghề: 91 ngày",
            "Bên A không thu học phí",
            "4.500.000 đồng/tháng",
            "tính theo số ngày hưởng lương thực tế trong tháng",
            "800.000 đồng/tháng",
            "tính theo số ngày tập nghề thực tế trong tháng",
            "c) Tiền thưởng: theo Quy chế thưởng của Công ty.",
            f"d) {self.prod.name}: theo Quy chế trả lương của Công ty.",
            "tính trên các khoản tại điểm a và điểm b khoản 1 Điều này",
            "Điều 7. Đánh giá tay nghề và kết thúc tập nghề",
            "Điều 8. Điều khoản thi hành",
        ):
            self.assertIn(text, html)
        self.assertNotIn("hoàn trả chi phí", html)

    def test_apprenticeship_instructor(self):
        contract = self._apprenticeship()
        self.assertIn(
            "dưới sự hướng dẫn của người được Bên A phân công", self._html(REPORT, contract)
        )
        instructor = self._new_employee("Test Instructor", job_id=self.job.id)
        contract.l10n_vn_instructor_id = instructor
        self.assertIn(
            "dưới sự hướng dẫn trực tiếp của Ông/Bà Test Instructor, Test Sewer",
            self._html(REPORT, contract),
        )

    def test_apprenticeship_number(self):
        contract = self._apprenticeship()
        contract.action_l10n_vn_approve()
        self.assertEqual(contract.l10n_vn_number, "0001/2026/HĐTN-TC")

    def test_annex_instructor(self):
        contract = self._apprenticeship()
        contract.action_l10n_vn_approve()
        version = contract._l10n_vn_amend(D(2026, 12, 15), "Đổi người hướng dẫn")
        contract.l10n_vn_instructor_id = self._new_employee("New Instructor")
        contract.action_l10n_vn_approve_amendment()
        self.assertEqual(
            [(change["group"], change["number"]) for change in version.terms["changes"]],
            [("training", 2)],
        )
        annex = self._html(ANNEX_REPORT, version)
        self.assertIn("PHỤ LỤC HỢP ĐỒNG TẬP NGHỀ", annex)
        self.assertIn("Sửa đổi Điều 2 (Nội dung và tổ chức tập nghề)", annex)
        self.assertIn("New Instructor", annex)

    def test_trial_wording(self):
        self.env["l10n_vn.contract.wording"].create(
            {
                "company_id": self.company.id,
                "probation_rights": "<p>1. Quyền riêng khi thử việc.</p>",
                "training_rights": "<p>1. Quyền riêng khi tập nghề.</p>",
            }
        )
        self.assertIn("Quyền riêng khi thử việc.", self._html(REPORT, self._probation()))
        employee = self._new_employee("Apprentice")
        self.assertIn(
            "Quyền riêng khi tập nghề.",
            self._html(REPORT, self._apprenticeship(employee_id=employee.id)),
        )

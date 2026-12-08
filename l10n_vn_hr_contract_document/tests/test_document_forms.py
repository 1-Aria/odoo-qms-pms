# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged

from .common import D, ContractDocumentCase

REPORT = "l10n_vn_hr_contract_document.action_report_contract"
ANNEX_REPORT = "l10n_vn_hr_contract_document.action_report_contract_annex"
EFFECTIVE = D(2027, 1, 1)


def _line(day, start, end, period):
    return Command.create(
        {
            "name": f"{day} {period}",
            "dayofweek": str(day),
            "hour_from": start,
            "hour_to": end,
            "day_period": period,
        }
    )


@tagged("post_install", "-at_install")
class TestDocumentForms(ContractDocumentCase):
    """Step 4: the new labour forms 01/02 (D55-D70)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Calendar = cls.env["resource.calendar"]
        cls.day_calendar = Calendar.create(
            {
                "name": "Form Day 7:30",
                "company_id": cls.company.id,
                "tz": "Asia/Ho_Chi_Minh",
                "attendance_ids": [
                    item
                    for day in range(6)
                    for item in (
                        _line(day, 7.5, 11.5, "morning"),
                        _line(day, 11.5, 13.0, "lunch"),
                        _line(day, 13.0, 17.0, "afternoon"),
                    )
                ],
            }
        )
        cls.shift_calendar = Calendar.create(
            {
                "name": "Form Two Shifts",
                "company_id": cls.company.id,
                "tz": "Asia/Ho_Chi_Minh",
                "attendance_ids": [
                    item
                    for day in range(6)
                    for item in (
                        _line(day, 6.0, 14.0, "morning"),
                        _line(day, 14.0, 22.0, "afternoon"),
                    )
                ],
            }
        )

    def _html(self, report, records):
        html, _kind = self.env["ir.actions.report"]._render_qweb_html(report, records.ids)
        return html.decode()

    def _fixed(self, **values):
        """A 12-month labour contract from 2026-11-02 on the 07:30 calendar."""
        return self._doc_contract(
            "labour",
            **dict({"date_end": D(2027, 11, 1), "resource_calendar_id": self.day_calendar.id}, **values),
        )

    def test_header_and_signatures(self):
        html = self._html(REPORT, self._fixed())
        for text in (
            "Người giao kết hợp đồng:",
            "Căn cứ Nghị định số 145/2020/NĐ-CP",
            "Căn cứ Thông tư số 10/2020/TT-BLĐTBXH",
            "Số thẻ Căn cước/Căn cước công dân:",
            "Nơi ở hiện tại:",
            "BÊN B — NGƯỜI LAO ĐỘNG",
            "BÊN A — NGƯỜI SỬ DỤNG LAO ĐỘNG",
            "GIÁM ĐỐC",
        ):
            self.assertIn(text, html)
        # without a current address, the permanent one prints there too (D56)
        self.assertEqual(html.count("Ấp 1, xã Test, An Giang"), 2)

    def test_fixed_term_number(self):
        employee = self._new_employee("Fixed Term Worker")

        def contract(start, end, kind="labour", state="close"):
            return self._doc_contract(
                kind,
                employee_id=employee.id,
                date_start=start,
                date_end=end,
                state=state,
                l10n_vn_line_ids=[],
            )

        # an old type without a form does not count (D58)
        contract(D(2023, 11, 2), D(2024, 11, 1), kind="none")
        current = contract(D(2026, 11, 2), D(2027, 11, 1), state="draft")
        self.assertEqual(current._l10n_vn_document_terms()["term"]["fixed_term_number"], 1)
        contract(D(2025, 11, 2), D(2026, 11, 1))
        self.assertEqual(current._l10n_vn_document_terms()["term"]["fixed_term_number"], 2)
        self.assertIn("giao kết lần thứ 2", self._html(REPORT, current))
        contract(D(2024, 11, 2), D(2025, 11, 1))
        self.assertEqual(current._l10n_vn_document_terms()["term"]["fixed_term_number"], 3)
        self.assertIn("Art. 20.2c", "\n".join(current._l10n_vn_approval_problems()))

    def test_previous_contract(self):
        first = self._fixed()
        first.action_l10n_vn_approve()
        new = first._l10n_vn_next_contract(D(2027, 11, 2), self.types["labour"])
        self.assertEqual(new.l10n_vn_previous_contract_id, first)
        self.assertEqual(new.resource_calendar_id, self.day_calendar)
        html = self._html(REPORT, new)
        self.assertIn("Hợp đồng lao động không xác định thời hạn.", html)
        self.assertIn(
            "giao kết tiếp theo Hợp đồng lao động số 0001/2026/HĐLĐ-TC hết hạn ngày 01/11/2027",
            html,
        )

    def test_notice(self):
        self.assertEqual(
            self._fixed(date_end=D(2027, 5, 1))._l10n_vn_document_terms()["term"]["notice"],
            "03 ngày làm việc",
        )
        employee = self._new_employee("Notice Worker")
        self.assertEqual(
            self._fixed(employee_id=employee.id)._l10n_vn_document_terms()["term"]["notice"],
            "30 ngày",
        )
        employee = self._new_employee("Indefinite Worker")
        indefinite = self._doc_contract("labour", employee_id=employee.id)
        self.assertEqual(indefinite._l10n_vn_document_terms()["term"]["notice"], "45 ngày")
        self.assertIn("ít nhất 45 ngày", self._html(REPORT, indefinite))

    def test_department_root(self):
        Department = self.env["hr.department"]
        root = Department.create({"name": "Form Production", "company_id": self.company.id})
        shirt = Department.create(
            {"name": "Shirt Line", "parent_id": root.id, "company_id": self.company.id}
        )
        pants = Department.create(
            {"name": "Pants Line", "parent_id": root.id, "company_id": self.company.id}
        )
        employee = self._new_employee("Line Worker")
        employee.department_id = shirt
        contract = self._fixed(employee_id=employee.id, department_id=shirt.id)
        terms = contract._l10n_vn_document_terms()
        self.assertEqual(terms["department"], "Form Production")
        self.assertIn("; bộ phận: Form Production.", self._html(REPORT, contract))
        contract.department_id = pants
        self.assertEqual(contract._l10n_vn_document_terms()["department"], terms["department"])

    def test_variable_and_piece_pay(self):
        contract = self._fixed()
        html = self._html(REPORT, contract)
        self.assertIn(f"a) {self.prod.name}: theo Quy chế trả lương của Công ty.", html)
        self.prod.l10n_vn_contract_text = "xác định hằng tháng theo bậc năng suất."
        contract.l10n_vn_piece_pay = True
        html = self._html(REPORT, contract)
        self.assertIn(f"a) {self.prod.name}: xác định hằng tháng theo bậc năng suất.", html)
        self.assertIn("b) Lương sản phẩm:", html)
        self.assertIn("kết quả thực hiện công việc và theo sản phẩm;", html)
        self.assertIn("thực tế được hưởng trong tháng tại điểm a khoản 3", html)

    def test_schedule_day(self):
        schedule, rest = self._fixed()._l10n_vn_schedule_text(D(2026, 11, 2))
        self.assertEqual(
            schedule,
            "Từ thứ Hai đến thứ Bảy; sáng từ 07 giờ 30 đến 11 giờ 30, chiều từ 13 giờ 00 đến "
            "17 giờ 00 (08 giờ/ngày, 48 giờ/tuần); nghỉ giữa giờ từ 11 giờ 30 đến 13 giờ 00, "
            "không tính vào thời giờ làm việc",
        )
        self.assertEqual(rest, "Chủ nhật")

    def test_schedule_shifts(self):
        contract = self._fixed(resource_calendar_id=self.shift_calendar.id)
        schedule, rest = contract._l10n_vn_schedule_text(D(2026, 11, 2))
        self.assertEqual(
            schedule,
            "Từ thứ Hai đến thứ Bảy; làm việc theo ca: ca 1 từ 06 giờ 00 đến 14 giờ 00, ca 2 "
            "từ 14 giờ 00 đến 22 giờ 00, theo phân ca của Công ty (08 giờ/ca, 48 giờ/tuần)",
        )
        self.assertEqual(rest, "Chủ nhật")

    def test_insurance(self):
        contract = self._fixed()
        insurance = contract._l10n_vn_document_terms()["insurance"]
        self.assertEqual(insurance["si_base_text"], "4.500.000")
        self.assertEqual(
            [insurance[key] for key in ("er_si", "er_hi", "er_ui", "ee_si", "ee_hi", "ee_ui")],
            ["17,5", "3", "1", "8", "1,5", "1"],
        )
        html = self._html(REPORT, contract)
        self.assertIn("Tiền lương làm căn cứ đóng: 4.500.000 đồng/tháng", html)
        self.assertIn("bảo hiểm xã hội 17,5%", html)
        self.assertIn("Tại thời điểm giao kết hợp đồng:", html)

    def test_numbering(self):
        wording = self.env["l10n_vn.contract.wording"].create(
            {
                "company_id": self.company.id,
                "article_ids": [
                    Command.create(
                        {"kind": "labour", "title": "Bảo mật thông tin", "body": "<p>Bí mật.</p>"}
                    )
                ],
            }
        )
        self.assertTrue(wording.article_ids)
        html = self._html(REPORT, self._fixed())
        for text in (
            "Điều 12. Bảo mật thông tin",
            "Điều 13. Chấm dứt hợp đồng lao động",
            "Điều 14. Thỏa thuận khác",
            "Điều 15. Giải quyết tranh chấp và điều khoản thi hành",
        ):
            self.assertIn(text, html)
        self.assertIn("Không.", html)

    def test_annex_base_salary(self):
        parameter = self._parameter("vn.test.form_base", [(D(2026, 1, 1), "4500000")])
        base = self._component(
            "FBASE",
            amount_source="parameter",
            amount_parameter="vn.test.form_base",
            in_si_base=True,
        )
        contract = self._fixed(
            l10n_vn_line_ids=[
                Command.create({"component_id": base.id, "date_from": D(2026, 11, 2)})
            ]
        )
        contract.action_l10n_vn_approve()
        parameter.version_ids = [Command.create({"date_from": EFFECTIVE, "value": "5000000"})]
        wizard = self.env["l10n_vn.contract.annex.batch.wizard"].create(
            {"date": EFFECTIVE, "contract_ids": [Command.set(contract.ids)]}
        )
        wizard.action_find_changes()
        self.assertIn("salary", wizard.line_ids.groups)
        self.assertIn("insurance", wizard.line_ids.groups)

    def test_annex_schedule(self):
        contract = self._fixed()
        contract.action_l10n_vn_approve()
        # the calendar is locked once approved (D65)
        with self.assertRaises(ValidationError):
            contract.resource_calendar_id = self.shift_calendar
        version = contract._l10n_vn_amend(EFFECTIVE, "Điều chỉnh thời giờ làm việc")
        contract.resource_calendar_id = self.shift_calendar
        contract.action_l10n_vn_approve_amendment()
        self.assertEqual(
            [(change["group"], change["number"]) for change in version.terms["changes"]],
            [("hours", 6)],
        )
        annex = self._html(ANNEX_REPORT, version)
        self.assertIn("Sửa đổi Điều 6 (Thời giờ làm việc, thời giờ nghỉ ngơi)", annex)
        self.assertIn("làm việc theo ca", annex)

    def test_wording_bonus(self):
        self.env["l10n_vn.contract.wording"].create(
            {"company_id": self.company.id, "bonus": "<p>1. Thưởng thử nghiệm của Công ty.</p>"}
        )
        self.assertIn("1. Thưởng thử nghiệm của Công ty.", self._html(REPORT, self._fixed()))
        with self.assertRaises(UserError):
            self._doc_contract("none").action_l10n_vn_print()

    # step 6 (D81, D82)
    DECREE = (
        "Căn cứ Nghị định số 399/2026/NĐ-CP của Chính phủ quy định mức lương tối thiểu đối với "
        "người lao động làm việc theo hợp đồng lao động;"
    )

    def test_annex_legal_basis_batch(self):
        parameter = self._parameter("vn.test.basis_base", [(D(2026, 1, 1), "4500000")])
        base = self._component(
            "BBASE",
            amount_source="parameter",
            amount_parameter="vn.test.basis_base",
            in_si_base=True,
        )
        contract = self._fixed(
            l10n_vn_line_ids=[
                Command.create({"component_id": base.id, "date_from": D(2026, 11, 2)})
            ]
        )
        contract.action_l10n_vn_approve()
        parameter.version_ids = [Command.create({"date_from": EFFECTIVE, "value": "4600000"})]
        wizard = self.env["l10n_vn.contract.annex.batch.wizard"].create(
            {
                "date": EFFECTIVE,
                "reason": "Điều chỉnh tiền lương theo mức lương tối thiểu vùng",
                "legal_basis": self.DECREE,
                "contract_ids": [Command.set(contract.ids)],
            }
        )
        wizard.action_find_changes()
        wizard.action_confirm()
        annex = contract.l10n_vn_version_id
        self.assertEqual(annex.legal_basis, self.DECREE)
        html = self._html(ANNEX_REPORT, annex)
        code = html.index("Căn cứ Bộ luật Lao động số 45/2019/QH14")
        decree = html.index("Căn cứ Nghị định số 399/2026/NĐ-CP")
        agreement = html.index("Căn cứ Hợp đồng lao động số")
        self.assertLess(code, decree)
        self.assertLess(decree, agreement)

    def test_annex_legal_basis_amend(self):
        contract = self._fixed()
        contract.action_l10n_vn_approve()
        Wizard = self.env["l10n_vn.contract.amend.wizard"]
        Wizard.create(
            {"contract_id": contract.id, "effective_date": EFFECTIVE, "reason": "Lịch làm việc"}
        ).action_open_amendment()
        contract.resource_calendar_id = self.shift_calendar
        contract.action_l10n_vn_approve_amendment()
        plain = contract.l10n_vn_version_id
        self.assertNotIn("Nghị định số 399", self._html(ANNEX_REPORT, plain))
        Wizard.create(
            {
                "contract_id": contract.id,
                "effective_date": D(2027, 2, 1),
                "reason": "Lương sản phẩm",
                "legal_basis": self.DECREE,
            }
        ).action_open_amendment()
        contract.l10n_vn_piece_pay = True
        contract.action_l10n_vn_approve_amendment()
        self.assertIn("Nghị định số 399", self._html(ANNEX_REPORT, contract.l10n_vn_version_id))

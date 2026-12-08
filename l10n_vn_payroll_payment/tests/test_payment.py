# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import io

from openpyxl import load_workbook

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged
from odoo.tools.safe_eval import safe_eval

from odoo.addons.l10n_vn_payroll.tests.common import D

from .common import AdvanceCase


@tagged("post_install", "-at_install")
class TestPayment(AdvanceCase):
    """Payment lists (step 2): payday and advances paid the same way."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_bank = cls.env["res.partner.bank"].create(
            {"acc_number": "TEST-COMPANY-PAYING", "partner_id": cls.company.partner_id.id}
        )

    # ------------------------------------------------------------------ helpers
    def _casual(self, contract):
        contract.l10n_vn_participant_type_id = self.env.ref("l10n_vn_payroll.participant_casual")

    def _approved_run_noted(self):
        """Calculated, warnings noted, reviewed and approved."""
        run = self._new_run()
        self._calculate(run)
        run.l10n_vn_check_result_ids.filtered(
            lambda r: r.level == "warning" and not r.note
        ).write({"note": "Seen"})
        self._review(run)
        self._approve(run)
        return run

    def _line_of(self, payment, employee):
        return payment.line_ids.filtered(lambda l: l.employee_id == employee)

    def _export(self, xmlid, payment):
        """The workbook a template makes for the list, as the Export Excel wizard does (D30)."""
        template = self.env.ref(xmlid)
        out_file, _name = self.env["xlsx.export"].export_xlsx(
            template, payment._name, payment.ids
        )
        if isinstance(out_file, str):
            out_file = out_file.encode()
        # an .xlsx file is a zip archive ("PK"); anything else came base64-encoded
        content = out_file if out_file[:2] == b"PK" else base64.decodebytes(out_file)
        return load_workbook(io.BytesIO(content))

    # ------------------------------------------------------------------ run lists (D20)
    def test_run_list_at_approval(self):
        run = self._approved_run()
        payment = run.l10n_vn_payment_ids
        self.assertEqual(len(payment), 1)
        self.assertEqual(payment.kind, "payroll")
        self.assertEqual(payment.company_bank_id, self.company_bank)
        self.assertEqual(payment.line_ids.payslip_id, run.slip_ids)
        for line in payment.line_ids:
            self.assertEqual(line.amount, line.payslip_id.l10n_vn_to_pay)
            self.assertEqual(line.method, "transfer")
            self.assertEqual(line.bank_account_id, line.employee_id.bank_account_id)
        self.assertEqual(payment.state, "to_pay")

    def test_cash_and_nothing_to_pay(self):
        self._casual(self.bao_contract)
        # Alice's advance is above her net: nothing left to pay her
        self._paid_advance(self.alice, 5000000)
        run = self._approved_run_noted()
        self.assertEqual(self._slip(run, self.alice).l10n_vn_to_pay, 0)
        payment = run.l10n_vn_payment_ids
        self.assertEqual(payment.line_ids.employee_id, self.bao)
        self.assertEqual(payment.line_ids.method, "cash")
        # the cash line keeps the account, for the cash list (D28)
        self.assertEqual(payment.line_ids.bank_account_id, self.bao.bank_account_id)

    # ------------------------------------------------------------------ the files (D29, D30)
    def test_method_lines(self):
        """What every payment file reads: transfer lines and cash lines apart (D30)."""
        self._casual(self.bao_contract)
        run = self._approved_run_noted()
        payment = run.l10n_vn_payment_ids
        alice_line = self._line_of(payment, self.alice)
        bao_line = self._line_of(payment, self.bao)
        self.assertEqual(payment.transfer_line_ids, alice_line)
        self.assertEqual(payment.cash_line_ids, bao_line)
        self.assertEqual(alice_line.number, 1)
        self.assertEqual(bao_line.number, 1)
        self.assertEqual(payment.amount_transfer, alice_line.amount)
        self.assertEqual(payment.amount_cash, bao_line.amount)

    def test_cash_file(self):
        self._casual(self.bao_contract)
        run = self._approved_run_noted()
        payment = run.l10n_vn_payment_ids
        bao_line = self._line_of(payment, self.bao)
        sheet = self._export("l10n_vn_payroll_payment.xlsx_cash_file", payment).active
        self.assertEqual(sheet["A2"].value, 1)
        self.assertEqual(sheet["C2"].value, self.bao.name)
        self.assertEqual(sheet["E2"].value, self.bao.bank_account_id.acc_number)
        self.assertEqual(sheet["G2"].value, int(round(bao_line.amount)))
        self.assertIsInstance(sheet["G2"].value, int)
        # excel_import_export writes the total row as "=sum(...)"; Excel reads either case
        self.assertEqual(sheet["G3"].value.upper(), "=SUM(G2:G2)")
        # Alice is paid by transfer: not in the cash file
        names = {cell.value for row in sheet.iter_rows() for cell in row}
        self.assertNotIn(self.alice.name, names)

    def test_export_action(self):
        run = self._approved_run_noted()
        payment = run.l10n_vn_payment_ids
        action = self.env.ref("l10n_vn_payroll_payment.action_export_excel")
        self.assertEqual(action.binding_model_id.model, payment._name)
        context = dict(
            safe_eval(action.context), active_model=payment._name, active_ids=payment.ids
        )
        Wizard = self._as(self.officer)["export.xlsx.wizard"].with_context(**context)
        offered = Wizard.env["xlsx.template"].search(context["template_domain"])
        cash_file = self.env.ref("l10n_vn_payroll_payment.xlsx_cash_file")
        self.assertIn(cash_file, offered)
        wizard = Wizard.create({"template_id": cash_file.id})
        wizard.action_export()
        self.assertEqual(wizard.state, "get")
        self.assertTrue(wizard.data)

    # ------------------------------------------------------------------ paying (D25)
    def test_mark_paid_by_method(self):
        self._casual(self.bao_contract)
        run = self._approved_run_noted()
        payment = run.l10n_vn_payment_ids
        self._pay(payment, "transfer", D(2026, 12, 10))
        alice_line = self._line_of(payment, self.alice)
        self.assertEqual((alice_line.state, alice_line.paid_date), ("paid", D(2026, 12, 10)))
        self.assertEqual(self._line_of(payment, self.bao).state, "to_pay")
        self.assertEqual(payment.state, "to_pay")
        self.assertEqual(run.state, "approved")
        self._pay(payment, "cash", D(2026, 12, 11))
        self.assertEqual(payment.state, "paid")
        self.assertEqual(run.state, "paid")

    def test_returned_transfer(self):
        run = self._approved_run()
        payment = run.l10n_vn_payment_ids
        self._pay(payment, "transfer", lines=self._line_of(payment, self.alice))
        self.assertEqual(self._line_of(payment, self.bao).state, "to_pay")
        self.assertEqual(payment.state, "to_pay")
        self._pay(payment, "transfer", D(2026, 10, 20))
        self.assertEqual(self._line_of(payment, self.bao).paid_date, D(2026, 10, 20))
        self.assertEqual(payment.state, "paid")
        self.assertEqual(run.state, "paid")

    def test_run_button_pays_the_rest(self):
        run = self._approved_run()
        payment = run.l10n_vn_payment_ids
        self._pay(payment, "transfer", D(2026, 10, 20), lines=self._line_of(payment, self.alice))
        with self.assertRaises(AccessError):
            self._runs(self.reader).browse(run.id).action_l10n_vn_mark_paid()
        self._runs(self.officer).browse(run.id).action_l10n_vn_mark_paid()
        self.assertEqual(self._line_of(payment, self.alice).paid_date, D(2026, 10, 20))
        bao_line = self._line_of(payment, self.bao)
        self.assertEqual(bao_line.state, "paid")
        self.assertEqual(bao_line.paid_date, fields.Date.context_today(bao_line))
        self.assertEqual(run.state, "paid")

    # ------------------------------------------------------------------ the cash list (D24)
    def test_cash_list_report(self):
        self._casual(self.bao_contract)
        run = self._approved_run_noted()
        payment = run.l10n_vn_payment_ids
        html, _kind = self.env["ir.actions.report"]._render_qweb_html(
            "l10n_vn_payroll_payment.action_report_l10n_vn_cash_list", payment.ids
        )
        html = html.decode()
        lang = self.env["res.lang"]._lang_get(self.env.lang or "en_US")
        bao_line = self._line_of(payment, self.bao)
        self.assertIn("DANH SÁCH CHI LƯƠNG BẰNG TIỀN MẶT", html)
        self.assertIn(self.bao.name, html)
        self.assertIn(self.bao.bank_account_id.acc_number, html)
        self.assertIn(lang.format("%.0f", bao_line.amount, grouping=True), html)
        self.assertNotIn(self.alice.name, html)

    # ------------------------------------------------------------------ advances (D21, D26)
    def test_advance_list(self):
        batch = self.env["l10n_vn.payroll.advance.batch"].create(
            {"company_id": self.company.id, "date": D(2026, 10, 16), "reason": "Test batch"}
        )
        advances = self._advance(
            self.alice, 1000000, state="approved", batch_id=batch.id
        ) | self._advance(self.bao, 500000, state="approved", batch_id=batch.id)
        Batch = self._as(self.officer)["l10n_vn.payroll.advance.batch"]
        action = Batch.browse(batch.id).action_create_payment()
        payment = self.env["l10n_vn.payroll.payment"].browse(action["res_id"])
        self.assertEqual(payment.kind, "advance")
        self.assertEqual(payment.line_ids.advance_id, advances)
        self.assertEqual(payment.amount_total, 1500000)
        with self.assertRaises(UserError):
            Batch.browse(batch.id).action_create_payment()
        self._pay(payment, "transfer", D(2026, 10, 16))
        self.assertEqual(set(advances.mapped("state")), {"paid"})
        self.assertEqual(set(advances.mapped("paid_date")), {D(2026, 10, 16)})
        self.assertEqual(batch.state, "paid")
        self.assertEqual(payment.state, "paid")

    def test_cancel_removes_line(self):
        advance = self._advance(self.alice, 1000000, state="approved")
        Advances = self._advances(self.officer)
        action = Advances.browse(advance.id).action_create_payment()
        payment = self.env["l10n_vn.payroll.payment"].browse(action["res_id"])
        self.assertTrue(payment.line_ids)
        Advances.browse(advance.id).action_cancel()
        self.assertFalse(payment.line_ids)
        self.assertEqual(advance.state, "cancelled")

    # ------------------------------------------------------------------ roles and deleting
    def test_roles(self):
        run = self._approved_run()
        payment = run.l10n_vn_payment_ids
        as_reader = self._as(self.reader)["l10n_vn.payroll.payment"].browse(payment.id)
        self.assertEqual(as_reader.amount_total, payment.amount_total)
        with self.assertRaises(AccessError):
            as_reader.action_open_pay_transfer()
        self._pay(payment, "transfer")
        self.assertEqual(payment.state, "paid")

    def test_unlink(self):
        advance = self._advance(self.alice, 1000000, state="approved")
        Advances = self._advances(self.officer)
        Payments = self._as(self.officer)["l10n_vn.payroll.payment"]
        first = Advances.browse(advance.id).action_create_payment()
        Payments.browse(first["res_id"]).unlink()
        self.assertFalse(advance.payment_line_ids)
        second = Payments.browse(Advances.browse(advance.id).action_create_payment()["res_id"])
        self._pay(second, "transfer")
        with self.assertRaises(UserError):
            Payments.browse(second.id).unlink()
        run = self._approved_run()
        with self.assertRaises(UserError):
            Payments.browse(run.l10n_vn_payment_ids.id).unlink()

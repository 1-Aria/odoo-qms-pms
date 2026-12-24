# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from dateutil.relativedelta import relativedelta

from odoo import Command, fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import D, ContractDocumentCase


@tagged("post_install", "-at_install")
class TestDocumentLock(ContractDocumentCase):
    def _approved(self, **values):
        contract = self._doc_contract("labour", **values)
        contract.action_l10n_vn_approve()
        return contract

    def test_switch_refuses_running(self):
        self.company.l10n_vn_contract_approval = True
        draft = self._doc_contract("labour", employee_id=self._new_employee("Draft").id)
        with self.assertRaises(ValidationError):
            draft.state = "open"
        with self.assertRaises(ValidationError):
            self._doc_contract("labour", employee_id=self._new_employee("Open").id, state="open")
        # core's cron skips an Incoming contract that is not approved
        incoming = self._doc_contract(
            "labour", employee_id=self._new_employee("Incoming").id, kanban_state="done"
        )
        with mute_logger("odoo.addons.hr_contract.models.hr_contract"):
            self.env["hr.contract"].with_context(from_cron=True).update_state()
        self.assertEqual(incoming.state, "draft")
        # and opens an approved one on its start date
        start = fields.Date.today() + relativedelta(days=30)
        approved = self._doc_contract(
            "labour",
            employee_id=self._new_employee("Approved Incoming").id,
            date_start=start,
            l10n_vn_line_ids=[
                Command.create({"component_id": self.base.id, "amount": 4500000, "date_from": start})
            ],
        )
        approved.action_l10n_vn_approve()
        self.assertEqual(approved.kanban_state, "done")
        approved.with_context(l10n_vn_contract_unlock=True).date_start = fields.Date.today()
        self.env["hr.contract"].with_context(from_cron=True).update_state()
        self.assertEqual(approved.state, "open")

    def test_switch_off_allows_running(self):
        draft = self._doc_contract("labour", employee_id=self._new_employee("Free").id)
        draft.state = "open"
        self.assertEqual(draft.state, "open")

    def test_lock_terms(self):
        contract = self._approved()
        other_job = self.env["hr.job"].create({"name": "Other Job", "company_id": self.company.id})
        with self.assertRaisesRegex(ValidationError, "is approved"):
            contract.job_id = other_job
        # positive controls: unprinted fields, and the same value again
        other_department = self.env["hr.department"].create(
            {"name": "Other Department", "company_id": self.company.id}
        )
        contract.write({"department_id": other_department.id, "notes": "<p>Moved</p>"})
        contract.write({"job_id": self.job.id})
        self.assertEqual(contract.department_id, other_department)

    def test_lock_superuser(self):
        contract = self._approved()
        other_job = self.env["hr.job"].create({"name": "Other Job", "company_id": self.company.id})
        with self.assertRaises(ValidationError):
            contract.sudo().job_id = other_job

    def test_lock_date_end(self):
        contract = self._approved()
        contract.date_end = D(2027, 6, 30)
        contract.date_end = D(2027, 3, 31)
        self.assertEqual(contract.date_end, D(2027, 3, 31))
        with self.assertRaises(ValidationError):
            contract.date_end = D(2027, 12, 31)
        with self.assertRaises(ValidationError):
            contract.date_end = False

    def test_departure_on_locked(self):
        contract = self._approved()
        self.assertEqual(self.employee.contract_id, contract)
        wizard = (
            self.env["hr.departure.wizard"]
            .with_context(active_id=self.employee.id)
            .create(
                {
                    "employee_id": self.employee.id,
                    "departure_date": D(2026, 12, 15),
                    "set_date_end": True,
                }
            )
        )
        wizard.action_register_departure()
        self.assertEqual(contract.date_end, D(2026, 12, 15))
        self.assertEqual(contract.state, "close")

    def test_pay_lines_locked(self):
        """Every pay line of an approved contract, whatever it prints as (D30, step 7.1)."""
        contract = self._approved()
        base_line = contract.l10n_vn_line_ids.filtered(lambda line: line.component_id == self.base)
        prod_line = contract.l10n_vn_line_ids.filtered(lambda line: line.component_id == self.prod)
        Line = self.env["l10n_vn.payroll.contract.line"]
        for line, vals in (
            (base_line, {"amount": 5000000}),
            (prod_line, {"amount": 1000000}),
            (prod_line, {"date_to": D(2026, 12, 31)}),
        ):
            with self.assertRaises(ValidationError):
                line.write(vals)
        for component in (self.base, self.prod, self.phone):
            with self.assertRaises(ValidationError):
                Line.create(
                    {
                        "contract_id": contract.id,
                        "component_id": component.id,
                        "amount": 200000,
                        "date_from": D(2027, 1, 1),
                    }
                )
        for line in (base_line, prod_line):
            with self.assertRaises(ValidationError):
                line.unlink()
        # positive control: what is not a term still changes
        prod_line.write({"note": "Reviewed", "review_date": D(2027, 6, 30)})
        self.assertEqual(prod_line.note, "Reviewed")

    def test_unapproved_not_locked(self):
        contract = self._doc_contract("labour")
        other_job = self.env["hr.job"].create({"name": "Other Job", "company_id": self.company.id})
        contract.job_id = other_job
        base_line = contract.l10n_vn_line_ids.filtered(lambda line: line.component_id == self.base)
        base_line.amount = 5000000
        self.assertEqual(contract.job_id, other_job)
        self.assertEqual(base_line.amount, 5000000)

    # ------------------------------------------------------------------ steps 7 and 7.1: every pay line
    def _line_of(self, contract, component):
        return contract.l10n_vn_line_ids.filtered(lambda line: line.component_id == component)

    def _new_line(self, contract, component, amount, date_from):
        return self.env["l10n_vn.payroll.contract.line"].create(
            {
                "contract_id": contract.id,
                "component_id": component.id,
                "amount": amount,
                "date_from": date_from,
            }
        )

    def test_amendment_governs_every_line(self):
        contract = self._approved()
        contract._l10n_vn_amend(D(2027, 1, 1), "Phụ cấp điện thoại")
        with self.assertRaises(ValidationError):
            self._new_line(contract, self.phone, 200000, D(2026, 12, 1))
        line = self._new_line(contract, self.phone, 200000, D(2027, 1, 1))
        self.assertEqual(line.date_from, D(2027, 1, 1))

    def test_pay_only_amendment(self):
        contract = self._approved()
        contract._l10n_vn_amend(D(2027, 1, 1), "Nâng bậc năng suất")
        self._line_of(contract, self.prod).date_to = D(2026, 12, 31)
        self._new_line(contract, self.prod, 800000, D(2027, 1, 1))
        version = contract.action_l10n_vn_approve_amendment() or contract.l10n_vn_version_id
        self.assertEqual(version.state, "approved")
        self.assertFalse(version.number)
        self.assertEqual(version.terms["changes"], [])
        with self.assertRaises(UserError):
            version._l10n_vn_annex_values()
        # the next printed annex is the first one: the unnumbered version leaves no gap
        contract._l10n_vn_amend(D(2027, 2, 1), "Điều chỉnh lương cơ bản")
        base_line = self._line_of(contract, self.base)
        base_line.date_to = D(2027, 1, 31)
        self._new_line(contract, self.base, 5000000, D(2027, 2, 1))
        contract.action_l10n_vn_approve_amendment()
        annex = contract.l10n_vn_version_id
        number = contract.l10n_vn_version_ids.filtered(lambda v: v.sequence == 0).number
        self.assertEqual(annex.number, f"01/{number}")

    def test_amendment_nothing_changed(self):
        contract = self._approved()
        contract._l10n_vn_amend(D(2027, 1, 1), "Không thay đổi")
        with self.assertRaises(UserError) as caught:
            contract.action_l10n_vn_approve_amendment()
        self.assertIn("Nothing printed", str(caught.exception))

    # ------------------------------------------------------------------ step 7.2: the switch one-way
    def test_switch_one_way(self):
        self.company.l10n_vn_contract_approval = True
        self.assertTrue(self.company.l10n_vn_contract_approval)
        with self.assertRaises(UserError):
            self.company.l10n_vn_contract_approval = False
        self.assertTrue(self.company.l10n_vn_contract_approval)
        self.company.l10n_vn_contract_approval = True
        self.assertTrue(self.company.l10n_vn_contract_approval)

    def test_switch_off_stays_off(self):
        self.assertFalse(self.company.l10n_vn_contract_approval)
        self.company.l10n_vn_contract_approval = False
        self.assertFalse(self.company.l10n_vn_contract_approval)
        # positive control: a company with the switch on still saves its other fields
        self.company.l10n_vn_contract_approval = True
        self.company.l10n_vn_contract_code = "QP2"
        self.assertEqual(self.company.l10n_vn_contract_code, "QP2")

    # ------------------------------------------------------------------ step 7.2: cancelling a mistake
    def test_cancel_mistaken_contract(self):
        self.company.l10n_vn_contract_approval = True
        approved = self._approved()
        approved.action_l10n_vn_cancel_contract()
        self.assertEqual(approved.state, "cancel")
        draft = self._doc_contract("labour", employee_id=self._new_employee("Mistake").id)
        draft.action_l10n_vn_cancel_contract()
        self.assertEqual(draft.state, "cancel")
        with self.assertRaises(UserError):
            draft.action_l10n_vn_cancel_contract()

    def test_cancel_refused_after_payslip(self):
        contract = self._approved()
        payslip = self.env["hr.payslip"].create(
            {
                "name": "November",
                "employee_id": contract.employee_id.id,
                "contract_id": contract.id,
                "date_from": D(2026, 11, 1),
                "date_to": D(2026, 11, 30),
            }
        )
        with self.assertRaises(UserError) as caught:
            contract.action_l10n_vn_cancel_contract()
        self.assertIn("end date", str(caught.exception))
        self.assertEqual(contract.state, "open")
        # positive control: once the payslip is rejected, the contract can be cancelled
        payslip.state = "cancel"
        contract.action_l10n_vn_cancel_contract()
        self.assertEqual(contract.state, "cancel")


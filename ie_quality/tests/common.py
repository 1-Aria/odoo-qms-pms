# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime
from contextlib import contextmanager

from odoo.exceptions import UserError

from odoo.addons.ie_time.tests.common import D, IeTimeCommon


class IeQualityCommon(IeTimeCommon):
    """Quality fixtures: a QC user and a QC manager without manufacturing or IE rights, two defect codes,
    a test with two questions, and an operation on an automatic machine (SAM 1.70)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        prefix = cls.prefix.upper()
        cls.qc_user = cls._user(
            "test.ie.qc", ["base.group_user", "quality_control_oca.group_quality_control_user"]
        )
        cls.qc_manager = cls._user(
            "test.ie.qcmanager", ["base.group_user", "quality_control_oca.group_quality_control_manager"]
        )
        Defect = cls.env["qms.defect.code"]
        group = Defect.create({"name": "Sewing", "ref_code": f"{prefix}-SEW", "domain_kind": "qm"})
        cls.qc_test = cls.env["qc.test"].create({"name": "Inline check", "company_id": cls.company.id})
        for attr, code, defect_name, question_name in (
            ("seam", "01", "Open seam", "Seams closed?"),
            ("hem", "02", "Wavy hem", "Hem flat?"),
        ):
            defect = Defect.create(
                {
                    "name": defect_name,
                    "ref_code": f"{prefix}-SEW-{code}",
                    "domain_kind": "qm",
                    "parent_id": group.id,
                }
            )
            question = cls.env["qc.test.question"].create(
                {
                    "test": cls.qc_test.id,
                    "name": question_name,
                    "type": "qualitative",
                    "ql_values": [
                        (0, 0, {"name": "Yes", "ok": True}),
                        (0, 0, {"name": "No", "qms_defect_code_id": defect.id}),
                    ],
                }
            )
            setattr(cls, f"defect_{attr}", defect)
            setattr(cls, f"question_{attr}", question)
        method = cls.env["ie.method"].create(
            {"code": f"{cls.prefix}-M6", "name": "Buttonhole", "family_id": cls.fam_button.id}
        )
        cls.env["ie.sam.version"].create(
            {"method_id": method.id, "date_from": D(2026, 1, 1), "sam": 1.70}
        )
        cls.op_button = cls.env["mrp.routing.workcenter"].create(
            {
                "name": "Buttonhole",
                "bom_id": cls.bom.id,
                "workcenter_id": cls.line_1.id,
                "sequence": 70,
                "ie_method_id": method.id,
            }
        )

    @contextmanager
    def assertRefused(self, pattern):
        """The block is refused with a message matching the pattern, and rolled back.

        Odoo's assertRaises rolls back to a savepoint; assertRaisesRegex does not
        (odoo/odoo/tests/common.py:485-513), and would leave the refused records behind."""
        with self.assertRaises(UserError) as caught:
            yield
        self.assertRegex(str(caught.exception), pattern)

    def _credited(self, worker, day, operation=None, hour=9, line=None):
        """A bundle of 20 whose operation (the side seam by default) the worker is credited with."""
        bundle = self._bundle(line)
        self._begin(worker, operation or self.op_side, bundle, self._local(day, hour))
        return bundle

    def _inspect(self, record, failed, point="inline", **vals):
        """A ready inspection of a record, answered: ``failed`` maps the failed questions to their pieces."""
        inspection = self.env["qc.inspection"].create(
            dict(
                {
                    "object_id": f"{record._name},{record.id}",
                    "test": self.qc_test.id,
                    "company_id": self.company.id,
                    "state": "ready",
                    "ie_detection_point": point,
                },
                **vals,
            )
        )
        inspection.inspection_lines = inspection._prepare_inspection_lines(self.qc_test)
        for line in inspection.inspection_lines:
            question = line.test_line
            line.qualitative_value = question.ql_values.filtered(
                lambda value, fails=question in failed: value.ok != fails
            )
            line.qms_qty_failed = failed.get(question, 0)
        return inspection

    def _line(self, inspection, question=None):
        question = question or self.question_seam
        return inspection.inspection_lines.filtered(lambda line: line.test_line == question)

    def _attribute(self, inspection, bundle, operation, qty, question=None, **vals):
        """An attribution entered by the QC user, returned in the test's environment."""
        attribution = self._as(self.qc_user)["ie.defect.attribution"].create(
            dict(
                {
                    "inspection_id": inspection.id,
                    "inspection_line_id": self._line(inspection, question).id,
                    "bundle_id": bundle.id,
                    "operation_id": operation.id if operation else False,
                    "qty": qty,
                },
                **vals,
            )
        )
        return attribution.with_env(self.env)

    def _qc(self, records, user=None):
        """The records as the QC user sees them."""
        return self._as(user or self.qc_user)[records._name].browse(records.ids)

    def _conclude(self, inspection, day=None):
        """Confirm as the QC user, approve as the QC manager; the result final on ``day``."""
        self._qc(inspection).action_confirm()
        self._conclude_waiting(inspection, day)

    def _conclude_waiting(self, inspection, day=None):
        self._qc(inspection, self.qc_manager).action_approve()
        if day:
            # OCA stamps the current time: date the result, then book it again.
            inspection.date_done = self._utc(self._local(day, 15))
            inspection._ie_book_attributions()

    def _defect(self, bundle, operation, qty, day, **vals):
        """A concluded inspection of the bundle's MO with one attribution."""
        inspection = self._inspect(bundle.production_id, {self.question_seam: qty})
        attribution = self._attribute(inspection, bundle, operation, qty, **vals)
        self._conclude(inspection, day)
        return attribution

    def _repair_scan(self, attribution, worker, day=None, minutes=9):
        """The worker scans a repair of the defect's coupon (MES-26), then finishes it; the start scan."""
        self._repair_clock = getattr(self, "_repair_clock", 0) + 15
        day = day or attribution.ie_date or D(2026, 11, 5)
        start = self._local(day, 10) + datetime.timedelta(minutes=self._repair_clock)
        bundle, operation = attribution.bundle_id, attribution.operation_id
        event = self._event(worker, operation, start, bundle=bundle, type="repair")
        finish = self._event(worker, operation, start + datetime.timedelta(minutes=minutes), bundle=bundle)
        self._send(self.terminal_1, event, finish)
        return self._scan(event)

    def _repair(self, attribution, worker, day=None, minutes=9):
        """A scanned repair: the new repair credit's line on the defect."""
        scan = self._repair_scan(attribution, worker, day, minutes)
        self.assertEqual(scan.result, "repair_start", scan.message)
        return scan.credit_id.ie_repair_ids.filtered(lambda line: line.attribution_id == attribution)

    def _repair_by_hand(self, attribution, worker, user=None, and_pass=False):
        """Record Repair, by a QC user: the new credit's lines."""
        wizard = self._as(user or self.qc_user)["ie.repair.record"].create(
            {"attribution_id": attribution.id, "employee_id": worker.id}
        )
        before = attribution.repair_ids
        getattr(wizard, "action_record_pass" if and_pass else "action_record")()
        return attribution.repair_ids - before

    def _partly(self, repair, passed):
        """Partly Passed, by the QC user: the failed rest."""
        before = repair.attribution_id.repair_ids
        self._as(self.qc_user)["ie.repair.partial"].create(
            {"repair_id": repair.id, "qty_passed": passed}
        ).action_confirm()
        return repair.attribution_id.repair_ids - before

    def _decide(self, repair, result, day=None):
        """The QC user's "pass" or "fail"; set on ``day``."""
        getattr(self._qc(repair), f"action_ie_{result}")()
        if day:
            repair._ie_system().write({"decided_at": self._utc(self._local(day, 15))})
            repair._ie_book()

    def _found(self, worker=None, qty=3, day=D(2026, 11, 5), line=None):
        """The usual defect: 3 side seams of worker A, sewn on 4 November and found on the 5th."""
        bundle = self._credited(worker or self.worker_a, D(2026, 11, 4), line=line)
        return self._defect(bundle, self.op_side, qty, day)

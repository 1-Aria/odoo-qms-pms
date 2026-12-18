# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime
import uuid

from odoo.addons.mes_capture.tests.common_capture import MesCaptureFlow

D = datetime.date


class IeBaseCommon(MesCaptureFlow):
    """IE master data on top of MES capture's fixtures: machine types, families, methods with SAM
    versions on op_1 and op_2, a product type, and IE users of the test company."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.prefix = prefix = uuid.uuid4().hex[:8]
        MachineType = cls.env["ie.machine.type"]
        cls.mt_lock = MachineType.create(
            {"code": f"{prefix}-LOCK", "name": "Lockstitch", "complexity": "mechanic"}
        )
        cls.mt_button = MachineType.create(
            {"code": f"{prefix}-BTN", "name": "Buttonholer", "complexity": "automat"}
        )
        Family = cls.env["ie.family"]
        cls.fam_placket = Family.create(
            {"code": f"{prefix}-PLK", "name": "Placket setting", "machine_type_id": cls.mt_lock.id, "grade": "A"}
        )
        cls.fam_seam = Family.create(
            {"code": f"{prefix}-SEAM", "name": "Seam join", "machine_type_id": cls.mt_lock.id, "grade": "C"}
        )
        cls.fam_button = Family.create(
            {"code": f"{prefix}-BH", "name": "Buttonholing", "machine_type_id": cls.mt_button.id, "grade": "C"}
        )
        Method = cls.env["ie.method"]
        cls.m_placket = Method.create(
            {"code": f"{prefix}-M1", "name": "Placket attach", "family_id": cls.fam_placket.id}
        )
        cls.m_seam = Method.create(
            {"code": f"{prefix}-M2", "name": "Shoulder join", "family_id": cls.fam_seam.id}
        )
        Version = cls.env["ie.sam.version"]
        cls.v_placket = Version.create(
            {"method_id": cls.m_placket.id, "date_from": D(2026, 1, 1), "sam": 1.40}
        )
        cls.v_seam = Version.create({"method_id": cls.m_seam.id, "date_from": D(2026, 1, 1), "sam": 0.60})
        cls.op_1.ie_method_id = cls.m_placket
        cls.op_2.ie_method_id = cls.m_seam
        cls.pt_shirt = cls.env["ie.product.type"].create({"code": f"{prefix}-SHR", "name": "Shirt"})
        cls.ie_user = cls._user("test.ie.user", ["ie_base.group_ie_user"])
        cls.ie_engineer = cls._user(
            "test.ie.engineer", ["ie_base.group_ie_engineer", "mrp.group_mrp_manager"]
        )
        cls.ie_manager = cls._user("test.ie.manager", ["ie_base.group_ie_manager"])

    def _start(self, date):
        return (
            self.env["ie.start"]
            .create({"company_id": self.company.id, "start_date": date})
            .action_confirm()
        )

    def _period(self, date):
        return self.env["ie.period"].search(
            [
                ("company_id", "=", self.company.id),
                ("date_from", "<=", date),
                ("date_to", ">=", date),
            ]
        )

    def _set_state(self, date, state):
        self._period(date).sudo().write({"state": state})

    def _version(self, method, date, sam, reason="initial"):
        return self.env["ie.sam.version"].create(
            {"method_id": method.id, "date_from": date, "sam": sam, "reason": reason}
        )

    def _ready_to_close(self, period):
        """Meet the close checks that later modules add, where their fields exist (ie_time's completeness date)."""
        if "attendance_through" in period._fields:
            period.sudo().attendance_through = period.date_to

    def _close(self, period):
        self._ready_to_close(period)
        period.action_close()
        self.env["ie.period"]._ie_run_close()
        return period

    def _close_through(self, *dates):
        for date in dates:
            self._close(self._period(date))

    def _scan_credit(self, worker, operation, at, bundle=None):
        bundle = bundle or self.bundle
        self._send(self.terminal_1, self._event(worker, operation, at, bundle=bundle))
        return self._credit(operation, bundle)

    def _enrich(self):
        return self.env["mes.credit"]._ie_enrich()

    def _parameter(self, code):
        return self.env["base.time.parameter"].search(
            [("code", "=", code), ("company_id", "=", self.company.id)]
        )

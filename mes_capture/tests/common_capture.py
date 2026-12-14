# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime
import uuid

import pytz

from .common import MesCaptureCommon

TZ = "Asia/Ho_Chi_Minh"
DAY = datetime.date(2026, 12, 14)


class MesCaptureFlow(MesCaptureCommon):
    """Fixtures for scans and credits: workers with badges, two terminals, a bundle."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company.resource_calendar_id.tz = TZ
        prefix = uuid.uuid4().hex[:8].upper()
        Employee = cls.env["hr.employee"]
        for code in ("a", "b", "x", "y", "z"):
            worker = Employee.create(
                {
                    "name": f"MES Worker {code.upper()}",
                    "company_id": cls.company.id,
                    "barcode": f"{prefix}{code.upper()}",
                }
            )
            setattr(cls, f"worker_{code}", worker)
        Terminal = cls.env["mes.terminal"]
        cls.terminal_1 = Terminal.create({"name": "MES T1", "company_id": cls.company.id})
        cls.terminal_2 = Terminal.create({"name": "MES T2", "company_id": cls.company.id})
        cls.token_1 = cls.terminal_1._mes_new_token()
        cls.token_2 = cls.terminal_2._mes_new_token()

    def setUp(self):
        super().setUp()
        self.bundle = self._new_bundle()

    def _new_bundle(self, qty="20"):
        return self._generate(self._mo(), mode="list", qty_list=qty)

    @staticmethod
    def _ms(local_dt):
        """Milliseconds since the epoch of a naive local datetime."""
        return int(pytz.timezone(TZ).localize(local_dt).timestamp() * 1000)

    @staticmethod
    def _at(hour, minute, second=0, day=DAY):
        return datetime.datetime.combine(day, datetime.time(hour, minute, second))

    def _event(self, employee, operation, at, bundle=None, verified=True, **extra):
        bundle = bundle or self.bundle
        event = {
            "uuid": uuid.uuid4().hex,
            "type": "scan",
            "badge": employee.barcode if employee else "UNKNOWN0",
            "coupon": bundle._mes_coupon(operation),
            "device_time": self._ms(at),
            "clock_offset_ms": 0,
            "clock_verified": verified,
        }
        event.update(extra)
        return event

    def _undo(self, target_event, at, badge=None):
        return {
            "uuid": uuid.uuid4().hex,
            "type": "undo",
            "undo_uuid": target_event["uuid"],
            "badge": badge or target_event["badge"],
            "device_time": self._ms(at),
            "clock_offset_ms": 0,
            "clock_verified": True,
        }

    def _send(self, terminal, *events):
        return terminal._mes_sync({"events": list(events)})["acks"]

    def _scan(self, event):
        return self.env["mes.scan"].search([("uuid", "=", event["uuid"])])

    def _credit(self, operation, bundle=None):
        return self.env["mes.credit"].search(
            [("bundle_id", "=", (bundle or self.bundle).id), ("operation_id", "=", operation.id)]
        )

    def _items(self, review_type, **domain):
        conditions = [("review_type", "=", review_type)]
        conditions += [(field, "=", value) for field, value in domain.items()]
        return self.env["mes.review"].search(conditions)

    def _utc(self, local_dt):
        return (
            pytz.timezone(TZ).localize(local_dt).astimezone(pytz.utc).replace(tzinfo=None)
        )

    def _change(self, action, reason="Checked on the line", **vals):
        wizard = self.env["mes.credit.change"].create(dict(vals, action=action, reason=reason))
        wizard.action_confirm()
        return wizard

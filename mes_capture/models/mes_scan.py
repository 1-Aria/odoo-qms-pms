# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime
import logging

from odoo import api, fields, models
from odoo.service.model import PG_CONCURRENCY_EXCEPTIONS_TO_RETRY
from odoo.tools.sql import create_index

_logger = logging.getLogger(__name__)

RESULTS = [
    ("start", "Started"),
    ("finish", "Finished"),
    ("repair_start", "Repair Started"),
    ("repair_finish", "Repair Finished"),
    ("ignored", "Ignored"),
    ("conflict", "Conflict"),
    ("review", "For Review"),
    ("undone", "Undone"),
    ("undo_applied", "Undo Applied"),
    ("undo_refused", "Undo Refused"),
    ("error", "Error"),
]
# Results that take part in judging a coupon.
JUDGED = ("start", "finish", "ignored", "conflict")
# Results of a repair event that take part in judging its coupon's repairs (step 2.2).
REPAIR_JUDGED = ("repair_start", "review")


class MesScan(models.Model):
    _name = "mes.scan"
    _description = "MES Scan"
    _order = "scan_time desc, id desc"
    _rec_name = "uuid"
    _check_company_auto = True

    uuid = fields.Char(string="Event ID", required=True, readonly=True)
    event_type = fields.Selection(
        selection=[("scan", "Scan"), ("repair", "Repair"), ("undo", "Undo")],
        required=True,
        readonly=True,
    )
    undo_uuid = fields.Char(string="Undoes", readonly=True)
    terminal_id = fields.Many2one(
        comodel_name="mes.terminal",
        required=True,
        readonly=True,
        index=True,
        ondelete="restrict",
    )
    badge = fields.Char(readonly=True)
    coupon = fields.Char(readonly=True)
    device_time = fields.Datetime(readonly=True)
    clock_offset_ms = fields.Integer(string="Clock Offset (ms)", readonly=True)
    clock_verified = fields.Boolean(readonly=True)
    scan_time = fields.Datetime(readonly=True, index=True)
    received_at = fields.Datetime(readonly=True, default=fields.Datetime.now)
    employee_id = fields.Many2one(
        comodel_name="hr.employee",
        string="Worker",
        readonly=True,
        index=True,
        ondelete="restrict",
    )
    bundle_id = fields.Many2one(
        comodel_name="mes.bundle", readonly=True, index=True, ondelete="restrict"
    )
    operation_id = fields.Many2one(
        comodel_name="mrp.routing.workcenter",
        string="Operation",
        readonly=True,
        ondelete="restrict",
    )
    result = fields.Selection(selection=RESULTS, readonly=True)
    message = fields.Char(readonly=True)
    credit_id = fields.Many2one(comodel_name="mes.credit", string="Credit", readonly=True)
    company_id = fields.Many2one(
        comodel_name="res.company", required=True, readonly=True, index=True
    )

    _sql_constraints = [
        ("uuid_unique", "UNIQUE (uuid)", "An event is received only once."),
    ]

    def init(self):
        create_index(self.env.cr, "mes_scan_employee_time_index", self._table, ["employee_id", "scan_time"])
        create_index(self.env.cr, "mes_scan_coupon_index", self._table, ["bundle_id", "operation_id"])

    # ------------------------------------------------------------------
    # Receiving
    # ------------------------------------------------------------------

    @api.model
    def _mes_messages(self):
        _ = self.env._
        return {
            "start": _("Started"),
            "finish": _("Finished"),
            "ignored": _("Already scanned"),
            "removed": _("Credit removed by a supervisor"),
            "conflict": _("Credited to another worker, saved for checking"),
            "unknown_badge": _("Unknown badge"),
            "unknown_coupon": _("Unknown ticket"),
            "cancelled_bundle": _("Bundle cancelled"),
            "undone": _("Undone"),
            "undo_applied": _("Undo applied"),
            "undo_refused": _("Undo refused: too late or not the last scan of this terminal"),
            "error": _("Saved for checking"),
            "repair_start": _("Repair started: saved for checking"),
            "repair_finish": _("Repair finished"),
            "repair_not_cleared": _("Not cleared for repair: saved for checking"),
        }

    def _mes_ack(self):
        self.ensure_one()
        return {"uuid": self.uuid, "result": self.result, "message": self.message or ""}

    @api.model
    def _mes_from_ms(self, value):
        """A UTC datetime from milliseconds since the epoch."""
        return datetime.datetime.fromtimestamp(
            int(value) / 1000, tz=datetime.timezone.utc
        ).replace(tzinfo=None)

    @api.model
    def _mes_receive(self, events, terminal):
        """Store and judge a batch of events from a terminal, in order; one ack per event."""
        acks = []
        for event in events:
            try:
                with self.env.cr.savepoint():
                    ack = self._mes_receive_one(event, terminal)
            except PG_CONCURRENCY_EXCEPTIONS_TO_RETRY:
                # A lost lock or serialization race: fail the whole sync so Odoo retries it.
                raise
            except Exception:
                _logger.exception("MES: event from terminal %s failed: %r", terminal.id, event)
                ack = self._mes_store_error(event, terminal)
            acks.append(ack)
        return acks

    @api.model
    def _mes_receive_one(self, event, terminal):
        if not isinstance(event, dict) or not event.get("uuid"):
            uuid = event.get("uuid") if isinstance(event, dict) else None
            return {"uuid": uuid, "result": "bad_request", "message": ""}
        uuid = str(event["uuid"])
        existing = self.search([("uuid", "=", uuid)], limit=1)
        if existing:
            return existing._mes_ack()
        event_type = event.get("type")
        if event_type not in ("scan", "repair", "undo"):
            return {"uuid": uuid, "result": "bad_request", "message": ""}
        device_time = self._mes_from_ms(event["device_time"])
        offset = int(event.get("clock_offset_ms") or 0)
        scan = self.create(
            {
                "uuid": uuid,
                "event_type": event_type,
                "undo_uuid": event.get("undo_uuid") or False,
                "terminal_id": terminal.id,
                "badge": str(event.get("badge") or "").strip() or False,
                "coupon": str(event.get("coupon") or "").strip() or False,
                "device_time": device_time,
                "clock_offset_ms": offset,
                "clock_verified": bool(event.get("clock_verified")),
                "scan_time": device_time + datetime.timedelta(milliseconds=offset),
                "company_id": terminal.company_id.id,
            }
        )
        if event_type == "undo":
            scan._mes_apply_undo()
        else:
            scan._mes_process()
        return scan._mes_ack()

    @api.model
    def _mes_store_error(self, event, terminal):
        """Keep an event that failed, so that it never blocks the terminal's queue."""
        uuid = event.get("uuid") if isinstance(event, dict) else None
        if not uuid:
            return {"uuid": None, "result": "bad_request", "message": ""}
        try:
            with self.env.cr.savepoint():
                scan = self.search([("uuid", "=", str(uuid))], limit=1)
                if not scan:
                    scan = self.create(
                        {
                            "uuid": str(uuid),
                            "event_type": event.get("type")
                            if event.get("type") in ("repair", "undo")
                            else "scan",
                            "terminal_id": terminal.id,
                            "badge": str(event.get("badge") or "")[:64] or False,
                            "coupon": str(event.get("coupon") or "")[:64] or False,
                            "result": "error",
                            "message": self._mes_messages()["error"],
                            "company_id": terminal.company_id.id,
                        }
                    )
                    scan._mes_open_review("error")
                return scan._mes_ack()
        except PG_CONCURRENCY_EXCEPTIONS_TO_RETRY:
            raise
        except Exception:
            _logger.exception("MES: could not store the failed event %r", uuid)
            return {"uuid": uuid, "result": "error", "message": ""}

    def _mes_local_date(self):
        self.ensure_one()
        return self.env["mes.credit"]._mes_local_date(
            self.scan_time or self.received_at, self.company_id
        )

    def _mes_open_review(self, review_type):
        self.ensure_one()
        return self.env["mes.review"]._mes_open(
            {
                "review_type": review_type,
                "scan_id": self.id,
                "bundle_id": self.bundle_id.id,
                "operation_id": self.operation_id.id,
                "employee_id": self.employee_id.id,
                "date": self._mes_local_date(),
                "company_id": self.company_id.id,
            }
        )

    def _mes_review_items(self, states=("open",)):
        return self.env["mes.review"].sudo().search(
            [("scan_id", "in", self.ids), ("state", "in", list(states))]
        )

    def _mes_process(self):
        """Resolve a scan's badge and coupon, then judge its coupon."""
        self.ensure_one()
        messages = self._mes_messages()
        company = self.company_id
        employee = self.env["hr.employee"]
        if self.badge:
            employee = employee.sudo().search(
                [("barcode", "=", self.badge), ("company_id", "=", company.id)], limit=1
            )
        Bundle = self.env["mes.bundle"].sudo()
        bundle, operation = Bundle, self.env["mrp.routing.workcenter"]
        parsed = Bundle._mes_parse_coupon(self.coupon)
        if parsed:
            bundle = Bundle.browse(parsed[0]).exists()
            if bundle and bundle.company_id != company:
                bundle = Bundle
            if bundle:
                operation = bundle._mes_operations().filtered(lambda op: op.id == parsed[1])
        self.write(
            {
                "employee_id": employee.id,
                "bundle_id": bundle.id,
                "operation_id": operation.id,
            }
        )
        if not employee:
            review_type = "unknown_badge"
        elif not operation:
            review_type = "unknown_coupon"
        elif bundle.state == "cancelled":
            review_type = "cancelled_bundle"
        else:
            review_type = False
        if review_type:
            self.write({"result": "review", "message": messages[review_type]})
            self._mes_open_review(review_type)
            return
        # A provisional judged result, so that judging reads this scan with the others.
        self.result = "review" if self.event_type == "repair" else "ignored"
        self._mes_judge(bundle, operation)
        if not self.clock_verified:
            self._mes_open_review("clock")

    def _mes_apply_undo(self):
        """Apply an undo event to the scan it names (MES-12)."""
        self.ensure_one()
        messages = self._mes_messages()
        target = self.search(
            [("uuid", "=", self.undo_uuid or ""), ("event_type", "in", ("scan", "repair"))], limit=1
        )
        window = datetime.timedelta(seconds=self.company_id.mes_undo_window_s)
        allowed = (
            target
            and target.terminal_id == self.terminal_id
            and target.result != "undone"
            and target.device_time
            and self.device_time
            and abs(self.device_time - target.device_time) <= window
        )
        if not allowed:
            self.write({"result": "undo_refused", "message": messages["undo_refused"]})
            return
        judged = target.result in JUDGED + ("repair_start", "repair_finish") or (
            target.event_type == "repair" and target.result == "review"
        )
        target.write({"result": "undone", "message": messages["undone"]})
        target._mes_review_items()._mes_resolve(messages["undone"], by_user=False)
        self.write({"result": "undo_applied", "message": messages["undo_applied"]})
        if judged and target.bundle_id and target.operation_id:
            self._mes_judge(target.bundle_id, target.operation_id)

    # ------------------------------------------------------------------
    # Judging (TD-55)
    # ------------------------------------------------------------------

    @api.model
    def _mes_judge(self, bundle, operation):
        """Work out a coupon's credit from its scans, in scan-time order."""
        self = self.sudo()
        bundle = bundle.sudo()
        bundle._mes_lock()
        messages = self._mes_messages()
        # Repairs first: they take their workers' finishing scans out of production (R6).
        taken = self._mes_judge_repairs(bundle, operation)
        scans = self.search(
            [
                ("bundle_id", "=", bundle.id),
                ("operation_id", "=", operation.id),
                ("event_type", "=", "scan"),
                ("result", "in", [*JUDGED, "repair_finish"]),
            ],
            order="scan_time, id",
        ) - taken
        Credit = self.env["mes.credit"].sudo()
        coupon = [
            ("bundle_id", "=", bundle.id),
            ("operation_id", "=", operation.id),
            ("kind", "=", "production"),
        ]
        credit = Credit.search(coupon, limit=1)
        removed = not credit and bool(
            Credit.with_context(active_test=False).search_count(coupon + [("removed", "=", True)])
        )
        repeat = datetime.timedelta(seconds=bundle.company_id.mes_repeat_window_s)

        def classify(holder):
            results, start, finish = {}, None, None
            for scan in scans:
                if scan.employee_id != holder:
                    results[scan] = "conflict"
                elif start is None:
                    start, results[scan] = scan, "start"
                elif finish is None and scan.scan_time - start.scan_time > repeat:
                    finish, results[scan] = scan, "finish"
                else:
                    results[scan] = "ignored"
            return results, start, finish

        if removed:
            results = {scan: "ignored" for scan in scans}
            mode = "removed"
        else:
            mode = "fixed" if credit.fixed else "scan"
            holder = credit.employee_id if mode == "fixed" else scans[:1].employee_id
            results, start, finish = classify(holder)
            if (
                mode == "scan"
                and credit
                and scans
                and (credit.employee_id != holder or credit.start_scan_id != start)
                and not credit._mes_can_change()
            ):
                # The change is refused (a closed IE period): the current holder stands.
                mode = "kept"
                results, start, finish = classify(credit.employee_id)

        if mode == "scan":
            if not scans:
                if credit and credit._mes_can_change():
                    credit.active = False
                credit = Credit.browse() if not credit.active else credit
            else:
                vals = {
                    "employee_id": holder.id,
                    "start_scan_id": start.id,
                    "date_start": start.scan_time,
                    "credit_date": Credit._mes_local_date(start.scan_time, bundle.company_id),
                    "finish_scan_id": finish.id if finish else False,
                    "date_finish": finish.scan_time if finish else False,
                }
                if credit:
                    changed = {
                        key: value
                        for key, value in vals.items()
                        if (credit[key].id if hasattr(credit[key], "id") else credit[key]) != value
                    }
                    if changed:
                        credit.write(changed)
                else:
                    credit = Credit.create(
                        dict(
                            vals,
                            bundle_id=bundle.id,
                            operation_id=operation.id,
                            line_id=bundle.line_id.id,
                            qty=bundle.qty,
                            source="scan",
                        )
                    )

        for scan, result in results.items():
            message = messages["removed"] if mode == "removed" else messages[result]
            vals = {"result": result, "message": message, "credit_id": credit.id}
            if scan.result != result or scan.message != message or scan.credit_id != credit:
                scan.write(vals)

        conflicts = self.browse([scan.id for scan, result in results.items() if result == "conflict"])
        for scan in conflicts:
            scan._mes_open_review("conflict")
        settled = scans - conflicts
        settled._mes_review_items().filtered(
            lambda item: item.review_type == "conflict"
        )._mes_resolve(self.env._("No longer in conflict"), by_user=False)
        return credit

    # ------------------------------------------------------------------
    # Repairs (step 2.2, MES-26, TD-82)
    # ------------------------------------------------------------------

    @api.model
    def _mes_judge_repairs(self, bundle, operation):
        """Judge a coupon's repair starts and their finishes; return the plain scans they take (R6).

        Repair credits with a result stand. The others are set aside, and the earliest repair start
        takes the pieces cleared for repair; the later ones go to the review list."""
        messages = self._mes_messages()
        Credit = self.env["mes.credit"].sudo()
        coupon = [("bundle_id", "=", bundle.id), ("operation_id", "=", operation.id)]
        starts = self.search(
            coupon + [("event_type", "=", "repair"), ("result", "in", list(REPAIR_JUDGED))],
            order="scan_time, id",
        ).filtered(lambda scan: scan.employee_id and scan.bundle_id.state != "cancelled")
        # A repair credit removed by a supervisor or QC stays removed: its start is ignored.
        removed = (
            Credit.with_context(active_test=False)
            .search(coupon + [("kind", "=", "repair"), ("removed", "=", True)])
            .start_scan_id
        )
        for scan in starts & removed:
            scan.write({"result": "ignored", "message": messages["removed"]})
        starts -= removed
        repairs = Credit.search(coupon + [("kind", "=", "repair")])
        decided = repairs.filtered(lambda credit: credit._mes_repair_decided())
        pending = (repairs - decided).filtered(lambda credit: credit.source == "scan")
        by_start = {credit.start_scan_id.id: credit for credit in repairs if credit.start_scan_id}
        free = Credit._mes_repair_clearance(bundle, operation, pending)
        held = Credit.browse()
        credit_of = {}
        for start in starts:
            credit = by_start.get(start.id, Credit.browse())
            if credit in decided:
                credit_of[start] = credit
            elif not held and free > 0:
                if credit:
                    if credit.qty != free:
                        credit.write({"qty": free})
                else:
                    credit = Credit.create(
                        {
                            "bundle_id": bundle.id,
                            "operation_id": operation.id,
                            "employee_id": start.employee_id.id,
                            "line_id": bundle.line_id.id,
                            "qty": free,
                            "kind": "repair",
                            "source": "scan",
                            "start_scan_id": start.id,
                            "date_start": start.scan_time,
                            "credit_date": Credit._mes_local_date(start.scan_time, bundle.company_id),
                        }
                    )
                held = credit
                credit_of[start] = credit
            else:
                credit_of[start] = Credit.browse()
        # Pending repair credits no start holds any more are archived.
        (pending - held).filtered("active").write({"active": False})

        # The workers' plain scans after their credited repair start are its finish (R6).
        plain = self.search(
            coupon
            + [
                ("event_type", "=", "scan"),
                ("result", "in", [*JUDGED, "repair_finish"]),
                ("employee_id", "in", starts.employee_id.ids),
            ],
            order="scan_time, id",
        )
        repeat = datetime.timedelta(seconds=bundle.company_id.mes_repeat_window_s)
        taken = self.browse()
        for start in starts:
            credit = credit_of[start]
            ok = bool(credit)
            vals = {
                "result": "repair_start" if ok else "review",
                "message": messages["repair_start" if ok else "repair_not_cleared"],
                "credit_id": credit.id,
            }
            if (start.result, start.message, start.credit_id) != (vals["result"], vals["message"], credit):
                start.write(vals)
            items = start._mes_review_items(states=("open", "resolved"))
            if ok:
                items.filtered(lambda item: item.review_type == "repair_not_cleared")._mes_resolve(
                    self.env._("Cleared for repair"), by_user=False
                )
            else:
                start._mes_open_review("repair_not_cleared")
                continue
            later = starts.filtered(
                lambda other, start=start: other.employee_id == start.employee_id
                and other.scan_time > start.scan_time
            )[:1]
            finish = self.browse()
            for scan in plain:
                if scan.employee_id != start.employee_id or scan.scan_time <= start.scan_time:
                    continue
                if later and scan.scan_time >= later.scan_time:
                    continue
                if not finish and scan.scan_time - start.scan_time > repeat:
                    finish, result = scan, "repair_finish"
                else:
                    result = "ignored"
                taken |= scan
                message = messages[result]
                if (scan.result, scan.message, scan.credit_id) != (result, message, credit):
                    scan.write({"result": result, "message": message, "credit_id": credit.id})
            if credit.source == "scan" and credit._mes_can_change():
                vals = {"finish_scan_id": finish.id, "date_finish": finish.scan_time if finish else False}
                if (credit.finish_scan_id, credit.date_finish) != (finish, vals["date_finish"]):
                    credit.write(vals)
        return taken

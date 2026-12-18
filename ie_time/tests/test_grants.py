# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged

from .common import D, IeTimeCommon

NOV_5 = D(2026, 11, 5)  # a Thursday: 480 minutes on the calendar
NOV_6 = D(2026, 11, 6)
NOV_7 = D(2026, 11, 7)  # a Saturday, also a working day


@tagged("post_install", "-at_install")
class TestGrants(IeTimeCommon):
    def setUp(self):
        super().setUp()
        self._start(D(2026, 9, 1))

    def _grants(self, user, grants):
        return self._as(user)["ie.offstandard"].browse(grants.ids)

    def test_codes_seeded(self):
        # caps are left to the IE, so they are not asserted: the instance's codes may carry some
        codes = self.env["ie.offstandard.code"].search([])
        for code in ("OS-01", "OS-02", "OS-03", "OS-04", "OS-06", "OS-07", "OS-08", "OS-09", "OS-10"):
            self.assertIn(code, codes.mapped("code"))
        self.assertNotIn("OS-05", codes.mapped("code"))

    def test_grant_records(self):
        # TC-TA-01, recording part
        first = self._request(self.worker_a, NOV_5, 25, "OS-01", note="Machine 12 down")
        self._request(self.worker_a, NOV_5, 20, "OS-03", note="No bundles")
        self.assertEqual(first.code_id, self._code("OS-01"))
        self.assertEqual(first.minutes, 25)
        self.assertEqual(first.note, "Machine 12 down")
        self.assertEqual(first.create_uid, self.ie_leader)
        self.assertEqual(first.state, "requested")
        self.assertEqual(first.period_id, self._period(NOV_5))
        # a request is a request, whatever the values say
        forced = self._as(self.ie_leader)["ie.offstandard"].create(
            {
                "employee_id": self.worker_a.id,
                "date": NOV_5,
                "code_id": self._code("OS-02").id,
                "minutes": 10,
                "state": "approved",
                "decided_by_id": self.ie_leader.id,
            }
        )
        self.assertEqual(forced.state, "requested")
        self.assertFalse(forced.decided_by_id)

    def test_approve(self):
        # TC-TA-01
        grants = self._request(self.worker_a, NOV_5, 25, "OS-01") | self._request(
            self.worker_a, NOV_5, 20, "OS-03"
        )
        self._approve(grants)
        self.assertEqual(set(grants.mapped("state")), {"approved"})
        self.assertEqual(grants.decided_by_id, self.approver)
        self.assertTrue(all(grants.mapped("decided_at")))

    def test_requester_edits_request(self):
        request = self._request(self.worker_a, NOV_5, 30)
        self._grants(self.ie_leader, request).minutes = 35
        other = self._request(self.worker_a, NOV_5, 10)
        self._grants(self.ie_leader, other).unlink()
        self.assertFalse(other.exists())
        with self.assertRaisesRegex(UserError, "requester"):
            self._grants(self.ie_leader_2, request).minutes = 40
        with self.assertRaisesRegex(UserError, "requester"):
            self._grants(self.ie_leader_2, request).unlink()
        self._grants(self.approver, request).minutes = 40
        self.assertEqual(request.minutes, 40)

    def test_approved_locked(self):
        # TC-TA-03
        grant = self._grant(self.worker_a, NOV_5, 40)
        with self.assertRaisesRegex(UserError, "send one back"):
            self._grants(self.ie_leader, grant).minutes = 50
        with self.assertRaises(UserError):
            self._grants(self.ie_leader, grant).unlink()
        with self.assertRaises(UserError):
            self._grants(self.approver, grant).minutes = 50
        with self.assertRaisesRegex(UserError, "Approve, Refuse and Send Back"):
            self._grants(self.ie_leader, grant).write({"state": "requested"})
        self._grants(self.approver, grant).action_ie_reset()
        self.assertEqual(grant.state, "requested")
        self.assertFalse(grant.decided_by_id or grant.decided_at)
        self._grants(self.ie_leader, grant).minutes = 50
        self.assertEqual(grant.minutes, 50)

    def test_refuse(self):
        # TC-TA-03
        request = self._request(self.worker_a, NOV_5, 30, "OS-02")
        action = self._grants(self.approver, request).action_ie_refuse()
        wizard = (
            self._as(self.approver)[action["res_model"]]
            .with_context(action["context"])
            .create({"reason": "Material arrived on time"})
        )
        self.assertEqual(wizard.grant_ids, self._grants(self.approver, request))
        wizard.action_confirm()
        self.assertEqual(request.state, "refused")
        self.assertEqual(request.refusal_reason, "Material arrived on time")
        self.assertEqual(request.decided_by_id, self.approver)
        with self.assertRaises(UserError):
            self._grants(self.ie_leader, request).unlink()

    def test_paid_minutes(self):
        # TC-TA-04: attendance complete for the day, A = 300
        self._attend(self.worker_a, NOV_5, 8, 12)
        self._attend(self.worker_a, NOV_5, 13, 14)
        self._period(NOV_5).sudo().attendance_through = NOV_5
        request = self._request(self.worker_a, NOV_5, 360, "OS-06")
        with self.assertRaisesRegex(UserError, r"360.*300"):
            self._approve(request)
        self.assertEqual(request.state, "requested")
        self._grants(self.ie_leader, request).minutes = 300
        self._approve(request)
        self.assertEqual(request.state, "approved")
        # attendance not yet complete for the day: the calendar's 480
        self._attend(self.worker_a, NOV_6, 8, 12)
        self._attend(self.worker_a, NOV_6, 13, 14)
        provisional = self._grant(self.worker_a, NOV_6, 360, "OS-06")
        self.assertEqual(provisional.state, "approved")

    def test_code_cap(self):
        # TC-TA-08
        self._code("OS-03").max_minutes = 120
        request = self._request(self.worker_a, NOV_5, 150, "OS-03")
        with self.assertRaisesRegex(UserError, "capped at 120"):
            self._approve(request)
        self._grants(self.ie_leader, request).minutes = 120
        self._approve(request)
        self.assertEqual(request.state, "approved")
        more = self._request(self.worker_a, NOV_5, 30, "OS-03")
        with self.assertRaisesRegex(UserError, "capped at 120"):
            self._approve(more)
        breakdown = self._grant(self.worker_a, NOV_5, 60, "OS-01")
        self.assertEqual(breakdown.state, "approved")
        outage = self._grant(self.worker_a, NOV_6, 480, "OS-04")
        self.assertEqual(outage.state, "approved")

    def test_batch_all_or_none(self):
        self._code("OS-03").max_minutes = 120
        batch = (
            self._request(self.worker_a, NOV_5, 30, "OS-01")
            | self._request(self.worker_a, NOV_5, 100, "OS-03")
            | self._request(self.worker_a, NOV_5, 50, "OS-03")
        )
        with self.assertRaises(UserError):
            self._approve(batch)
        self.assertEqual(set(batch.mapped("state")), {"requested"})

    def test_mrp_manager_not_approver(self):
        request = self._request(self.worker_a, NOV_5, 30)
        with self.assertRaises(AccessError):
            self._approve(request, user=self.mrp_manager)
        self.assertEqual(request.state, "requested")
        self._approve(request)
        self.assertEqual(request.state, "approved")

    def test_closed_period(self):
        # TC-TA-07
        october = self._grant(self.worker_a, D(2026, 10, 20), 30)
        november = self._request(self.worker_a, NOV_5, 30)
        self._close_through(D(2026, 9, 1), D(2026, 10, 1))
        with self.assertRaises(UserError):
            self._request(self.worker_a, D(2026, 10, 30), 30)
        with self.assertRaises(UserError):
            self._grants(self.ie_leader, november).date = D(2026, 10, 30)
        with self.assertRaises(UserError):
            self._grants(self.approver, october).action_ie_reset()
        with self.assertRaises(UserError):
            self._grants(self.approver, october).unlink()

    def test_before_start(self):
        with self.assertRaises(UserError):
            self._request(self.worker_a, D(2026, 8, 20), 30)

    def test_several_workers(self):
        workers = self.worker_a | self.worker_b | self.worker_x
        Grant = self.env["ie.offstandard"]

        def wizard(user, date):
            return self._as(user)["ie.offstandard.grant"].create(
                {
                    "employee_ids": [(6, 0, workers.ids)],
                    "date": date,
                    "code_id": self._code("OS-06").id,
                    "minutes": 20,
                }
            )

        wizard(self.ie_leader, NOV_5).action_confirm()
        requested = Grant.search([("employee_id", "in", workers.ids), ("date", "=", NOV_5)])
        self.assertEqual(len(requested), 3)
        self.assertEqual(set(requested.mapped("state")), {"requested"})
        wizard(self.approver, NOV_7).action_confirm_approve()
        approved = Grant.search([("employee_id", "in", workers.ids), ("date", "=", NOV_7)])
        self.assertEqual(set(approved.mapped("state")), {"approved"})
        self.assertEqual(len(approved), 3)
        # B already has 470 approved minutes on 6 November: 20 more is above the 480 paid
        self._grant(self.worker_b, NOV_6, 470, "OS-04")
        with self.assertRaises(UserError):
            wizard(self.approver, NOV_6).action_confirm_approve()
        others = Grant.search(
            [("employee_id", "in", (self.worker_a | self.worker_x).ids), ("date", "=", NOV_6)]
        )
        self.assertFalse(others)

    def test_access(self):
        grant = self._grant(self.worker_a, NOV_5, 30)
        env = self._as(self.ie_user)
        self.assertEqual(env["ie.offstandard"].browse(grant.id).minutes, 30)
        with self.assertRaises(AccessError):
            env["ie.offstandard"].create(
                {
                    "employee_id": self.worker_a.id,
                    "date": NOV_5,
                    "code_id": self._code("OS-01").id,
                    "minutes": 10,
                }
            )

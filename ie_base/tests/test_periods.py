# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime

from dateutil.relativedelta import relativedelta

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import D, IeBaseCommon


@tagged("post_install", "-at_install")
class TestPeriods(IeBaseCommon):
    def setUp(self):
        super().setUp()
        self._start(D(2026, 9, 1))
        self.Period = self.env["ie.period"]

    def test_periods_ahead(self):
        periods = self.Period.search([("company_id", "=", self.company.id)], order="date_from")
        last = self.company._ie_today().replace(day=1) + relativedelta(months=1)
        expected = []
        month = D(2026, 9, 1)
        while month <= last:
            expected.append(month)
            month += relativedelta(months=1)
        self.assertEqual(periods.mapped("date_from"), expected)
        self.assertEqual(periods[0].date_to, D(2026, 9, 30))
        self.assertEqual(periods[0].name, "2026-09")
        self.assertFalse(self.Period._ie_ensure_periods(self.company))

    def test_mode_from_parameter(self):
        mode = self._parameter("ie.mode")
        mode.version_ids = [Command.create({"date_from": D(2026, 11, 1), "value": "live"})]
        periods = self.Period.search([("company_id", "=", self.company.id)])
        periods._ie_refresh_mode()
        for period in periods:
            expected = "live" if period.date_from >= D(2026, 11, 1) else "shadow"
            self.assertEqual(period.mode, expected, period.name)

    def test_closed_dates(self):
        self.assertFalse(self.Period._ie_closed_through(self.company))
        self._set_state(D(2026, 9, 1), "closed")
        self._set_state(D(2026, 10, 1), "closed")
        self.assertEqual(self.Period._ie_closed_through(self.company), D(2026, 10, 31))
        self.assertTrue(self.Period._ie_closed_for_any(D(2026, 10, 15)))
        self.assertFalse(self.Period._ie_closed_for_any(D(2026, 11, 1)))

    def test_booking_rule(self):
        # TC-PER-03, rule part
        self._set_state(D(2026, 9, 1), "closed")
        self._set_state(D(2026, 10, 1), "closed")
        november = self._period(D(2026, 11, 1))
        self.assertEqual(self.Period._ie_booking(D(2026, 11, 5), self.company), (D(2026, 11, 5), november))
        self.assertEqual(self.Period._ie_booking(D(2026, 10, 31), self.company), (D(2026, 11, 1), november))
        before_start = self.Period._ie_booking(D(2026, 8, 20), self.company)
        self.assertFalse(before_start[0])
        self.assertFalse(before_start[1])
        tomorrow = self.company._ie_today() + datetime.timedelta(days=1)
        self.assertFalse(self.Period._ie_booking(tomorrow, self.company)[1])
        other = self.env["res.company"].create({"name": "IE Test Co Without Start"})
        self.assertFalse(self.Period._ie_booking(D(2026, 11, 5), other)[1])
        november.sudo().state = "closing"
        december = self._period(D(2026, 12, 1))
        self.assertEqual(self.Period._ie_booking(D(2026, 11, 5), self.company), (D(2026, 12, 1), december))

    def test_sam_versions_frozen(self):
        self._set_state(D(2026, 9, 1), "closed")
        self._set_state(D(2026, 10, 1), "closed")
        with self.assertRaises(UserError):
            self._version(self.m_placket, D(2026, 10, 15), 1.50, "standard_error")
        november = self._version(self.m_placket, D(2026, 11, 1), 1.55, "standard_error")
        with self.assertRaises(UserError):
            november.date_from = D(2026, 10, 20)
        with self.assertRaises(UserError):
            self.v_placket.sam = 1.45
        with self.assertRaises(UserError):
            self.v_placket.unlink()
        later = self._version(self.m_placket, D(2026, 11, 10), 1.60, "method_change")
        self.assertTrue(later.exists())

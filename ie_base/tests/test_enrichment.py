# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from ast import literal_eval

from odoo.tests import tagged

from .common import D, IeBaseCommon


@tagged("post_install", "-at_install")
class TestEnrichment(IeBaseCommon):
    def setUp(self):
        super().setUp()
        self._start(D(2026, 9, 1))

    def _credit_of(self, qty, operation, day, worker=None):
        bundle = self._new_bundle(qty)
        return self._scan_credit(worker or self.worker_a, operation, self._at(9, 0, day=day), bundle=bundle)

    def test_enriched(self):
        credit = self._credit_of("100", self.op_1, D(2026, 11, 5))
        self._enrich()
        self.assertEqual(credit.ie_method_id, self.m_placket)
        self.assertEqual(credit.ie_family_id, self.fam_placket)
        self.assertEqual(credit.ie_sam_version_id, self.v_placket)
        self.assertAlmostEqual(credit.ie_sam, 1.40)
        self.assertAlmostEqual(credit.ie_em_gross, 140.0)
        self.assertFalse(credit.ie_to_enrich)

    def test_sam_versions(self):
        # TC-EM-07
        october = self._credit_of("100", self.op_1, D(2026, 10, 30))
        november = self._credit_of("100", self.op_1, D(2026, 11, 5))
        self._enrich()
        self._close_through(D(2026, 9, 1), D(2026, 10, 1))
        self._version(self.m_placket, D(2026, 11, 1), 1.55, "standard_error")
        self.assertTrue(november.ie_to_enrich)
        self.assertFalse(october.ie_to_enrich)
        self._enrich()
        self.assertAlmostEqual(october.ie_em_gross, 140.0)
        self.assertAlmostEqual(november.ie_em_gross, 155.0)
        # Variant: a method change dated 20 November leaves the 5 November credit as it was.
        seam = self._credit_of("100", self.op_2, D(2026, 11, 5))
        self._enrich()
        self.assertAlmostEqual(seam.ie_em_gross, 60.0)
        self._version(self.m_seam, D(2026, 11, 20), 0.75, "method_change")
        self._enrich()
        self.assertAlmostEqual(seam.ie_em_gross, 60.0)

    def test_late_keeps_sam(self):
        # TC-EM-07: a late credit keeps the SAM of its credit date.
        self._close_through(D(2026, 9, 1), D(2026, 10, 1))
        self._version(self.m_placket, D(2026, 11, 1), 1.55, "standard_error")
        late = self._credit_of("100", self.op_1, D(2026, 10, 31))
        self.assertEqual(late.ie_date, D(2026, 11, 1))
        self._enrich()
        self.assertEqual(late.ie_sam_version_id, self.v_placket)
        self.assertAlmostEqual(late.ie_em_gross, 140.0)

    def test_flags(self):
        credit = self._credit_of("20", self.op_1, D(2026, 11, 5))
        seam = self._credit_of("20", self.op_2, D(2026, 11, 5))
        self._enrich()
        self.assertFalse(credit.ie_to_enrich)
        credit.sudo().write({"employee_id": self.worker_b.id})
        self.assertTrue(credit.ie_to_enrich)
        self._enrich()
        m_new = self.env["ie.method"].create(
            {"code": f"{self.prefix}-M3", "name": "Shoulder join, felled", "family_id": self.fam_seam.id}
        )
        self._version(m_new, D(2026, 1, 1), 0.70)
        self.op_2.ie_method_id = m_new
        self.assertTrue(seam.ie_to_enrich)
        self._enrich()
        self.assertEqual(seam.ie_method_id, m_new)
        self.assertAlmostEqual(seam.ie_em_gross, 14.0)
        self.m_placket.family_id = self.fam_seam
        self.assertTrue(credit.ie_to_enrich)
        self._enrich()
        self.assertEqual(credit.ie_family_id, self.fam_seam)

    def test_operation_without_method(self):
        self.op_2.ie_method_id = False
        credit = self._credit_of("20", self.op_2, D(2026, 11, 5))
        self._enrich()
        self.assertTrue(credit.ie_period_id)
        self.assertFalse(credit.ie_method_id)
        self.assertEqual(credit.ie_em_gross, 0.0)
        action = self.env.ref("ie_base.action_ie_credit_no_method")
        self.assertIn(credit, self.env["mes.credit"].search(literal_eval(action.domain)))

    def test_skips_closing_company(self):
        september = self._credit_of("20", self.op_1, D(2026, 9, 10))
        period = self._period(D(2026, 9, 1))
        self._ready_to_close(period)
        period.action_close()
        self._enrich()
        self.assertTrue(september.ie_to_enrich)
        self.env["mes.credit"]._ie_enrich(periods=period)
        self.assertFalse(september.ie_to_enrich)
        self.assertAlmostEqual(september.ie_em_gross, 28.0)

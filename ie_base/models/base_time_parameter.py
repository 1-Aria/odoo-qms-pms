# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command, api, models

# (code, name, type, starting value as text): technical design §5.5, spec §12.
IE_PARAMETERS = [
    ("ie.mode", "IE mode (shadow or live)", "string", "shadow"),
    ("ie.theta", "Threshold factor", "float", "0.70"),
    ("ie.theta_floor", "Threshold factor floor", "float", "0.30"),
    ("ie.k_def", "Defect deduction factor", "float", "1.0"),
    ("ie.k_learn", "Learner factor", "float", "1.20"),
    ("ie.leeway_cap", "Leeway cap (minutes per family)", "float", "2400"),
    ("ie.eff_min", "Efficiency criterion", "float", "0.80"),
    ("ie.dr_max", "Defect-rate limit", "float", "0.015"),
    ("ie.min_volume", "Minimum volume (minutes)", "float", "600"),
    ("ie.window_days", "Evaluation window (days)", "integer", "60"),
    ("ie.fails_to_lose", "Failures to lose a qualification", "integer", "2"),
    ("ie.lapse_days", "Lapse (days)", "integer", "180"),
    ("ie.grades", "Grade rules", "json", '[["G4", 6, 2], ["G3", 4, 1], ["G2", 2, 0]]'),
    (
        "ie.ramp_curves",
        "Ramp curves",
        "json",
        '{"R0": [], "R1": [0.75, 0.9], "R2": [0.5, 0.6875, 0.875], '
        '"R3": [0.4, 0.55, 0.7, 0.85, 0.95]}',
    ),
    ("ie.default_class", "Default ramp class", "string", "R1"),
    ("ie.repeat_days", "Repeat window (days)", "integer", "90"),
    ("ie.return_days", "Return window (days)", "integer", "365"),
    ("ie.run_break_days", "Run break (production days)", "integer", "2"),
    ("ie.bundle_cap", "Bundle-time cap (times standard)", "float", "3.0"),
    ("ie.combined_gap_min", "Combined-scan gap (minutes)", "float", "2.0"),
    ("ie.leader_grant_limit", "Leader grant limit (minutes per worker-day)", "float", "60"),
]


class BaseTimeParameter(models.Model):
    _inherit = "base.time.parameter"

    @api.model
    def _ie_missing_codes(self, company):
        codes = [code for code, _name, _type, _value in IE_PARAMETERS]
        existing = set(
            self.sudo()
            .search([("code", "in", codes), ("company_id", "=", company.id)])
            .mapped("code")
        )
        return [code for code in codes if code not in existing]

    @api.model
    def _ie_create_missing(self, company, date):
        """Create the company's missing IE parameters, dated on a date. Never changes one."""
        missing = set(self._ie_missing_codes(company))
        vals_list = [
            {
                "name": name,
                "code": code,
                "type": kind,
                "company_id": company.id,
                "country_id": company.country_id.id,
                "description": self.env._("Created by Start IE."),
                "version_ids": [Command.create({"date_from": date, "value": value})],
            }
            for code, name, kind, value in IE_PARAMETERS
            if code in missing
        ]
        self.sudo().create(vals_list)
        return [vals["code"] for vals in vals_list]

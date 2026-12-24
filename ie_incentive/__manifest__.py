# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "IE Incentive",
    "summary": "Industrial engineering bonus: thresholds with ramp-up, learner leeway and the monthly "
    "excess minutes payroll reads",
    "version": "18.0.4.0.0",
    "author": "1-Aria",
    "website": "https://github.com/1-Aria/odoo-qms-pms",
    "license": "AGPL-3",
    "category": "Manufacturing/Manufacturing",
    "depends": ["ie_skill"],
    "data": [
        "security/ir.model.access.csv",
        "security/ie_incentive_security.xml",
        "report/ie_worker_sheet_report.xml",
        "report/ie_worker_sheet_templates.xml",
        "views/ie_worker_day_views.xml",
        "views/ie_period_views.xml",
        "views/ie_worker_period_views.xml",
        "views/ie_incentive_report_views.xml",
        "views/ie_incentive_menus.xml",
    ],
    "installable": True,
}

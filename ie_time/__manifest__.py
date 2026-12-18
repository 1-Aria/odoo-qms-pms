# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "IE Time",
    "summary": "Industrial engineering time: off-standard grants, bundle minutes, worker-days and metrics",
    "version": "18.0.1.1.0",
    "author": "1-Aria",
    "website": "https://github.com/1-Aria/odoo-qms-pms",
    "license": "AGPL-3",
    "category": "Manufacturing/Manufacturing",
    "depends": ["ie_base", "hr_attendance_day"],
    "data": [
        "security/ie_time_groups.xml",
        "security/ir.model.access.csv",
        "security/ie_time_security.xml",
        "data/ie_offstandard_code_data.xml",
        "wizards/ie_offstandard_grant_views.xml",
        "wizards/ie_offstandard_refuse_views.xml",
        "views/ie_offstandard_views.xml",
        "views/ie_period_views.xml",
        "views/ie_time_menus.xml",
    ],
    "installable": True,
}

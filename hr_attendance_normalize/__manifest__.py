# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    "name": "HR Attendance Normalize",
    "summary": "Move scanned check-ins and check-outs to the shift start or end within set windows",
    "version": "18.0.1.1.0",
    "author": "1-Aria",
    "website": "https://github.com/1-Aria/odoo-qms-pms",
    "license": "AGPL-3",
    "category": "Human Resources/Attendances",
    "depends": [
        "hr_attendance",
    ],
    "data": [
        "views/res_config_settings_views.xml",
        "views/hr_attendance_views.xml",
    ],
    "installable": True,
}

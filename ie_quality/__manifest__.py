# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "IE Quality",
    "summary": "Industrial engineering quality: QC defects attributed to bundle operations, repairs, "
    "usage decisions, deductions on worker-days",
    "version": "18.0.5.0.0",
    "author": "1-Aria",
    "website": "https://github.com/1-Aria/odoo-qms-pms",
    "license": "AGPL-3",
    "category": "Manufacturing/Manufacturing",
    "depends": ["ie_time", "qms_quality_control", "quality_control_mrp_oca"],
    "data": [
        "security/ir.model.access.csv",
        "security/ie_quality_security.xml",
        "data/ie_quality_data.xml",
        "wizards/ie_defect_close_views.xml",
        "wizards/ie_repair_partial_views.xml",
        "wizards/ie_repair_record_views.xml",
        "views/ie_repair_views.xml",
        "views/ie_defect_attribution_views.xml",
        "views/qc_inspection_views.xml",
        "views/ie_worker_day_views.xml",
        "views/mes_credit_views.xml",
        "views/ie_quality_menus.xml",
    ],
    "installable": True,
}

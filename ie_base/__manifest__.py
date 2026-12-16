# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "IE Base",
    "summary": "Industrial engineering: master data and SAM, styles and lines, periods, parameters, "
    "credit booking and production runs",
    "version": "18.0.2.0.0",
    "author": "1-Aria",
    "website": "https://github.com/1-Aria/odoo-qms-pms",
    "license": "AGPL-3",
    "category": "Manufacturing/Manufacturing",
    "depends": ["mes_capture", "base_time_parameter_strict"],
    "data": [
        "security/ie_base_groups.xml",
        "security/ir.model.access.csv",
        "security/ie_base_security.xml",
        "data/ie_base_cron.xml",
        "wizards/ie_start_views.xml",
        "views/ie_master_data_views.xml",
        "views/ie_period_views.xml",
        "views/ie_parameter_views.xml",
        "views/mrp_routing_workcenter_views.xml",
        "views/mrp_workcenter_views.xml",
        "views/product_views.xml",
        "views/mes_credit_views.xml",
        "views/ie_menus.xml",
    ],
    "installable": True,
}

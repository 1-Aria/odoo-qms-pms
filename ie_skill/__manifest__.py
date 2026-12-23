# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "IE Skill",
    "summary": "Industrial engineering skill: family results from each period close, and worker grades "
    "decided by the IE",
    "version": "18.0.2.0.0",
    "author": "1-Aria",
    "website": "https://github.com/1-Aria/odoo-qms-pms",
    "license": "AGPL-3",
    "category": "Manufacturing/Manufacturing",
    "depends": ["ie_quality"],
    "data": [
        "security/ir.model.access.csv",
        "security/ie_skill_security.xml",
        "views/ie_skill_evaluation_views.xml",
        "views/ie_skill_family_views.xml",
        "views/ie_grade_decision_views.xml",
        "wizards/ie_grade_decide_views.xml",
        "views/ie_worker_period_views.xml",
        "views/ie_skill_menus.xml",
    ],
    "installable": True,
}

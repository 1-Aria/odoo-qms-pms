# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "MES Terminal",
    "summary": "Offline-first shop-floor scanning app at /mes/, for MES Capture",
    "version": "18.0.1.1.0",
    "author": "1-Aria",
    "website": "https://github.com/1-Aria/odoo-qms-pms",
    "license": "AGPL-3",
    "category": "Manufacturing/Manufacturing",
    "depends": ["mes_capture"],
    "data": [
        "report/mes_terminal_command_card.xml",
        "report/mes_terminal_command_card_templates.xml",
    ],
    "installable": True,
}

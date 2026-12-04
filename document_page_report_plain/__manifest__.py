# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    "name": "Document Page Report Plain",
    "summary": "Print knowledge pages without the company letterhead",
    "version": "18.0.1.0.0",
    "author": "1-Aria",
    "website": "https://github.com/1-Aria/odoo-qms-pms",
    "license": "AGPL-3",
    "category": "Knowledge Management",
    "depends": [
        "document_page",
    ],
    "data": [
        "data/report_paperformat.xml",
        "views/report_document_page.xml",
    ],
    "assets": {
        "web.report_assets_common": [
            "document_page_report_plain/static/src/scss/document_page_report_plain.scss",
        ],
    },
    "installable": True,
}

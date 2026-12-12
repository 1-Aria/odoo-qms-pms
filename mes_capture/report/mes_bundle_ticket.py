# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class ReportBundleTicket(models.AbstractModel):
    _name = "report.mes_capture.report_bundle_ticket"
    _description = "Bundle Ticket"

    @api.model
    def _get_report_values(self, docids, data=None):
        docs = self.env["mes.bundle"].browse(docids)
        docs._mes_check_printable()
        docs.filtered(lambda bundle: not bundle.printed_at).sudo().write(
            {"printed_at": fields.Datetime.now()}
        )
        return {"doc_ids": docids, "doc_model": "mes.bundle", "docs": docs}

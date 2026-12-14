# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import http
from odoo.http import request


class MesCaptureController(http.Controller):
    @http.route(
        "/mes/api/sync", type="json", auth="public", methods=["POST"], save_session=False
    )
    def sync(self, **params):
        # Thin on purpose: every check lives in mes.terminal._mes_sync_request (TD-56, TD-66).
        return request.env["mes.terminal"].sudo()._mes_sync_request(
            request.httprequest.remote_addr,
            request.httprequest.headers.get("Authorization"),
            params,
        )

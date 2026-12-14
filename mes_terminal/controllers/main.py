# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Serve the terminal app at /mes/.

Every file goes through a route without a file extension, so nginx's static-file rule never caches
it, and the routes open no database and no session (mes_terminal D1-D4).
"""

import os

from odoo import http
from odoo.http import request
from odoo.modules.module import get_manifest, get_module_path

MODULE = "mes_terminal"
SCRIPTS = ("store", "texts", "screen", "scanner", "sync", "app")
JAVASCRIPT = "text/javascript; charset=utf-8"
ASSETS = {name: (f"{name}.js", JAVASCRIPT) for name in SCRIPTS}
ASSETS["style"] = ("terminal.css", "text/css; charset=utf-8")
HEADERS = [
    ("Cache-Control", "no-cache"),
    ("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; connect-src 'self'"),
    ("Referrer-Policy", "no-referrer"),
]


def app_version():
    return get_manifest(MODULE)["version"]


def _read(filename):
    path = os.path.join(get_module_path(MODULE), "static", "src", filename)
    with open(path, encoding="utf-8") as file:
        return file.read()


def read_asset(name):
    """(content, mimetype) of a named asset, or None for any other name."""
    if name not in ASSETS:
        return None
    filename, mimetype = ASSETS[name]
    return _read(filename), mimetype


def shell():
    return _read("terminal.html").replace("{{VERSION}}", app_version())


def service_worker():
    return _read("sw.js").replace("{{VERSION}}", app_version())


class MesTerminalController(http.Controller):
    # Odoo's routing ignores trailing slashes, so this route also answers /mes; the app must live
    # at /mes/, the scope of its service worker (D2).
    @http.route("/mes/", type="http", auth="none", methods=["GET"], save_session=False)
    def mes_shell(self):
        if not request.httprequest.path.endswith("/"):
            return request.redirect("/mes/", code=302)
        return request.make_response(
            shell(), headers=HEADERS + [("Content-Type", "text/html; charset=utf-8")]
        )

    @http.route("/mes/sw", type="http", auth="none", methods=["GET"], save_session=False)
    def mes_service_worker(self):
        return request.make_response(
            service_worker(),
            headers=HEADERS
            + [("Content-Type", JAVASCRIPT), ("Service-Worker-Allowed", "/mes/")],
        )

    @http.route(
        "/mes/asset/<string:name>", type="http", auth="none", methods=["GET"], save_session=False
    )
    def mes_asset(self, name):
        asset = read_asset(name)
        if asset is None:
            return request.not_found()
        content, mimetype = asset
        return request.make_response(content, headers=HEADERS + [("Content-Type", mimetype)])

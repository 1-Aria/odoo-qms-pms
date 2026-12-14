/* License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl). */
/* Service worker of the terminal app (mes_terminal D16): the app starts and works offline. */
"use strict";
const VERSION = "{{VERSION}}";
const CACHE = "mes-terminal-" + VERSION;
const ASSETS = ["/mes/"].concat(
    ["style", "store", "texts", "screen", "scanner", "sync", "app"].map(
        (name) => "/mes/asset/" + name + "?v=" + VERSION
    )
);

self.addEventListener("install", (event) => {
    event.waitUntil(
        caches
            .open(CACHE)
            .then((cache) => cache.addAll(ASSETS))
            .then(() => self.skipWaiting())
    );
});

self.addEventListener("activate", (event) => {
    event.waitUntil(
        caches
            .keys()
            .then((keys) =>
                Promise.all(
                    keys
                        .filter((key) => key.startsWith("mes-terminal-") && key !== CACHE)
                        .map((key) => caches.delete(key))
                )
            )
            .then(() => self.clients.claim())
    );
});

self.addEventListener("fetch", (event) => {
    const url = new URL(event.request.url);
    // The sync call, and anything that is not the app's own files, always goes to the network.
    if (
        event.request.method !== "GET" ||
        url.origin !== self.location.origin ||
        url.pathname.startsWith("/mes/api/") ||
        !ASSETS.includes(url.pathname + url.search)
    ) {
        return;
    }
    event.respondWith(
        caches.open(CACHE).then(async (cache) => {
            const cached = await cache.match(event.request);
            const network = fetch(event.request)
                .then((response) => {
                    if (response.ok) {
                        cache.put(event.request, response.clone());
                    }
                    return response;
                })
                .catch(() => null);
            return cached || (await network) || Response.error();
        })
    );
});

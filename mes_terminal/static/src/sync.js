/* License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl). */
/* Sends the queue to Odoo and keeps settings, clock offset and reference set (mes_terminal D12). */
(function () {
    "use strict";
    const MES = (window.MES = window.MES || {});
    const BATCH = 200;
    const IDLE_MS = 5000;
    const MIN_RETRY_MS = 5000;
    const MAX_RETRY_MS = 300000;
    const PAUSE_MS = 600000; // after a refusal of the network or the token (MES-25)
    const PAUSING = ["network", "not_authorised"];

    let timer = null;
    let running = false;
    let retryMs = MIN_RETRY_MS;
    let batchLimit = BATCH;
    let lastRefresh = 0;
    let verified = false;

    function schedule(delay) {
        clearTimeout(timer);
        timer = setTimeout(run, Math.max(0, delay));
    }

    async function run() {
        if (running) {
            return;
        }
        running = true;
        const store = MES.store;
        let next = IDLE_MS;
        try {
            const token = await store.get("token");
            if (!token) {
                return;
            }
            const paused = await store.get("paused_code");
            if (paused) {
                const waited = Date.now() - ((await store.get("paused_at")) || 0);
                if (waited < PAUSE_MS) {
                    next = PAUSE_MS - waited;
                    return;
                }
            }
            const settings = (await store.get("settings")) || {};
            const unsent = await store.count();
            const refreshMs = (settings.refresh_min || 5) * 60000;
            if (!unsent && !paused && Date.now() - lastRefresh < refreshMs) {
                return;
            }
            const limit = Math.min(batchLimit, settings.max_events || BATCH);
            const events = await store.oldest(limit);
            const body = {
                jsonrpc: "2.0",
                method: "call",
                id: Date.now(),
                params: {
                    events,
                    queued_count: unsent,
                    app_version: MES.version,
                    reference_hash: await store.get("reference_hash"),
                },
            };
            const sent = Date.now();
            const response = await fetch("/mes/api/sync", {
                method: "POST",
                headers: { "Content-Type": "application/json", Authorization: "Bearer " + token },
                body: JSON.stringify(body),
                cache: "no-store",
                credentials: "omit",
            });
            const received = Date.now();
            if (!response.ok) {
                throw new Error("HTTP " + response.status);
            }
            const reply = await response.json();
            if (reply.error || !reply.result) {
                throw new Error("Odoo error");
            }
            const result = reply.result;
            if (result.refused) {
                if (PAUSING.includes(result.refused)) {
                    await store.set("paused_code", result.refused);
                    await store.set("paused_at", Date.now());
                    MES.app.onRefused(result.refused);
                    next = PAUSE_MS;
                } else {
                    // bad_request or too_many_events: send fewer at a time.
                    batchLimit = Math.max(1, Math.floor(limit / 2));
                    next = MIN_RETRY_MS;
                }
                return;
            }
            if (paused) {
                await store.set("paused_code", null);
                MES.app.onResumed();
            }
            batchLimit = BATCH;
            await store.ack((result.acks || []).map((ack) => ack.uuid).filter(Boolean));
            if (result.settings) {
                await store.set("settings", result.settings);
            }
            if (typeof result.server_time === "number") {
                await store.set("clock_offset_ms", Math.round(result.server_time - (sent + received) / 2));
                verified = true;
            }
            if (result.reference) {
                await store.set("reference", result.reference);
            }
            if (result.reference_hash) {
                await store.set("reference_hash", result.reference_hash);
            }
            await store.set("last_sync_at", received);
            lastRefresh = received;
            retryMs = MIN_RETRY_MS;
            MES.app.onSynced();
            next = (await store.count()) ? 200 : IDLE_MS;
        } catch (error) {
            MES.app.onOffline();
            next = retryMs;
            retryMs = Math.min(retryMs * 2, MAX_RETRY_MS);
        } finally {
            running = false;
            schedule(next);
            MES.app.refreshStatus();
        }
    }

    MES.sync = {
        start() {
            schedule(0);
        },
        now() {
            schedule(0);
        },
        /* Whether this page has synced at least once since it loaded (MES §5.5). */
        verified() {
            return verified;
        },
    };
})();

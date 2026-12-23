/* License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl). */
/* The terminal's rules: setup, identity, coupons, undo, status (mes_terminal D8-D14, R2-R4). */
(function () {
    "use strict";
    const MES = (window.MES = window.MES || {});
    const store = () => MES.store;
    const screen = () => MES.screen;
    const state = {
        worker: null,
        lastActivity: 0,
        day: null,
        online: false,
        undoTimer: null,
        repairArmed: false, // the next coupon is a repair (R2)
    };

    function today() {
        const now = new Date();
        return [now.getFullYear(), now.getMonth() + 1, now.getDate()].join("-");
    }

    async function settings() {
        return (await store().get("settings")) || {};
    }

    async function isSetUp() {
        return Boolean(await store().get("token"));
    }

    function newEvent(fields) {
        return Object.assign({ uuid: crypto.randomUUID(), device_time: Date.now() }, fields);
    }

    async function clockFields() {
        return {
            clock_offset_ms: (await store().get("clock_offset_ms")) || 0,
            clock_verified: MES.sync.verified(),
        };
    }

    function setRepairArmed(armed) {
        state.repairArmed = armed;
        screen().repairButton(Boolean(state.worker), armed);
    }

    async function checkIdentity() {
        if (!state.worker) {
            return;
        }
        const timeoutMs = ((await settings()).identity_timeout_min || 120) * 60000;
        if (Date.now() - state.lastActivity > timeoutMs || today() !== state.day) {
            state.worker = null;
            setRepairArmed(false);
            screen().prompt();
        }
    }

    async function setup(data) {
        if (data.url !== window.location.origin || !data.token || !data.terminal) {
            screen().message("wrong_server", {}, "error");
            return;
        }
        await store().set("terminal_id", data.terminal);
        await store().set("token", data.token);
        await store().set("paused_code", null);
        screen().notice(null);
        screen().message("set_up", { id: data.terminal }, "ok");
        MES.sync.now();
    }

    async function badge(value) {
        const reference = (await store().get("reference")) || {};
        const row = (reference.employees || []).find((employee) => employee[0] === value);
        state.worker = { badge: value, name: row ? row[1] : null };
        state.lastActivity = Date.now();
        state.day = today();
        setRepairArmed(false);
        screen().showWorker(state.worker.name || MES.t("unknown_badge", { badge: value }));
        screen().message("scan_coupon", {}, "badge");
    }

    /* The Repair key or the MES-REPAIR card: the next coupon is a repair; again cancels (R2). */
    async function armRepair() {
        await checkIdentity();
        if (!state.worker) {
            screen().message("badge_first", {}, "error");
            return;
        }
        setRepairArmed(!state.repairArmed);
        if (state.repairArmed) {
            screen().message("repair_armed", {}, "repair");
        } else {
            screen().message("repair_cancelled", {}, "soft");
        }
    }

    /* What the screen says about a coupon, before Odoo judges it (D10, R4). */
    async function feedback(code, now, repair) {
        const reference = (await store().get("reference")) || {};
        const match = /^M(\d+)-(\d+)$/.exec(code);
        const bundleId = Number(match[1]);
        const operationId = Number(match[2]);
        const bundle = (reference.bundles || []).find((row) => row[0] === bundleId);
        const routing = bundle ? (reference.routings || {})[bundle[4]] || [] : [];
        const operation = routing.find((row) => row[0] === operationId);
        if (!operation) {
            return ["unknown_ticket", {}, "warn"];
        }
        const name = state.worker.name || state.worker.badge;
        const label = operation[1] + ". " + operation[2];
        if (repair) {
            return ["repair_started", { name, style: bundle[2], operation: label }, "repair"];
        }
        const repeatMs = ((await settings()).repeat_window_s || 30) * 1000;
        const scans = (await store().recentFor(code))
            .filter((scan) => !scan.undone)
            .sort((a, b) => a.device_time - b.device_time);
        // As Odoo does, a worker's plain scans after their own repair start belong to the repair.
        const startsBefore = (badgeCode, time) =>
            scans.filter((scan) => scan.repair && scan.badge === badgeCode && scan.device_time < time);
        const repairStart = startsBefore(state.worker.badge, now).pop();
        if (repairStart) {
            const since = (time) => time - repairStart.device_time;
            const finished = scans.some(
                (scan) =>
                    !scan.repair && scan.badge === state.worker.badge && since(scan.device_time) > repeatMs
            );
            if (finished || since(now) <= repeatMs) {
                return ["already", {}, "soft"];
            }
            const minutes = Math.round(since(now) / 60000);
            return ["repair_finished", { name, operation: operation[2], minutes }, "ok"];
        }
        const history = scans.filter(
            (scan) => !scan.repair && !startsBefore(scan.badge, scan.device_time).length
        );
        if (history.length) {
            const first = history[0];
            if (first.badge !== state.worker.badge) {
                return ["taken", { name: first.name || first.badge }, "warn"];
            }
            if (history.length > 1 || now - first.device_time <= repeatMs) {
                return ["already", {}, "soft"];
            }
            const minutes = Math.round((now - first.device_time) / 60000);
            return ["finished", { name, operation: operation[2], minutes }, "ok"];
        }
        return [
            "started",
            { name, style: bundle[2], operation: label, qty: bundle[3] },
            "ok",
        ];
    }

    async function coupon(code) {
        await checkIdentity();
        if (!state.worker) {
            screen().message("badge_first", {}, "error");
            return;
        }
        const repair = state.repairArmed;
        setRepairArmed(false);
        const type = repair ? "repair" : "scan";
        const event = newEvent(
            Object.assign({ type, badge: state.worker.badge, coupon: code }, await clockFields())
        );
        const [key, params, tone] = await feedback(code, event.device_time, repair);
        await store().enqueue(event);
        await store().remember({
            uuid: event.uuid,
            coupon: code,
            badge: event.badge,
            name: state.worker.name,
            device_time: event.device_time,
            repair,
            undone: false,
        });
        state.lastActivity = event.device_time;
        screen().message(key, params, tone);
        const undoMs = ((await settings()).undo_window_s || 60) * 1000;
        screen().undoButton(true);
        clearTimeout(state.undoTimer);
        state.undoTimer = setTimeout(() => screen().undoButton(false), undoMs);
        refreshStatus();
        MES.sync.now();
    }

    async function undo() {
        const undoMs = ((await settings()).undo_window_s || 60) * 1000;
        const last = await store().lastCoupon();
        if (!last || last.undone || Date.now() - last.device_time > undoMs) {
            screen().message("nothing_to_undo", {}, "soft");
            screen().undoButton(false);
            return;
        }
        const event = newEvent(
            Object.assign({ type: "undo", undo_uuid: last.uuid, badge: last.badge }, await clockFields())
        );
        await store().enqueue(event);
        await store().markUndone(last.uuid);
        screen().message("undone", {}, "ok");
        screen().undoButton(false);
        refreshStatus();
        MES.sync.now();
    }

    async function onRead(read) {
        if (read.kind === "setup") {
            return setup(read.value);
        }
        if (read.kind === "invalid") {
            screen().message("invalid", {}, "error");
            return;
        }
        if (!(await isSetUp())) {
            screen().message("not_set_up", {}, "error");
            return;
        }
        if (read.kind === "undo") {
            return undo();
        }
        if (read.kind === "repair") {
            return armRepair();
        }
        if (read.kind === "badge") {
            return badge(read.value);
        }
        return coupon(read.value);
    }

    async function refreshStatus() {
        const unsent = await store().count();
        const oldest = await store().oldestTime();
        const warnMs = ((await settings()).queue_warn_min || 240) * 60000;
        const oldHours = oldest && Date.now() - oldest > warnMs ? Math.round(warnMs / 3600000) : 0;
        screen().status({
            online: state.online,
            unsent,
            lastSync: await store().get("last_sync_at"),
            oldHours,
        });
    }

    async function init() {
        MES.version = document.documentElement.dataset.version;
        await store().open();
        await store().prune(2);
        if ("serviceWorker" in navigator) {
            navigator.serviceWorker.register("/mes/sw", { scope: "/mes/" }).catch(() => {});
        }
        document.getElementById("undo").addEventListener("click", () => {
            isSetUp().then((setUp) => setUp && undo());
        });
        document.getElementById("repair").addEventListener("click", () => {
            isSetUp().then((setUp) => setUp && armRepair());
        });
        MES.scanner.start((read) => {
            onRead(read).catch(() => screen().message("invalid", {}, "error"));
        });
        screen().prompt();
        screen().undoButton(false);
        setRepairArmed(false);
        if (!(await isSetUp())) {
            screen().notice("not_set_up");
        } else {
            const paused = await store().get("paused_code");
            if (paused) {
                screen().notice("refused", { code: paused });
            }
        }
        setInterval(() => {
            checkIdentity();
            refreshStatus();
        }, 10000);
        await refreshStatus();
        MES.sync.start();
    }

    MES.app = {
        refreshStatus,
        onSynced() {
            state.online = true;
        },
        onOffline() {
            state.online = false;
        },
        onRefused(code) {
            state.online = true;
            screen().notice("refused", { code });
        },
        onResumed() {
            screen().notice(null);
        },
    };

    document.addEventListener("DOMContentLoaded", () => {
        init();
    });
})();

/* License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl). */
/* What the worker sees and hears (mes_terminal D13, D15). */
(function () {
    "use strict";
    const MES = (window.MES = window.MES || {});
    const SOUNDS = {
        badge: { freqs: [880], length: 0.08, volume: 0.2 },
        ok: { freqs: [660, 990], length: 0.1, volume: 0.25 },
        repair: { freqs: [880], length: 0.08, volume: 0.2 },
        soft: { freqs: [520], length: 0.06, volume: 0.1 },
        warn: { freqs: [330, 330], length: 0.15, volume: 0.3 },
        error: { freqs: [180], length: 0.45, volume: 0.35, type: "square" },
    };
    let audio = null;

    function el(id) {
        return document.getElementById(id);
    }

    function play(tone) {
        const sound = SOUNDS[tone];
        if (!sound) {
            return;
        }
        try {
            audio = audio || new (window.AudioContext || window.webkitAudioContext)();
            if (audio.state === "suspended") {
                audio.resume();
            }
            let at = audio.currentTime;
            for (const freq of sound.freqs) {
                const oscillator = audio.createOscillator();
                const gain = audio.createGain();
                oscillator.type = sound.type || "sine";
                oscillator.frequency.value = freq;
                gain.gain.value = sound.volume;
                oscillator.connect(gain).connect(audio.destination);
                oscillator.start(at);
                oscillator.stop(at + sound.length);
                at += sound.length + 0.04;
            }
        } catch (error) {
            // No sound is not a reason to stop scanning.
        }
    }

    function pad(number) {
        return String(number).padStart(2, "0");
    }

    MES.screen = {
        showWorker(text) {
            const worker = el("worker");
            worker.textContent = text;
            worker.classList.remove("prompt");
        },
        prompt() {
            const worker = el("worker");
            worker.textContent = MES.t("scan_badge");
            worker.classList.add("prompt");
        },
        message(key, params, tone) {
            const message = el("message");
            message.textContent = key ? MES.t(key, params) : "";
            message.className = "message" + (tone ? " tone-" + tone : "");
            play(tone);
        },
        undoButton(visible) {
            const button = el("undo");
            button.textContent = MES.t("undo_button");
            button.hidden = !visible;
        },
        /* Lit while the next coupon is a repair, whatever message is on screen. */
        repairButton(visible, armed) {
            const button = el("repair");
            button.textContent = MES.t("repair_button");
            button.hidden = !visible;
            button.classList.toggle("armed", Boolean(armed));
        },
        notice(key, params) {
            const notice = el("notice");
            notice.hidden = !key;
            notice.textContent = key ? MES.t(key, params) : "";
        },
        status({ online, unsent, lastSync, oldHours }) {
            const onlineEl = el("status-online");
            onlineEl.textContent = MES.t(online ? "online" : "offline");
            onlineEl.className = online ? "online" : "offline";
            el("status-unsent").textContent = MES.t("unsent", { count: unsent });
            const time = lastSync ? new Date(lastSync) : null;
            el("status-sync").textContent = time
                ? MES.t("last_sync", { time: pad(time.getHours()) + ":" + pad(time.getMinutes()) })
                : "";
            el("status-warning").textContent = oldHours ? MES.t("old_unsent", { hours: oldHours }) : "";
        },
    };
})();

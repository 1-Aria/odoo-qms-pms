/* License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl). */
/* Reads the HID scanner as keyboard input and tells codes apart (mes_terminal D7). */
(function () {
    "use strict";
    const MES = (window.MES = window.MES || {});
    // The pattern of mes_capture's _mes_parse_coupon; reads are upper-cased before use.
    const COUPON_RE = /^M\d{1,9}-\d{1,9}$/i;
    // Core's Badge ID rule: letters and digits, at most 18.
    const BADGE_RE = /^[A-Za-z0-9]{1,18}$/;
    const UNDO_CODE = "MES-UNDO";
    const REPAIR_CODE = "MES-REPAIR";
    // A longer pause between keys starts a new read, so typing by hand rarely forms a code.
    const GAP_MS = 300;

    function classify(raw) {
        const value = raw.trim();
        if (value.startsWith("{")) {
            try {
                const data = JSON.parse(value);
                if (data && data.mes === 1) {
                    return { kind: "setup", value: data };
                }
            } catch (error) {
                // Not a setup code.
            }
            return { kind: "invalid", value };
        }
        if (value.toUpperCase() === UNDO_CODE) {
            return { kind: "undo", value: UNDO_CODE };
        }
        if (value.toUpperCase() === REPAIR_CODE) {
            return { kind: "repair", value: REPAIR_CODE };
        }
        if (COUPON_RE.test(value)) {
            return { kind: "coupon", value: value.toUpperCase() };
        }
        if (BADGE_RE.test(value)) {
            return { kind: "badge", value };
        }
        return { kind: "invalid", value };
    }

    MES.scanner = {
        classify,
        start(onRead) {
            let buffer = "";
            let last = 0;
            document.addEventListener("keydown", (event) => {
                const now = Date.now();
                if (now - last > GAP_MS) {
                    buffer = "";
                }
                last = now;
                if (event.key === "Enter") {
                    event.preventDefault();
                    const raw = buffer;
                    buffer = "";
                    if (raw) {
                        onRead(classify(raw));
                    }
                } else if (event.key.length === 1) {
                    event.preventDefault();
                    buffer += event.key;
                }
            });
        },
    };
})();

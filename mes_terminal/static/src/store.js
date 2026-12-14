/* License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl). */
/* IndexedDB stores of the terminal (mes_terminal D6): config, queue, recent. */
(function () {
    "use strict";
    const MES = (window.MES = window.MES || {});
    const DB_NAME = "mes_terminal";
    let dbPromise = null;

    function open() {
        if (!dbPromise) {
            dbPromise = new Promise((resolve, reject) => {
                const request = indexedDB.open(DB_NAME, 1);
                request.onupgradeneeded = () => {
                    const db = request.result;
                    db.createObjectStore("config");
                    const queue = db.createObjectStore("queue", { keyPath: "uuid" });
                    queue.createIndex("device_time", "device_time");
                    const recent = db.createObjectStore("recent", { keyPath: "uuid" });
                    recent.createIndex("coupon", "coupon");
                    recent.createIndex("device_time", "device_time");
                };
                request.onsuccess = () => resolve(request.result);
                request.onerror = () => reject(request.error);
            });
        }
        return dbPromise;
    }

    function done(request) {
        return new Promise((resolve, reject) => {
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
    }

    async function store(name, mode) {
        const db = await open();
        return db.transaction(name, mode).objectStore(name);
    }

    /* Walk an index with a cursor; visit(value, cursor) returns false to stop. */
    async function walk(name, mode, indexName, range, direction, visit) {
        const index = (await store(name, mode)).index(indexName);
        return new Promise((resolve, reject) => {
            const request = index.openCursor(range, direction);
            request.onsuccess = () => {
                const cursor = request.result;
                if (cursor && visit(cursor.value, cursor) !== false) {
                    cursor.continue();
                } else {
                    resolve();
                }
            };
            request.onerror = () => reject(request.error);
        });
    }

    MES.store = {
        open,
        async get(key) {
            const value = await done((await store("config", "readonly")).get(key));
            return value === undefined ? null : value;
        },
        async set(key, value) {
            return done((await store("config", "readwrite")).put(value, key));
        },
        async enqueue(event) {
            return done((await store("queue", "readwrite")).put(event));
        },
        async oldest(limit) {
            const events = [];
            await walk("queue", "readonly", "device_time", null, "next", (value) => {
                events.push(value);
                return events.length < limit;
            });
            return events;
        },
        async ack(uuids) {
            const queue = await store("queue", "readwrite");
            await Promise.all(uuids.map((uuid) => done(queue.delete(uuid))));
        },
        async count() {
            return done((await store("queue", "readonly")).count());
        },
        async oldestTime() {
            const events = await this.oldest(1);
            return events.length ? events[0].device_time : null;
        },
        async remember(scan) {
            return done((await store("recent", "readwrite")).put(scan));
        },
        async recentFor(coupon) {
            return done((await store("recent", "readonly")).index("coupon").getAll(coupon));
        },
        async lastCoupon() {
            let last = null;
            await walk("recent", "readonly", "device_time", null, "prev", (value) => {
                last = value;
                return false;
            });
            return last;
        },
        async markUndone(uuid) {
            await walk("recent", "readwrite", "device_time", null, "prev", (value, cursor) => {
                if (value.uuid !== uuid) {
                    return true;
                }
                cursor.update(Object.assign({}, value, { undone: true }));
                return false;
            });
        },
        async prune(days) {
            const cutoff = Date.now() - days * 86400000;
            await walk("recent", "readwrite", "device_time", IDBKeyRange.upperBound(cutoff), "next", (value, cursor) => {
                cursor.delete();
                return true;
            });
        },
    };
})();

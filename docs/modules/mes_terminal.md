# mes_terminal

The shop-floor terminal of the IE-MES suite: an offline-first web app at `/mes/` that workers scan at.
- **Scans** a badge, then coupons, with a keyboard-wedge (HID) scanner. One rule for every terminal: the badge holds
  until another badge, the terminal's idle time or the day change (MES-04, MES-11).
- **Keeps** every scan in the browser's IndexedDB and sends it to `mes_capture`'s sync route when it can (MES-05).
- **Confirms** each scan at once from the reference set, with a sound and a colour, whether online or not (MES-06).
- **Undoes** the last scan within the undo window (MES-12).
- **Is set up** by scanning the terminal's setup code (MES-15).

It holds no data of its own in Odoo. Odoo receives, judges and stores (`mes_capture`); the terminal records and
forwards (MES-02).

Design: `docs/IE-MES/IE_Technical_Design_v1.0.md` §4 and `docs/IE-MES/MES_Specification_v0.1.md` §5 (the behaviour
of record). The sync route, its refusal codes, the reference set and the settings it sends are `mes_capture`'s
(`docs/modules/mes_capture.md`, D26–D28).

## Steps

| # | Scope | Status | Result |
|---|---|---|---|
| 1 | The app: shell, service worker, IndexedDB stores, setup, scanner input, identity, local feedback, queue and sync loop, clock offset, undo, warnings, refusals. The routes serving it. The command card. Python tests of the asset map; manual checks on a device | code installed; device checks pending | 2026-12-14: scripts checked with `node --check`. `-i` with tests: `exit=0`, 5 tests. Routes checked with `curl` inside the container: `/mes` → 302 to `/mes/`; `/mes/` 200, HTML, `Cache-Control: no-cache` and the security policy; `/mes/sw` 200 with `Service-Worker-Allowed: /mes/`; `/mes/asset/app` 200; `/mes/asset/nothing` 404. The manual device checks wait for the terminal hardware |
| 1.1 | **Repair scans** (MES-26, `mes_capture` step 2.2): the *Repair* key and the `MES-REPAIR` code arm the next coupon as a repair, sent as a `repair` event; local feedback for repair starts and finishes; the command card gains the *Repair* card; five texts. `18.0.1.1.0`. Tests (3 new, 1 changed) | code installed; card and device checks pending | 2026-12-23, `-u` with tests: `exit=0`, 8 tests, at install. Before it, the scanner and app scripts were run outside a browser with simulated storage and clock, 31 checks passed. Three points amended with Peter's agreement: the repeat window after a repair start (R4), the lit key (R2), one amber tone (R2, R4) |
| 2 | The sync test V5 (technical design §14.3): a script outside `addons/` sends a synthetic day of 4,000 scans from several terminals at once, in batches; it measures throughput with `workers = 2` and checks the outcome equals the same scans sent in order | planned | |
| 3 | Export of the unsent queue to a file (MES-14), with `mes_capture` step 3 | later | |

## Decisions agreed

All agreed by Peter on 2026-12-14, as recommended, and recorded in the MES specification (MES-12 amended, MES-24, MES-25, §5.3) and the technical design (§4.2, TD-OPEN-10).

| # | Subject | Agreed as |
|---|---|---|
| Q1 | **How the app runs on a device** | In a browser in kiosk mode (Chromium `--kiosk` on the Debian PCs), opened on `/mes/`. No web-app manifest or installation: the service worker alone makes the app start and work offline, and installation adds icon and manifest requirements without changing behaviour. The device setup (kiosk, sounds allowed, keyboard layout) is setup, listed in `readme/USAGE.md` |
| Q2 | **How a worker undoes a scan** | A large *Undo* button on screen, shown during the undo window after a coupon, and a printed command card whose code `MES-UNDO` the scanner reads like any coupon. A station with only a scanner can then undo too. The code cannot be a badge (a badge has no hyphen) or a coupon |
| Q3 | **Camera scanning** | None. The scanners are USB (HID) and read 1D and 2D codes, including the setup QR (Peter, 2026-12-14) |
| Q4 | **The finish confirmation** | "Finished: *operation* · *minutes*" without the standard minutes MES §5.3 shows: the standard is IE's SAM, which the reference set does not carry. `ie_base` can add it to the reference set later |
| Q5 | **After a refusal** (`network`, `not_authorised`) | The terminal stops syncing, keeps scanning into its queue, and shows "Terminal not authorised: call a supervisor" with the code. It tries again every 10 minutes and at once when a setup code is scanned. `bad_request` and `too_many_events` halve the batch and retry |
| Q6 | **The screens' Vietnamese texts** | The drafts in *Texts* below, for Peter to correct |

## Decisions

| # | Decision |
|---|---|
| D1 | **Routes, not static files.** Every file of the app is served by a route without a file extension, so nginx's static-file rule (`location ~* \.(…js|css|…)$`, cached publicly for 60 minutes with a 30-day expiry, `images/odoo/nginx.conf`) never applies (technical design TD-66). Odoo's own `/mes_terminal/static/…` URLs are not used. Responses carry `Cache-Control: no-cache`, so the service worker decides what is cached. |
| D2 | **The app lives at `/mes/`,** with the trailing slash, because a service worker served at `/mes/sw` controls only URLs starting with `/mes/`. `GET /mes` redirects there. |
| D3 | **No database for the app's files:** the routes are `auth="none"`, so serving the app opens no database cursor and no session (`save_session=False`). Only the sync route (`mes_capture`) touches the database. |
| D4 | **Security headers** on the app's responses: `Content-Security-Policy: default-src 'self'; img-src 'self' data:; connect-src 'self'` (no inline script, no third-party content), and `Referrer-Policy: no-referrer`. The token never appears in a URL: it travels only in the `Authorization` header of the sync call (TD-56). |
| D5 | **Plain JavaScript,** classic scripts sharing one global `window.MES`, no build step and no dependency on Odoo's web client (TD-OPEN-10, settled here). Six scripts: `store`, `texts`, `screen`, `scanner`, `sync`, `app`, loaded in that order by the shell. |
| D6 | **Storage** (IndexedDB database `mes_terminal`, version 1):<br>• `config` (key-value): `terminal_id`, `token`, `settings`, `clock_offset_ms`, `reference`, `reference_hash`, `last_sync_at`, `paused_code`, `paused_at`;<br>• `queue` (key `uuid`, index `device_time`): events not yet acknowledged;<br>• `recent` (key `uuid`, index `coupon`): this device's scans of the last 2 days, for local feedback and undo.<br>The token stays in the device's storage, out of reach on a kiosk device (MES-18). The current worker is kept in memory only: a reload of the page asks for the badge again. |
| D7 | **Reading the scanner.** Keyboard events anywhere on the page are collected into a buffer; `Enter` ends a read; a gap of more than 300 ms between keys starts a new buffer, so typing by hand rarely forms a code. A read is:<br>• a **setup code** when it starts with `{` and parses as JSON with `"mes": 1`;<br>• the **undo command** when it equals `MES-UNDO` (any case);<br>• a **coupon** when it matches `^M\d{1,9}-\d{1,9}$` without regard to case, kept in upper case (the pattern of `mes_capture`'s `_mes_parse_coupon`);<br>• otherwise a **badge** when it is 1–18 letters and digits (core's Badge ID rule, `odoo/addons/hr/models/hr_employee.py:441-446`);<br>• otherwise *Unreadable code*, with the error tone. |
| D8 | **Identity** (MES-04, MES-11): a badge sets the identity and its time. It clears when another badge replaces it, when the terminal's `identity_timeout_min` passes without any scan, or when the device's local date changes. A timer checks every 10 seconds, and before each coupon. |
| D9 | **A coupon** without an identity is refused on screen (*Scan your badge first*) and not saved. With an identity it is always saved: an event `{uuid, type: "scan", badge, coupon, device_time, clock_offset_ms, clock_verified}` goes into `queue` and `recent`, whatever the screen says (MES-06). `uuid` is `crypto.randomUUID()`; `device_time` is `Date.now()` in milliseconds. |
| D10 | **Local feedback** (MES §5.3), from the reference set and `recent`:<br>• bundle not in the reference set, or operation not in its routing → *Unknown ticket, saved for checking*, amber;<br>• the coupon started on this device by another worker → *Started by name, saved for checking*, amber;<br>• the same worker within the repeat window of their start → *Already scanned*, soft beep;<br>• the same worker after it → *Finished: operation · minutes* (Q4), green;<br>• otherwise → *name — Started: style · operation · quantity*, green.<br>Odoo makes the final judgement (`mes_capture` D19); the screen never waits for it. |
| D11 | **Undo** (MES-12): the *Undo* button, or the `MES-UNDO` code, cancels this device's last coupon scan when it is less than `undo_window_s` old on the device clock and not already undone. It queues `{uuid, type: "undo", undo_uuid, badge, device_time, clock_offset_ms, clock_verified}` and marks the scan undone in `recent`. Otherwise *Nothing to undo*. The button shows only during the window. |
| D12 | **The sync loop:**<br>• **When:** every 5 seconds while `queue` has events, and every `refresh_min` minutes to refresh the reference set; at once after a setup code.<br>• **What:** the oldest events first, at most `min(200, max_events)`, with `app_version`, `queued_count` and `reference_hash`, as a JSON-RPC call to `/mes/api/sync` with `Authorization: Bearer <token>`.<br>• **Reply:** acknowledged events leave `queue`; `settings` and `server_time` are stored; `reference` replaces the stored one when present.<br>• **Clock offset:** `server_time − (sent + received) / 2`, in milliseconds. Scans made before the first successful sync since the page loaded carry `clock_verified: false` (MES §5.5).<br>• **Failures** (no network, HTTP error, JSON-RPC error): retry after 5 s, doubling to at most 5 minutes; the queue is kept.<br>• **Refusals:** as Q5. |
| D13 | **The status bar** always shows: online or offline, the number of unsent scans, the time of the last sync, and a warning when the oldest unsent scan is older than `queue_warn_min` (MES §5.4). |
| D14 | **Setup** (MES-15): a setup code is accepted at any time. Its `url` must equal the page's origin, or it is refused (*This code is for another server*). The terminal ID and token are stored, a pause is lifted, and a sync starts at once. Scans already queued are kept and sent with the new token. |
| D15 | **Sounds** come from the Web Audio API, generated in the browser: a short beep (badge), a rising two-tone (started, finished), a soft beep (already scanned), a low double tone (amber), a buzz (refused). No sound files. Browsers start audio only after a user gesture; scanner keystrokes count as one, and the kiosk flag of Q1 removes the limit. |
| D16 | **The service worker** caches the shell and its assets under a cache named after the module version. Requests for them are answered from the cache, then refreshed from the network. It never touches `/mes/api/`. A new module version changes the worker's script, so browsers install it and drop the old cache. |
| D17 | **What the app never does** (technical design §4.3): read anything but the reference set; send anything but scan and undo events; connect to the database; need the network to accept a scan. |

## Step 1.1: repair scans (MES-26)

| # | Decision |
|---|---|
| R1 | **The code.** `scanner.js` reads `MES-REPAIR` (any case) as `{kind: "repair"}`, checked beside `MES-UNDO`, before coupons and badges (D7). Constant `REPAIR_CODE = "MES-REPAIR"`. |
| R2 | **Arming.** The *Repair* key (a large button beside *Undo*, shown whenever the terminal is set up and a worker is identified) or the `MES-REPAIR` code arms the next coupon as a repair: *Repair: scan the ticket*, tone `repair` (amber, short beep). The key stays amber while armed, whatever message is on screen. Without an identity: *Scan your badge first*, nothing armed. Pressing the key or scanning the code again disarms it: *Repair cancelled*. A badge, the identity clearing (D8) or a page reload disarm it too. Arming is not saved and sends nothing. |
| R3 | **The repair scan.** A coupon read while armed is queued as `{uuid, type: "repair", badge, coupon, device_time, clock_offset_ms, clock_verified}`, the same fields as a scan (D9), and remembered in `recent` with `repair: true`. The terminal then returns to normal scanning. Undo works on it like on any coupon scan (D11). An armed coupon is always a new repair start, also on a repair the worker has not finished: finish scans are optional, so it may be a second repair after QC failed the first. Only a plain scan finishes a repair (`mes_capture` R6). |
| R4 | **Local feedback** (D10, before Odoo judges):<br>• a repair scan: the reference set's checks as for a coupon (*Unknown ticket*), else *name — Repair: style · operation, saved for checking*, tone `repair`: the terminal cannot know what QC cleared;<br>• a plain coupon this worker has a repair start on, not undone, on this device: within the repeat window of the latest start, or once a later plain scan has finished it, *Already scanned*, soft beep; otherwise *name — Repair finished: operation · minutes min*, green;<br>• otherwise D10's rules, over this coupon's scans that are neither repair starts nor plain scans following the same worker's repair start, so a repair never shows *Started by …* to the repairer nor to the coupon's first worker. |
| R5 | **What the app never does** (D17) now reads: send anything but scan, repair and undo events. |

**The command card** (`report_mes_command_card`) prints two cards on one page: *Hủy lần quét cuối / Undo last scan* with `MES-UNDO`, and *Sửa hàng / Repair* with `MES-REPAIR`, each as Code 128 with the code in text beneath.

**Texts** added (27 in all):

| Key | English source | Vietnamese |
|---|---|---|
| `repair_button` | Repair | Sửa hàng |
| `repair_armed` | Repair: scan the ticket | Sửa hàng: mời quét phiếu |
| `repair_cancelled` | Repair cancelled | Đã hủy sửa hàng |
| `repair_started` | {name} — Repair: {style} · {operation}, saved for checking | {name} — Sửa hàng: {style} · {operation}, đã lưu để kiểm tra |
| `repair_finished` | {name} — Repair finished: {operation} · {minutes} min | {name} — Sửa xong: {operation} · {minutes} phút |

**Files:** `scanner.js` (R1), `app.js` (R2–R4: `state.repairArmed`, `armRepair()`, the coupon path, `feedback()`), `screen.js` (`repairButton(visible, armed)`, tone `repair`), `terminal.html` (the button, with *Undo* in a `keys` row), `terminal.css` (its style), `texts.js`, the card's template. Version `18.0.1.1.0`, so the service worker installs the new app (D16).

**Tests** (`tests/test_assets.py`):

| Test | Asserts |
|---|---|
| `test_texts_complete` (changed) | the 27 keys appear in `texts.js` |
| `test_repair_code` | `scanner.js` holds `REPAIR_CODE = "MES-REPAIR"` and returns `kind: "repair"`; `app.js` queues `type: "repair"` |
| `test_repair_button` | `terminal.html` holds the `repair` button beside `undo` |
| `test_command_card` | the card's template file holds both `MES-UNDO` and `MES-REPAIR` |

**Manual checks** added: 9. Repair: the key, then a coupon another worker started: *Repair: …, saved for checking*; the same coupon again: *Repair finished*; in Odoo, a repair credit when the defect is cleared, else a *Not Cleared for Repair* item. The `MES-REPAIR` card does the same; pressing the key twice cancels; a badge disarms.

## Folder structure

```
mes_terminal/
├── __init__.py, __manifest__.py
├── controllers/
│   ├── __init__.py
│   └── main.py
├── report/
│   ├── mes_terminal_command_card.xml
│   └── mes_terminal_command_card_templates.xml
├── static/src/
│   ├── terminal.html
│   ├── terminal.css
│   ├── store.js
│   ├── texts.js
│   ├── screen.js
│   ├── scanner.js
│   ├── sync.js
│   ├── app.js
│   └── sw.js
├── tests/
│   ├── __init__.py
│   └── test_assets.py
└── readme/
    ├── DESCRIPTION.md
    └── USAGE.md
```

## Manifest

| Key | Value |
|---|---|
| `name` | `MES Terminal` |
| `summary` | `Offline-first shop-floor scanning app at /mes/, for MES Capture` |
| `version` | `18.0.1.1.0` |
| `author` | `1-Aria` |
| `website` | `https://github.com/1-Aria/odoo-qms-pms` |
| `license` | `AGPL-3` |
| `category` | `Manufacturing/Manufacturing` |
| `depends` | `mes_capture` |
| `data` | `report/mes_terminal_command_card.xml`, `report/mes_terminal_command_card_templates.xml` |
| `installable` | `True` |

## Python packages

| File | Content |
|---|---|
| `__init__.py` | `from . import controllers` |
| `controllers/__init__.py` | `from . import main` |
| `tests/__init__.py` | `from . import test_assets` |

## Controller — `controllers/main.py`

**`ASSETS`**, a module-level map from route name to `(file in static/src, mimetype)`:

| Name | File | Mimetype |
|---|---|---|
| `store`, `texts`, `screen`, `scanner`, `sync`, `app` | `<name>.js` | `text/javascript; charset=utf-8` |
| `style` | `terminal.css` | `text/css; charset=utf-8` |

**`app_version()`**: the module's installed version from its manifest (`odoo.modules.module.get_manifest("mes_terminal")["version"]`).

**`read_asset(name)`**: `(content, mimetype)` for a name of `ASSETS`, the file read from the module's `static/src` (`odoo.modules.module.get_module_path`), else `None`.

**`shell()`**: `terminal.html` with `{{VERSION}}` replaced by `app_version()`.

**`service_worker()`**: `sw.js` with `{{VERSION}}` replaced by `app_version()`.

**`HEADERS`**: `Cache-Control: no-cache`, `Content-Security-Policy: default-src 'self'; img-src 'self' data:; connect-src 'self'`, `Referrer-Policy: no-referrer` (D1, D4).

`MesTerminalController(http.Controller)`, every route `type="http"`, `auth="none"`, `methods=["GET"]`, `save_session=False`:

| Route | Returns |
|---|---|
| `/mes/` | `shell()`, `text/html; charset=utf-8`, with `HEADERS`. Odoo's routing ignores trailing slashes (`strict_slashes=False`, `odoo/odoo/addons/base/models/ir_http.py:374`), so the route also answers `/mes`; then it redirects to `/mes/` (302) (D2) |
| `/mes/sw` | `service_worker()`, `text/javascript; charset=utf-8`, with `HEADERS` and `Service-Worker-Allowed: /mes/` |
| `/mes/asset/<string:name>` | `read_asset(name)` with `HEADERS`; 404 when `None` |

The functions above are plain module functions, so the tests call them without a request.

## The app — `static/src/`

### `terminal.html`
A full-screen page: the worker area (name, or the prompt), the message area (text and colour), the *Undo* button (hidden), the status bar (connection, unsent count, last sync, warning), and the setup notice. It loads `/mes/asset/style` and the six scripts in D5's order, with `?v={{VERSION}}`. No inline script: `app` starts on `DOMContentLoaded`.

### `store.js` — `MES.store`
IndexedDB access (D6): `open()`, `get(key)`, `set(key, value)`, `enqueue(event)`, `oldest(n)`, `ack(uuids)`, `count()`, `oldestTime()`, `remember(scan)`, `recentFor(coupon)`, `lastCoupon()`, `markUndone(uuid)`, `prune(days)`.

### `texts.js` — `MES.texts`
Every text of the screens, by key, in Vietnamese, with the English source beside it for maintenance (Q6, *Texts* below).

### `screen.js` — `MES.screen`
`showWorker(name)`, `prompt()`, `message(key, params, tone)` (tones `badge`, `ok`, `soft`, `repair`, `warn`, `error`), `status({online, unsent, lastSync, warnOld})`, `undoButton(visible)`, `repairButton(visible, armed)`, `notice(key, params)`, and the sounds of D15.

### `scanner.js` — `MES.scanner`
The keyboard buffer and classification of D7: `MES.scanner.start(onRead)` calls `onRead({kind, value})` with `kind` in `setup`, `undo`, `repair`, `coupon`, `badge`, `invalid`. `COUPON_RE = /^M\d{1,9}-\d{1,9}$/i`.

### `sync.js` — `MES.sync`
The loop of D12: `start()`, `now()` (a sync as soon as possible), and the refusal pause of Q5. It is the only code that calls the network.

### `app.js` — `MES.app`
The state and the rules: setup (D14), identity (D8), coupons (D9, D10), undo (D11), status (D13). It owns the identity timer and the day check.

### `sw.js`
The service worker of D16: `install` caches `/mes/`, `/mes/asset/style` and the six scripts under `mes-terminal-{{VERSION}}`; `activate` deletes other caches of that prefix; `fetch` answers those URLs from the cache and refreshes them in the background, and passes everything else, `/mes/api/` included, to the network.

## Texts

Drafts for Peter to correct (Q6). `{…}` are filled in by the app.

| Key | English source | Vietnamese |
|---|---|---|
| `scan_badge` | Scan your badge | Quét thẻ nhân viên |
| `scan_coupon` | Scan a ticket | Mời quét phiếu |
| `unknown_badge` | Badge {badge}: not in the list | Thẻ {badge}: không có trong danh sách |
| `started` | {name} — Started: {style} · {operation} · {qty} | {name} — Bắt đầu: {style} · {operation} · {qty} |
| `finished` | {name} — Finished: {operation} · {minutes} min | {name} — Hoàn thành: {operation} · {minutes} phút |
| `already` | Already scanned | Đã quét rồi |
| `unknown_ticket` | Unknown ticket, saved for checking | Phiếu không xác định, đã lưu để kiểm tra |
| `taken` | Started by {name}, saved for checking | {name} đã quét phiếu này, đã lưu để kiểm tra |
| `badge_first` | Scan your badge first | Vui lòng quét thẻ trước |
| `undone` | Last scan undone | Đã hủy lần quét cuối |
| `nothing_to_undo` | Nothing to undo | Không có lần quét nào để hủy |
| `undo_button` | Undo last scan | Hủy lần quét cuối |
| `not_set_up` | This terminal is not set up: scan its setup code | Máy chưa được cài đặt: quét mã cài đặt |
| `set_up` | Terminal {id} set up | Đã cài đặt máy số {id} |
| `wrong_server` | This code is for another server | Mã này dùng cho máy chủ khác |
| `refused` | Terminal not authorised ({code}): call a supervisor | Máy chưa được cấp quyền ({code}): gọi tổ trưởng |
| `online` | Connected | Đã kết nối |
| `offline` | Offline | Mất kết nối |
| `unsent` | Unsent: {count} | Chưa gửi: {count} |
| `last_sync` | Last sent: {time} | Gửi lần cuối: {time} |
| `invalid` | Unreadable code | Mã không đọc được |
| `old_unsent` | Scans unsent for over {hours} h: check the connection | Có lượt quét chưa gửi quá {hours} giờ: kiểm tra kết nối |

## Report — the command card

### `report/mes_terminal_command_card.xml`
`action_report_mes_command_card` (`ir.actions.report`): name *Command Card*; `print_report_name` `'Command Card'`; `model` `mes.terminal`; `report_type` `qweb-pdf`; `report_name` and `report_file` `mes_terminal.report_mes_command_card`; `binding_model_id` `mes_capture.model_mes_terminal`; `binding_type` `report`; `paperformat_id` `mes_capture.paperformat_bundle_ticket`.

### `report/mes_terminal_command_card_templates.xml`
`report_mes_command_card`: `web.html_container`, `web.basic_layout`, one page holding one card: the title *Hủy lần quét cuối / Undo last scan*, the code `MES-UNDO` as Code 128 through the QWeb `barcode` widget (`'width': 600, 'height': 120`, `img_style` `width:70mm;height:14mm;`), and the code in text. It does not depend on the terminal: the same card serves every terminal, so the action can be printed from any of them.

## Tests — `tests/test_assets.py`

`TestAssets(TransactionCase)`, at install (no core records, no rendering):

| Test | Asserts |
|---|---|
| `test_every_asset_exists` | every name of `ASSETS` gives non-empty content and its mimetype; `unknown`, `../__manifest__` and `terminal.html` give `None` |
| `test_shell` | `shell()` holds the installed version in `data-version`, loads `/mes/asset/style?v=<version>` and the six scripts in D5's order, and holds no other `<script>` |
| `test_service_worker` | `service_worker()` holds `const VERSION = "<version>";`, every asset name, and the condition that passes `/mes/api/` to the network |
| `test_coupon_pattern_matches_capture` | the `COUPON_RE` literal in `scanner.js` accepts and refuses the same examples as `mes.bundle._mes_parse_coupon`: `M12-3` and `m12-3` (the app upper-cases), `M12`, `M12-x`, `041123456789`, `M1234567890-1` |
| `test_texts_complete` | every key of *Texts* (22, `invalid` included) appears in `texts.js` |

**Manual checks** (technical design §14.3), on a device used by one person and one shared by several, recorded in the steps table:
1. Setup from the setup code; a code for another server refused.
2. Badge, coupon, finish, repeat; an unknown ticket; a coupon without a badge (TC-CAP-10).
3. Identity: replaced by another badge at once; cleared after the idle time and at the day change (TC-CAP-09, TC-CAP-10).
4. Undo by button and by the command card within 60 s; refused after (TC-CAP-04).
5. Offline: scanning with the network unplugged, the unsent count rising, the warning after the queue-warning time (shortened for the check), then the queue sent on reconnecting and the credits in Odoo.
6. Clock: with the device clock moved, scans after the first sync carry the corrected time.
7. Refusal: a revoked token pauses syncing with the message; a new setup code resumes it.
8. An app update: after `-u` with a new version, the device picks it up on its next start.

## Readme

| File | Content |
|---|---|
| `readme/DESCRIPTION.md` | The shop-floor scanning app of MES Capture, at `/mes/`. Workers scan their badge, then the coupons of the bundles they sew. Scans are kept on the device and sent to Odoo when it can, so the app works offline; Odoo judges them. The screen confirms each scan at once, with a sound and a colour. A setup code from the terminal register links a device to its terminal |
| `readme/USAGE.md` | **Device setup** (one per terminal): a company-owned PC or tablet with a USB (HID) scanner set to end each read with Enter, a US keyboard layout and no input method active (Vietnamese input methods change typed codes). Open Chromium in kiosk mode on `https://<server>/mes/` with sounds allowed (`--kiosk --autoplay-policy=no-user-gesture-required`). **Linking it:** in *Shop Floor → Configuration → Terminals*, press *New Token* and scan the setup code on the device. **Undo:** print the *Command Card* from any terminal and keep one at each station. **When the screen says the terminal is not authorised:** issue a new token and scan it |

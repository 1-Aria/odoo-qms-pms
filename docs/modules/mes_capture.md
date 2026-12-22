# mes_capture

Shop-floor capture for IE (MES), part 1 of the IE-MES suite:
- bundles under the manufacturing order, generated at cutting;
- sections on the BoM's operations, and one printed ticket per section for each bundle, with one coupon per
  operation in Code 128 or QR;
- the terminal register, with one revocable token per terminal device;
- the MES company settings and the server-wide network allow-list;
- the *Shop Floor: Supervisor* group.

Step 2 adds the scan journal, credits, judging, the review list and the sync endpoint. MES knows nothing of
IE: IE's modules add their rules by inheritance (TD-58).

Design: `docs/IE-MES/IE_Technical_Design_v1.0.md` §3 (TD-53 to TD-68) and `docs/IE-MES/MES_Specification_v0.1.md`
(MES-01 to MES-23); bundles, sections and tickets: `docs/IE-MES/Bundle Tickets — Design Note v0.1.md`.
The decisions of 2026-12-12 (MES-16, MES-20 to MES-23, TD-66, TD-68, TD-69, spec DEC-38) are in those documents'
decision logs, and their body sections were brought in line the same day.

## Steps

| # | Scope | Status | Result |
|---|---|---|---|
| 1 | Bundles: generation, numbering, cancelling, the MO hooks (cancel, backorder, split and merge refused). Sections on BoM operations. The ticket report: one ticket per section, coupons in Code 128 or QR. The terminal register with its token actions and look-up. Company settings and the server-wide allow-list. The supervisor group, access rules and menus. Tests | done | 2026-12-12, first `-i` with tests: 40 post-tests, 2 errors. `test_supervisor_terminals`: `message_post` refuses a user without an email address, so the token actions use `_message_log` instead (a real bug: line leaders may have no email). `test_company_rule`: the second company's work centre took the current company's calendar; the fixture passes its own. Rerun with `-u`: `exit=0`, 40 post-tests, no failures. UI checked by Peter as administrator and as a supervisor: sections, generation, tickets in Code 128 and QR, terminals and tokens, the supervisor's menus and read-only MO |
| 1.1 | No terminal modes (MES-03, MES-04, MES-11 revised 2026-12-14): the terminal's `mode` replaced by `identity_timeout_min`; the company setting `mes_shared_identity_s` removed; views, settings and tests adjusted | done | 2026-12-14: `-u` with tests: `exit=0`, 41 post-tests, no failures. UI checked by Peter: the terminal's idle time, the *Identity* setting |
| 2 | Scans, credits, judging (TD-55), undo, the review list with unscanned detection, supervisor actions (credit by hand, move, remove, dismiss), the sync endpoint with its checks and the reference set; the terminal's sync and refusal fields and *stale*; the step-1 rules completed with credits (D11, D30); dependency on `hr` | done | 2026-12-14. First `-u`: `exit=255` before any test: the scan search view's `default_period="today"` failed view validation; replaced by a plain date filter. Second: 75 post-tests, 1 failure, `test_reference_set`: the test set an MO's finish date back by SQL while its ORM write was still pending, and `invalidate_recordset()` flushed it over the SQL; the test now flushes first. Third: `exit=0`, 75 post-tests, no failures. `curl` against `/mes/api/sync` (inside the container): a valid token answered with `server_time`, empty acks, settings and the reference set; a wrong token `not_authorised`; with the allowed networks set elsewhere, `network`. UI checked by Peter |
| 2.1 | Before `ie_base` step 2. **Retries:** `_mes_receive` and `_mes_store_error` re-raise `PG_CONCURRENCY_EXCEPTIONS_TO_RETRY` (`odoo/odoo/service/model.py:25`) ahead of their general `except`, so a lost lock or serialization race fails the whole sync and Odoo retries it (`odoo/odoo/http.py:2167`) instead of storing the event as `error`; a rerun is safe, since nothing was committed and events are matched by `uuid` (technical design TD-70, 2026-12-16). **Look-back:** the unscanned-operations job re-reads a few minutes before its watermark: `write_date` is a transaction's start time, so a sync that commits after a run with an earlier `write_date` is otherwise never seen (TD-71, 2026-12-15). D31, D32; version `18.0.2.1.0`. Tests: `test_concurrency_reraised`, `test_unscanned_lookback` | done | 2026-12-16, `-u mes_capture` with tests: `exit=0`, 100 post-tests (`mes_capture` 77, `ie_base` 23), no failures. Two corrections before the run: the retry test sends a good event before the failing one inside a savepoint (a direct `_mes_sync` call has no request rollback), and checks error items of the test company only (the instance may hold real ones) |
| 2.2 | **Repair scans** (MES-26, TD-82): credits get a kind, production or repair; the `repair` event; judging repair starts and their finishes; the review type *Repair Not Cleared*; the unique index on production credits only; every lookup of a coupon's credit by kind; a repair credited by hand. `18.0.2.2.0`. Tests (9) | done | 2026-12-22. First `-u mes_capture` with tests: 246 post-tests, 3 failures, all in `ie_quality`'s repair-credit refresh (fixed: it skips credits without lines, and the rebuild also refreshes the repair credits of its periods' defects). Then `-u ie_time`: `exit=0`, 101 post-tests; `-u qms_quality_control`: `exit=0`, 154 post-tests. The migration deleted the four test repairs |
| 3 | Manual transfer (MES-14, low priority): a supervisor uploads a terminal's exported file of events | later | |

## Technical design decisions this step rests on

All agreed by Peter on 2026-12-12, as recommended here:

| TD | Subject | Agreed as |
|---|---|---|
| TD-53 | Seven modules in one chain, `mes_capture` first | Agree |
| TD-57 | Coupon code `M<bundle id>-<operation id>` | Agree. The image is drawn by the QWeb barcode widget (D8), not the `/report/barcode` route, in the company's symbology (MES-23, agreed) |
| TD-62 | Capture settings are company settings | Agree, without the allow-list, which is server-wide (TD-66 revised 2026-12-12). Adds the shared-terminal identity timeout and the coupon symbology (D13). Spec DEC-21 and §12 amended to match |
| TD-63 | Bundles of an MO marked done with a backorder move to the backorder | Agree, with the hook in D5 |
| TD-64 | Odoo work orders left alone | Agree. Nothing in this step touches work orders |

## Step 2 decisions

All agreed by Peter on 2026-12-14, as recommended, and recorded in the technical design (§0.1, §3.5–3.11, TD-OPEN-14) and the MES specification (OPEN-M6).

| Item | Subject | Agreed as |
|---|---|---|
| TD-54 | The credit is the record: one `mes.credit` per credited bundle operation, which IE extends | Agree (D18) |
| TD-55 | A coupon's credit is a function of its scans, re-read in scan-time order on every arrival or undo | Agree, with two additions (D19): a credit removed by a supervisor stays removed, and a change refused by `_mes_can_change()` keeps the current holder |
| TD-58 | MES knows nothing of IE; IE refuses changes through a hook on `mes.credit` | Agree (D25). The hook returns the refusal's reason, so actions can show it |
| TD-OPEN-14 (a) | What cancelling an MO does to bundles that already hold credits | The MO's open bundles are cancelled; credits already earned stay, since the work was done. Only scans after the cancellation go to the review list. Cancelling a credited bundle by hand stays refused (D30) |
| TD-OPEN-14 (b) | Whether terminals' reference set includes bundles of done MOs, whose late scans are valid | Yes, for MOs done within the last 7 days (the terminal's capacity for unsent scans, MES §5.4). Older ones are left out; Odoo still judges their scans correctly (D27) |
| — | How the sync route refuses | With a plain result (`{"refused": "<code>"}`), never an exception: on a `type='json'` route Odoo turns an exception into a reply carrying the traceback (technical design §3.10). The route keeps no session (`save_session=False`) (D26) |

## Divergences from the design

Against technical design §3.1–3.4 and §3.12 before 2026-12-12. The design was brought in line with these the same day; they stay listed as the record of what the code reading changed:
- **The supervisor group** stands apart from MRP User (TD-68 / MES-21, agreed 2026-12-12), not implying it (D1).
- **The bundle name** is set once at creation, not a stored compute (D3).
- **The cancel hook** is on `_action_cancel`, not `action_cancel`, and applies only to MOs that end up cancelled (D4).
- **Manual split is refused too,** like merge (D6). FLAG-TECH-M1 did not cover the split wizard.
- **The operations** are the BoM's operations that apply to the MO's variant, not all `operation_ids` (D7).
- **One ticket per section,** not one ticket per bundle (MES-22, agreed 2026-12-12): sections on BoM operations (D15), and the report prints a ticket per section (D8).
- **The coupon number** on the ticket is the operation's position in the whole OB (1, 2, …), not its `sequence` value (10, 20, …) (D8).
- **Terminals.** MRP users have no access to them, where the design gave them read access. Token fields are readable by system administrators only. The terminal has a chatter (D14). Its sync, refusal and *stale* fields come in step 2.
- **The allow-list** is server-wide, not on `res.company` (TD-66 revised 2026-12-12).
- **Deleting** a printed bundle is refused. The design refuses it only for bundles with a scan or credit, which step 2 adds (D10).
- **Generation** is refused for draft, done and cancelled MOs and for MOs without applicable operations (D9). The design said nothing on this.

## Decisions

| # | Decision |
|---|---|
| D1 | **The supervisor group** (TD-68).<br>• **Group and category:** `group_mes_supervisor`, *Supervisor*, in the category `module_category_shop_floor`, *Shop Floor*, whose parent is `base.module_category_manufacturing`. The user form shows it as its own selection under Manufacturing, and MRP's User/Administrator selection is unchanged (`odoo/odoo/addons/base/models/res_users.py:1843-1858`).<br>• **Implications:** it implies `base.group_user`; `mrp.group_mrp_manager` implies it.<br>• **Read access to MRP:** it gets read access to `mrp.production`, `mrp.bom`, `mrp.routing.workcenter` and `mrp.workcenter`, and nothing else from MRP or stock. |
| D2 | **Who does what.**<br>• **Planners** (`mrp.group_mrp_user`) and supervisors generate bundles, print tickets, change a bundle's line or shade, and cancel bundles.<br>• **MRP administrators** also delete unprinted bundles.<br>• **Supervisors** manage terminals and their tokens; MRP administrators also delete terminals.<br>• **Company rule:** a record rule limits bundles and terminals to the user's companies. |
| D3 | **The bundle name** is `<MO name>-<number, at least 2 digits>`, e.g. `WH/MO/00412-03`. It is set at creation and never recomputed: the first backorder renames the original MO (`odoo/addons/mrp/models/mrp_production.py:1918-1919`), and printed tickets must keep matching. A bundle moved to a backorder keeps its name. |
| D4 | **Cancelled MO.** `_action_cancel` is extended: after `super()`, the open bundles of those MOs whose state is `cancel` are cancelled with the reason *MO cancelled*, with elevated rights.<br>• **Why `_action_cancel`:** cancelling stock moves cancels the MO through `_action_cancel` directly, bypassing `action_cancel` (`odoo/addons/mrp/models/stock_move.py:617-622`).<br>• **Why the state check:** an MO with a flexible BoM can end up `done` instead (`mrp_production.py:1795`). |
| D5 | **Backorder at mark done** (TD-63).<br>• **The flag:** `button_mark_done` calls `super()` with the context key `mes_bundle_backorder`.<br>• **The move:** `_split_productions` is extended. When the key is set, after `super()` it moves each original MO's open bundles to the backorder that follows it in the returned recordset. That recordset is ordered original, its backorders, next original, … (`mrp_production.py:1878-1893`).<br>• **What moves:** bundles for which `_mes_stays_on_done_mo()` is False. In step 1 that is every open bundle; step 2 keeps bundles whose last operation has an active credit.<br>• **Other callers:** `_split_productions` also serves the split wizard, batch produce and subcontracting (`odoo/addons/mrp/wizard/mrp_production_split.py:69`, `odoo/addons/mrp_subcontracting/models/stock_move.py:97-106`). Without the key nothing moves. |
| D6 | **Split and merge are refused** for MOs with an open bundle, in `_pre_action_split_merge_hook` (`mrp_production.py:2794`), after `super()`. Both `action_split` and `action_merge` call it. A change of MO quantity is free: bundle quantities stand on their own. |
| D7 | **The bundle's operations** are its MO's BoM operations for which `_skip_operation_line(product)` is False: archived operations and operations limited to other variants are left out (`odoo/addons/mrp/models/mrp_routing.py:167-179`). They are sorted by `(sequence, id)`. The BoM of a confirmed MO cannot change (`odoo/addons/mrp/views/mrp_production_views.xml:315-318`), and generation needs a confirmed MO (D9), so a bundle's operations follow its BoM. |
| D8 | **The tickets** (MES-22, design note §4, §7).<br>• **One ticket per section:** a bundle prints one ticket for each section its operations name, in the order of each section's first operation (D15). Operations without a section form one ticket of their own, titled with the style.<br>• **Layout:** each bundle starts a new page. Its tickets follow one another, each in a box with a dashed cut line, never split across pages.<br>• **Ticket header:** the bundle name and size, largest; the section and "*n* of *N*"; style, quantity, shade, line and MO.<br>• **Coupon numbers:** each coupon shows its operation's position in the bundle's whole list of operations (D7), the same on every ticket.<br>• **Barcode:** each coupon's image comes from the QWeb `barcode` widget, which embeds it as a data URI (`odoo/odoo/addons/base/models/ir_qweb_fields.py:741-781`; used with `t-out` in `odoo/addons/product/report/product_product_templates.xml:16`). The PDF renderer fetches no image over HTTP. The symbology is the company's (D16).<br>• **Paper:** the report's own paper format, editable in Odoo (OPEN-M3, TD-OPEN-11). |
| D9 | **Generation** (`mes.bundle.generate`) for one MO in state `confirmed`, `progress` or `to_close` that has at least one operation (D7).<br>• **By bundle size:** splits what is not yet bundled (MO quantity − open bundles' quantity) into bundles of that size, the last taking the remainder. With nothing left, it refuses and points to the list mode.<br>• **By list:** one bundle per quantity typed.<br>• **Shade and line** apply to all bundles generated. Numbers continue after the MO's highest number, cancelled bundles included.<br>• **The difference** between the bundled total and the MO quantity is shown, not refused. |
| D10 | **Quantity and deletion.** A bundle's quantity cannot change once its ticket is printed (`printed_at` set). A printed bundle cannot be deleted; it is cancelled, so that scans of its ticket are recognised as scans of a cancelled bundle. Cancelling needs a reason and is final. |
| D11 | **Rules waiting for step 2.** The design also bases these rules on credits, which come in step 2:<br>• quantity locked once a credit exists;<br>• no cancelling while a credit is active;<br>• no deleting with any scan or credit;<br>• the backorder keeps bundles whose last operation is credited.<br>Step 1 applies them on `printed_at` only, where the design says so, and through `_mes_stays_on_done_mo()` (D5). |
| D12 | **The coupon code** is `M<bundle id>-<operation id>` (TD-57). `_mes_parse_coupon` accepts only `^M(\d{1,9})-(\d{1,9})$`. A badge cannot match it, since core allows only letters and digits in a Badge ID (`odoo/addons/hr/models/hr_employee.py:441-446`). |
| D13 | **Settings.**<br>• **Company settings** (TD-62): bundle size, coupon symbology (D16), repeat and undo windows, the default idle time of new terminals (`mes_identity_timeout_min`, step 1.1), refresh, queue warning, stale threshold, maximum events per sync. Step 1 uses the bundle size and the symbology; the rest are read by step 2 and `mes_terminal`.<br>• **Server-wide** (TD-66): the allowed networks, in `ir.config_parameter` `mes_capture.allowed_networks`. |
| D14 | **Terminal tokens** (TD-56).<br>• **Storage:** a token is `secrets.token_urlsafe(32)`. The terminal stores its first 8 characters (`token_index`) and its SHA-256 (`token_hash`), never the token. Both fields are readable by `base.group_system` only and are written with elevated rights after an access check.<br>• **Setup code:** *New Token* shows the token once, as a setup QR in a transient wizard. The QR is drawn in Python (`ir.actions.report.barcode`, `odoo/odoo/addons/base/models/ir_actions_report.py:675`), never through the `/report/barcode` URL, which would put the token in the request logs. *Done* clears the image. A wizard closed otherwise keeps it until the transient vacuum.<br>• **Chatter:** issuing and revoking a token log a note on the terminal (`_message_log`), which works for users without an email address. |
| D15 | **Sections** (MES-22; design note §5).<br>• **The list:** `mes.section`, shaped like timeSSD's Group: code, name, sequence, active. It is master data, shared by the companies, entered by hand (TD-37). MRP administrators maintain it; planners and supervisors read it.<br>• **On the operation:** each BoM operation may name a section (`mrp.routing.workcenter.mes_section_id`). The section belongs to the style's OB, not to IE's method.<br>• **Kept apart from QMS object parts,** which are defect locations. The two are aligned by codes, never coupled (FG-26), so the module does not depend on `qms_catalog`.<br>• **Extended later:** IE can extend the model (product type, stage) when line engineering returns. |
| D17 | **No terminal modes** (MES-03, MES-04, MES-11, revised 2026-12-14; step 1.1). Every terminal follows one rule: a badge holds until another badge, the terminal's idle time without a scan, or the day change. Each terminal carries its own idle time (`identity_timeout_min`), defaulting to the company's `mes_identity_timeout_min`; one person or several using it is a matter of that number. The rule itself is applied by `mes_terminal`, which reads the idle time from the sync reply (step 2). |
| D16 | **Coupon symbology** (MES-23): a company setting, *Code 128* (default) or *QR*. It changes only how tickets are printed: the coupon's content is the same either way. |
| D18 | **Scans and credits** (TD-54, step 2).<br>• **The journal:** one `mes.scan` per event received, scan or undo. Rows are never deleted; only their result fields change when a coupon is re-judged.<br>• **The credit:** one `mes.credit` per credited bundle operation, with the bundle quantity, the worker, the start and finish times and the local credit date. A partial unique index allows one active credit per bundle operation.<br>• **Never deleted:** undone, superseded and removed credits are archived. Nobody has delete rights on scans or credits. |
| D19 | **Judging** (TD-55, technical design §3.7). For one coupon (bundle × operation), its scans with a result in `start`, `finish`, `ignored`, `conflict` are read in `(scan_time, id)` order, under a row lock on the bundle (`SELECT … FOR UPDATE`):<br>• **Removed credit:** if a supervisor removed the coupon's credit, its scans are `ignored` and no credit is made.<br>• **Fixed credit:** if the active credit was set or moved by a supervisor, its worker holds it; the credit is not changed.<br>• **Otherwise** the first scan's worker holds the credit, and that scan is `start`.<br>• **The holder's scans:** the first more than the repeat window (`mes_repeat_window_s` of the bundle's company) after the start is `finish`; the others are `ignored`.<br>• **Other workers' scans** are `conflict`, each with an open review item.<br>• **The credit** is created or updated to match (worker, start and finish scans and times, credit date). A change of worker or start, or archiving, first asks `_mes_can_change()`; if it refuses, the current holder stands and the other scans are `conflict`.<br>• **No scan left** (all undone): the credit is archived, if allowed.<br>• **Review items** of type `conflict` open for conflicting scans and resolve for scans no longer in conflict.<br>• **Order:** the result depends only on the scans, so it is the same whatever order they arrive in. |
| D20 | **Undo** (MES-12). An `undo` event names the scan it cancels (`undo_uuid`). It is applied when that scan exists, came from the same terminal, is not already undone, and the two device times are at most the undo window apart (`mes_undo_window_s`). The target becomes `undone`, its open review items are resolved, and its coupon is re-judged. Otherwise the event is `undo_refused`. |
| D21 | **Resolving a scan.**<br>• **Badge:** an active `hr.employee` of the terminal's company with that Badge ID, read with elevated rights (the field is HR-only, `odoo/addons/hr/models/hr_employee.py:145`). None → `review`, item `unknown_badge`.<br>• **Coupon:** `_mes_parse_coupon`, then a bundle of the terminal's company and one of `bundle._mes_operations()`. Otherwise → `review`, item `unknown_coupon`.<br>• **Cancelled bundle** → `review`, item `cancelled_bundle`. A bundle of a done MO is valid.<br>• **Unverified clock** (`clock_verified` false): judged as usual, plus an item `clock`. |
| D22 | **The review list** (`mes.review`). Types: `conflict`, `unknown_badge`, `unknown_coupon`, `cancelled_bundle`, `clock`, `unscanned`, `error`. An item is `open` until its cause clears (`resolved`, automatically or by a supervisor's action) or a supervisor dismisses it with a note (`dismissed`). One item per type and scan, and one `unscanned` item per bundle operation (partial unique indexes). It never blocks anything. |
| D23 | **Unscanned detection** (technical design §3.8). A scheduled action every 15 minutes looks at the bundles touched since its last run (a watermark in `ir.config_parameter` `mes_capture.unscanned_watermark`): bundles whose credits changed, and bundles of MOs done since. For each open bundle whose last operation has an active credit, or whose MO is done, every operation without an active credit gets an open `unscanned` item. An item resolves when an active credit appears for its operation. |
| D24 | **Supervisor actions** (technical design §3.9), through one wizard (`mes.credit.change`), each with a required reason:<br>• **Credit by hand:** a bundle operation without an active credit, and a worker. It creates a `manual`, `fixed` credit, dated now (TC-CAP-05).<br>• **Move:** another worker; the credit becomes `fixed` and keeps its dates (spec §4.5).<br>• **Remove:** the credit is archived and marked `removed`; its scans cannot recreate it (D19).<br>• Move and remove ask `_mes_can_change()` and refuse with its reason.<br>• Every action records the user and time on the credit, resolves the review item it came from, and logs a note in the bundle's chatter (`_message_log`, which works for users without an email address): the operation, the old and new worker, the user and the reason. |
| D25 | **The change hook** (TD-58). `mes.credit._mes_change_refusal()` returns `False`, or the reason a change is refused. `_mes_can_change()` is `not _mes_change_refusal()`. `ie_base` overrides the first to refuse credits booked in closed IE periods. |
| D26 | **The sync endpoint** (technical design §3.10, TD-56, TD-66, TD-67).<br>• **Route:** `POST /mes/api/sync`, `type='json'`, `auth='public'`, `save_session=False`. It passes the client address (`request.httprequest.remote_addr`, after ProxyFix), the `Authorization` header and the parameters to `mes.terminal._mes_sync_request`, with elevated rights, and returns its result. All logic is in model methods, tested by `TransactionCase`; the route is checked with `curl`.<br>• **Checks, in order:** the address against the allow-list; a `Bearer` token of an active terminal; `events` a list of at most the company's `mes_max_events`. The first failure returns `{"refused": code}` (`network`, `not_authorised`, `too_many_events`, `bad_request`), logs a warning with the address and the reason, and, when the token names a terminal, counts the refusal on it.<br>• **Accepted:** `_mes_sync` updates the terminal's sync fields, receives the events and returns the reply.<br>• **One transaction per call.** Each event runs in a savepoint; an unexpected error stores the event with result `error` and an `error` review item, so a bad event never blocks a terminal's queue. |
| D27 | **The reference set** (MES-06, MES-13, technical design §3.11).<br>• **Employees:** `[badge, name]` of active employees of the terminal's company with a Badge ID.<br>• **Bundles:** `[id, name, style and variant, quantity, routing key]` of the company's open bundles whose MO is not cancelled and not done, or done within the last 7 days (TD-OPEN-14 b).<br>• **Routings:** `{key: [[operation id, number, name], …]}`, one entry per distinct operation list, so bundles of one style share it.<br>• **Hash:** SHA-256 of the set as canonical JSON. The reply carries the set only when the terminal's `reference_hash` differs. |
| D28 | **Times** (MES §5.5, technical design §3.5). Events carry `device_time` in milliseconds since the epoch (UTC) and `clock_offset_ms` (server minus device). `scan_time = device_time + clock_offset_ms`. Local dates use the time zone of the company's working calendar (`company.resource_calendar_id.tz`, UTC when empty). The reply carries `server_time` in milliseconds. |
| D29 | **Stale terminals** (MES §8.4). A terminal is stale when it is active, has a token, has not synced for `mes_stale_min` (or never), and its company's working calendar has working time at the moment (`_work_intervals_batch`, `odoo/addons/resource/models/resource_calendar.py:525`). Non-stored, with a search method for the *Stale* filter. |
| D31 | **Concurrency failures are retried, not stored** (step 2.1; technical design TD-70).<br>• `_mes_receive` and `_mes_store_error` catch `PG_CONCURRENCY_EXCEPTIONS_TO_RETRY` (`odoo/odoo/service/model.py:25`: lock not available, serialization failure, deadlock) ahead of their `except Exception` and re-raise it.<br>• The whole sync then fails; Odoo's request loop rolls the transaction back and calls the route again, up to 5 times (`odoo/odoo/service/model.py:140-185`, through `odoo/odoo/http.py:2167`). Events are matched by `uuid`, so a rerun receives each one once.<br>• After the last try the route answers with a JSON-RPC error; the terminal keeps its queue and retries with backoff (`addons/mes_terminal/static/src/sync.js:73-79`). |
| D32 | **The unscanned job looks back** (step 2.1; TD-71). It reads credits whose `write_date`, and MOs whose `date_finished`, are on or after the watermark minus `UNSCANNED_LOOKBACK` (10 minutes, a module constant). `write_date` is the writing transaction's start time, so a sync that began before a run and committed after it carries a `write_date` before the run's watermark. Re-reading a bundle is harmless: items are unique per bundle operation (D22). |
| D30 | **The step-1 rules completed** (D11).<br>• **Quantity:** locked once printed or once any active credit exists.<br>• **Cancelling by hand** (`mes.bundle.cancel`): refused while the bundle has an active credit ("move or remove its credits first").<br>• **Cancelling the MO:** cancels its open bundles even with credits, which stay (TD-OPEN-14 a); the bundle's chatter notes it.<br>• **Deleting:** refused for a bundle with any scan or credit, active or not.<br>• **Backorder:** `_mes_stays_on_done_mo()` is true when the bundle's last operation has an active credit. |

## Folder structure

```
mes_capture/
├── __init__.py, __manifest__.py
├── controllers/                      (step 2)
│   ├── __init__.py
│   └── main.py
├── data/                             (step 2)
│   └── mes_capture_cron.xml
├── models/
│   ├── __init__.py
│   ├── mes_bundle.py
│   ├── mes_credit.py                 (step 2)
│   ├── mes_review.py                 (step 2)
│   ├── mes_scan.py                   (step 2)
│   ├── mes_section.py
│   ├── mes_terminal.py
│   ├── mrp_production.py
│   ├── mrp_routing_workcenter.py
│   ├── res_company.py
│   └── res_config_settings.py
├── wizards/
│   ├── __init__.py
│   ├── mes_bundle_cancel.py
│   ├── mes_bundle_cancel_views.xml
│   ├── mes_bundle_generate.py
│   ├── mes_bundle_generate_views.xml
│   ├── mes_credit_change.py          (step 2)
│   ├── mes_credit_change_views.xml   (step 2)
│   ├── mes_review_dismiss.py         (step 2)
│   ├── mes_review_dismiss_views.xml  (step 2)
│   ├── mes_terminal_token.py
│   └── mes_terminal_token_views.xml
├── report/
│   ├── __init__.py
│   ├── mes_bundle_ticket.py
│   ├── mes_bundle_ticket_report.xml
│   └── mes_bundle_ticket_templates.xml
├── security/
│   ├── mes_capture_groups.xml
│   ├── ir.model.access.csv
│   └── mes_capture_security.xml
├── views/
│   ├── mes_bundle_views.xml
│   ├── mes_credit_views.xml          (step 2)
│   ├── mes_review_views.xml          (step 2)
│   ├── mes_scan_views.xml            (step 2)
│   ├── mes_section_views.xml
│   ├── mes_terminal_views.xml
│   ├── mrp_production_views.xml
│   ├── mrp_routing_workcenter_views.xml
│   ├── res_config_settings_views.xml
│   └── mes_menus.xml
├── tests/
│   ├── __init__.py
│   ├── common.py
│   ├── test_bundle.py
│   ├── test_mo_hooks.py
│   ├── test_ticket.py
│   ├── test_terminal.py
│   ├── test_access.py
│   ├── common_capture.py             (step 2)
│   ├── test_judging.py               (step 2)
│   ├── test_review.py                (step 2)
│   ├── test_sync.py                  (step 2)
│   └── test_credit_rules.py          (step 2)
└── readme/
    ├── DESCRIPTION.md
    └── USAGE.md
```

## Manifest

| Key | Value |
|---|---|
| `name` | `MES Capture` |
| `summary` | `Shop-floor capture: bundles under the MO with one coupon ticket per section, terminal register with device tokens` |
| `version` | `18.0.1.1.0`; step 2 `18.0.2.0.0`; step 2.1 `18.0.2.1.0`; step 2.2 `18.0.2.2.0` |
| `author` | `1-Aria` |
| `website` | `https://github.com/1-Aria/odoo-qms-pms` |
| `license` | `AGPL-3` |
| `category` | `Manufacturing/Manufacturing` |
| `depends` | `mrp`; step 2 adds `hr` |
| `data` | `security/mes_capture_groups.xml`, `security/ir.model.access.csv`, `security/mes_capture_security.xml`, `report/mes_bundle_ticket_report.xml`, `report/mes_bundle_ticket_templates.xml`, `wizards/mes_bundle_generate_views.xml`, `wizards/mes_bundle_cancel_views.xml`, `wizards/mes_terminal_token_views.xml`, `views/mes_section_views.xml`, `views/mrp_routing_workcenter_views.xml`, `views/mes_bundle_views.xml`, `views/mes_terminal_views.xml`, `views/mrp_production_views.xml`, `views/res_config_settings_views.xml`, `views/mes_menus.xml`. Step 2 adds `data/mes_capture_cron.xml` after the security files, `wizards/mes_credit_change_views.xml` and `wizards/mes_review_dismiss_views.xml` after the other wizards, and `views/mes_scan_views.xml`, `views/mes_credit_views.xml`, `views/mes_review_views.xml` before `views/mes_bundle_views.xml`. Version `18.0.2.0.0` |
| `installable` | `True` |

## Python packages

| File | Content |
|---|---|
| `__init__.py` | `from . import models, report, wizards`; step 2 adds `controllers` |
| `controllers/__init__.py` | `from . import main` (step 2) |
| `models/__init__.py` | `from . import mes_section, mes_bundle, mes_terminal, mrp_production, mrp_routing_workcenter, res_company, res_config_settings`; step 2 adds `mes_scan, mes_credit, mes_review` |
| `wizards/__init__.py` | `from . import mes_bundle_cancel, mes_bundle_generate, mes_terminal_token`; step 2 adds `mes_credit_change, mes_review_dismiss` |
| `report/__init__.py` | `from . import mes_bundle_ticket` |
| `tests/__init__.py` | `from . import test_access, test_bundle, test_mo_hooks, test_terminal, test_ticket`; step 2 adds `test_credit_rules, test_judging, test_review, test_sync` |

## Groups

`security/mes_capture_groups.xml`:

| Record id | Model | Content |
|---|---|---|
| `module_category_shop_floor` | `ir.module.category` | `name` *Shop Floor*; `parent_id` `base.module_category_manufacturing`; `sequence` 20 |
| `group_mes_supervisor` | `res.groups` | `name` *Supervisor*; `category_id` `module_category_shop_floor`; `implied_ids` `[Command.link(ref("base.group_user"))]`; `comment` *Works the shop-floor review list, sets and moves credits, and manages terminals and their tokens. Reads manufacturing orders without editing them.* |
| `mrp.group_mrp_manager` | `res.groups` (extended) | `implied_ids` `[Command.link(ref("group_mes_supervisor"))]` |

## Access

`security/ir.model.access.csv`:

| id | name | model | group | r | w | c | d |
|---|---|---|---|---|---|---|---|
| `access_mes_bundle_mrp_user` | `mes.bundle mrp user` | `model_mes_bundle` | `mrp.group_mrp_user` | 1 | 1 | 1 | 0 |
| `access_mes_bundle_supervisor` | `mes.bundle supervisor` | `model_mes_bundle` | `group_mes_supervisor` | 1 | 1 | 1 | 0 |
| `access_mes_bundle_mrp_manager` | `mes.bundle mrp manager` | `model_mes_bundle` | `mrp.group_mrp_manager` | 1 | 1 | 1 | 1 |
| `access_mes_section_mrp_user` | `mes.section mrp user` | `model_mes_section` | `mrp.group_mrp_user` | 1 | 0 | 0 | 0 |
| `access_mes_section_supervisor` | `mes.section supervisor` | `model_mes_section` | `group_mes_supervisor` | 1 | 0 | 0 | 0 |
| `access_mes_section_mrp_manager` | `mes.section mrp manager` | `model_mes_section` | `mrp.group_mrp_manager` | 1 | 1 | 1 | 1 |
| `access_mes_terminal_supervisor` | `mes.terminal supervisor` | `model_mes_terminal` | `group_mes_supervisor` | 1 | 1 | 1 | 0 |
| `access_mes_terminal_mrp_manager` | `mes.terminal mrp manager` | `model_mes_terminal` | `mrp.group_mrp_manager` | 1 | 1 | 1 | 1 |
| `access_mes_bundle_generate_mrp_user` | `mes.bundle.generate mrp user` | `model_mes_bundle_generate` | `mrp.group_mrp_user` | 1 | 1 | 1 | 1 |
| `access_mes_bundle_generate_supervisor` | `mes.bundle.generate supervisor` | `model_mes_bundle_generate` | `group_mes_supervisor` | 1 | 1 | 1 | 1 |
| `access_mes_bundle_cancel_mrp_user` | `mes.bundle.cancel mrp user` | `model_mes_bundle_cancel` | `mrp.group_mrp_user` | 1 | 1 | 1 | 1 |
| `access_mes_bundle_cancel_supervisor` | `mes.bundle.cancel supervisor` | `model_mes_bundle_cancel` | `group_mes_supervisor` | 1 | 1 | 1 | 1 |
| `access_mes_terminal_token_supervisor` | `mes.terminal.token supervisor` | `model_mes_terminal_token` | `group_mes_supervisor` | 1 | 1 | 1 | 1 |
| `access_mes_scan_mrp_user` (step 2) | `mes.scan mrp user` | `model_mes_scan` | `mrp.group_mrp_user` | 1 | 0 | 0 | 0 |
| `access_mes_scan_supervisor` (step 2) | `mes.scan supervisor` | `model_mes_scan` | `group_mes_supervisor` | 1 | 0 | 0 | 0 |
| `access_mes_credit_mrp_user` (step 2) | `mes.credit mrp user` | `model_mes_credit` | `mrp.group_mrp_user` | 1 | 0 | 0 | 0 |
| `access_mes_credit_supervisor` (step 2) | `mes.credit supervisor` | `model_mes_credit` | `group_mes_supervisor` | 1 | 1 | 1 | 0 |
| `access_mes_review_mrp_user` (step 2) | `mes.review mrp user` | `model_mes_review` | `mrp.group_mrp_user` | 1 | 0 | 0 | 0 |
| `access_mes_review_supervisor` (step 2) | `mes.review supervisor` | `model_mes_review` | `group_mes_supervisor` | 1 | 1 | 0 | 0 |
| `access_mes_credit_change_supervisor` (step 2) | `mes.credit.change supervisor` | `model_mes_credit_change` | `group_mes_supervisor` | 1 | 1 | 1 | 1 |
| `access_mes_review_dismiss_supervisor` (step 2) | `mes.review.dismiss supervisor` | `model_mes_review_dismiss` | `group_mes_supervisor` | 1 | 1 | 1 | 1 |
| `access_mrp_production_mes_supervisor` | `mrp.production mes supervisor` | `mrp.model_mrp_production` | `group_mes_supervisor` | 1 | 0 | 0 | 0 |
| `access_mrp_bom_mes_supervisor` | `mrp.bom mes supervisor` | `mrp.model_mrp_bom` | `group_mes_supervisor` | 1 | 0 | 0 | 0 |
| `access_mrp_routing_workcenter_mes_supervisor` | `mrp.routing.workcenter mes supervisor` | `mrp.model_mrp_routing_workcenter` | `group_mes_supervisor` | 1 | 0 | 0 | 0 |
| `access_mrp_workcenter_mes_supervisor` | `mrp.workcenter mes supervisor` | `mrp.model_mrp_workcenter` | `group_mes_supervisor` | 1 | 0 | 0 | 0 |

`security/mes_capture_security.xml`: global record rules, `domain_force` `[('company_id', 'in', company_ids)]`:
- `mes_bundle_company_rule` on `model_mes_bundle`;
- `mes_terminal_company_rule` on `model_mes_terminal`;
- step 2: `mes_scan_company_rule`, `mes_credit_company_rule`, `mes_review_company_rule` on `model_mes_scan`, `model_mes_credit`, `model_mes_review`.

Nobody gets delete rights on scans, credits or review items (D18).

## Models

### `mes.section` — `models/mes_section.py`

`_name = "mes.section"`, `_description = "Section"`, `_order = "sequence, code"`, `_rec_names_search = ["code", "name"]`

| Field | Type | Attributes |
|---|---|---|
| `code` | Char | required; help *The IE's code for the section, e.g. SHR03.* |
| `name` | Char | required; `translate=True`; help *e.g. Collar, Sleeve, Front, Body. Each section prints as one ticket of a bundle.* |
| `sequence` | Integer | default 10 |
| `active` | Boolean | default `True` |

SQL constraint `code_unique`: `UNIQUE (code)`, message *This section code already exists.*

**`_compute_display_name()`** — `@api.depends("code", "name")`: `"[<code>] <name>"`.

### `mrp.routing.workcenter` — `models/mrp_routing_workcenter.py`

`_inherit = "mrp.routing.workcenter"`

| Field | Type | Attributes |
|---|---|---|
| `mes_section_id` | Many2one `mes.section` | string *Section*; `ondelete="restrict"`; `index="btree_not_null"`; help *The part of the garment this operation is sewn on, as components move on the floor. Each section prints as one ticket of a bundle; joining operations take the section that continues after the join.* |

The field keeps the default `copy=True`, so a new `mrp_bom_version` version and *Copy Existing Operations* keep the sections.

### `mes.bundle` — `models/mes_bundle.py`

`_name = "mes.bundle"`, `_description = "Bundle"`, `_inherit = ["mail.thread"]`, `_order = "production_id desc, number"`,
`_check_company_auto = True`

| Field | Type | Attributes |
|---|---|---|
| `name` | Char | string *Bundle*; required; `readonly=True`; `copy=False`; `index="trigram"`. Set in `create` (D3) |
| `production_id` | Many2one `mrp.production` | string *Manufacturing Order*; required; `readonly=True`; `index=True`; `ondelete="restrict"`; `check_company=True`; `tracking=True` |
| `number` | Integer | required; `readonly=True`; `copy=False` |
| `product_id` | Many2one `product.product` | `related="production_id.product_id"`; `store=True`; `index=True` |
| `product_tmpl_id` | Many2one `product.template` | string *Style*; `related="product_id.product_tmpl_id"`; `store=True`; `index=True` |
| `product_uom_id` | Many2one `uom.uom` | `related="production_id.product_uom_id"` |
| `production_state` | Selection | string *MO Status*; `related="production_id.state"` |
| `production_qty` | Float | string *MO Quantity*; `related="production_id.product_qty"` |
| `qty` | Float | string *Quantity*; required; `digits="Product Unit of Measure"`; `tracking=True` |
| `shade` | Char | `tracking=True`; help *Shade or dye lot of the cut panels, for information.* |
| `line_id` | Many2one `mrp.workcenter` | string *Line*; required; `check_company=True`; `tracking=True` |
| `state` | Selection | `[("open", "Open"), ("cancelled", "Cancelled")]`; required; default `"open"`; `readonly=True`; `copy=False`; `tracking=True` |
| `cancel_reason` | Char | `readonly=True`; `copy=False`; `tracking=True` |
| `printed_at` | Datetime | string *First Printed*; `readonly=True`; `copy=False` |
| `operation_count` | Integer | string *Operations*; non-stored compute `_compute_operation_count`: `len(bundle._mes_operations())` |
| `company_id` | Many2one `res.company` | `related="production_id.company_id"`; `store=True`; `index=True` |

SQL constraints:
- `production_number_unique`: `UNIQUE (production_id, number)`, message *A bundle number is used only once per manufacturing order.*
- `qty_positive`: `CHECK (qty > 0)`, message *A bundle's quantity must be positive.*

**`create(vals_list)`** — `@api.model_create_multi`. With context `mail_create_nolog=True`. For each `vals`:
1. Without `number`: the highest `number` of the production's bundles (cancelled included, read with `sudo()`), plus the numbers already given to earlier `vals` of the same production in this call, + 1.
2. `name` = `"%s-%02d" % (production.name, number)`.

Then `super()`.

**`write(vals)`**: if `"qty"` is in `vals` and any record has `printed_at` → `UserError` *The quantity of %(bundles)s cannot change: the ticket is printed. Cancel the bundle and generate a new one.* Otherwise `super()`.

**`_unlink_except_printed()`** — `@api.ondelete(at_uninstall=False)`: any record with `printed_at` → `UserError` *%(bundles)s cannot be deleted: the ticket is printed. Cancel the bundle instead.*

**`_mes_production_operations(production)`** — `@api.model`: returns `production.bom_id.operation_ids.filtered(lambda op: not op._skip_operation_line(production.product_id)).sorted(lambda op: (op.sequence, op.id))` (D7). The generation wizard uses it before any bundle exists.

**`_mes_operations()`**: `ensure_one()`. Returns `_mes_production_operations(self.production_id)`.

**`_mes_tickets()`**: `ensure_one()`. Returns the bundle's tickets as a list of dicts, in print order:
1. `operations = self._mes_operations()`; each operation's number is its position in `operations`, from 1.
2. Operations are grouped by `mes_section_id`, those without a section forming one group. Groups are ordered by the number of their first operation.
3. Each dict holds:
   - `section`: the `mes.section` record, or an empty one;
   - `title`: the section's `name`, or the style's name (`product_tmpl_id.name`) for the group without a section;
   - `index` and `count`: the ticket's position, from 1, and the number of tickets;
   - `lines`: a list of `(number, operation)` in OB order.

**`_mes_coupon(operation)`**: `ensure_one()`. Returns `"M%d-%d" % (self.id, operation.id)`.

**`_mes_parse_coupon(code)`** — `@api.model`: `None` for anything but a string; otherwise `re.fullmatch(r"M(\d{1,9})-(\d{1,9})")` against `code` with surrounding white space removed. Returns `(bundle_id, operation_id)` as integers, or `None`.

**`_mes_cancel(reason)`**: any record not `open` → `UserError` *Only open bundles can be cancelled.* Then `write({"state": "cancelled", "cancel_reason": reason})`. Step 2 adds the credit check.

**`_mes_stays_on_done_mo()`**: `ensure_one()`. Returns `False`. Step 2 returns True when the bundle's last operation has an active credit (D5, D11).

**`action_cancel()`**: returns the `mes.bundle.cancel` wizard (`ir.actions.act_window`, `target="new"`) with `default_bundle_ids` = `self.ids`.

**`_mes_check_printable()`**: any record `cancelled` → `UserError` *Tickets of cancelled bundles cannot be printed.*

**`action_print_ticket()`**: `_mes_check_printable()`, then returns `self.env.ref("mes_capture.action_report_bundle_ticket").report_action(self, config=False)`.

**Step 2 adds to `mes.bundle`:**

| Field | Type | Attributes |
|---|---|---|
| `credit_ids` | One2many `mes.credit` | inverse `bundle_id`; active credits only (`context={"active_test": True}` default) |
| `credited_count` | Integer | string *Credited*; non-stored: the number of operations of `_mes_operations()` with an active credit |
| `review_count` | Integer | non-stored: open review items of the bundle |

- **`write(vals)`:** `qty` is also refused when any active credit exists (*The quantity of %(bundles)s cannot change: operations are credited.*) (D30).
- **`_unlink_except_printed()`** becomes `_unlink_except_used()`: also refused when any `mes.scan` or `mes.credit` (archived included) names the bundle.
- **`_mes_cancel(reason)`:** unless the context holds `mes_mo_cancel`, refused while any record has an active credit (*%(bundles)s cannot be cancelled: they have credits. Move or remove the credits first.*). With the key (the MO cancel, D30), it cancels and logs a note on each credited bundle: *Cancelled with its MO; its credits stay.*
- **`_mes_stays_on_done_mo()`:** `True` when the last of `_mes_operations()` has an active credit.
- **`action_credit_by_hand()`:** opens `mes.credit.change` with `action="assign"` and `default_bundle_id`.
- **`action_view_credits()`, `action_view_scans()`, `action_view_reviews()`:** the bundle's credits, scans and open review items.
- **`_mes_lock()`:** `SELECT id FROM mes_bundle WHERE id IN %s FOR UPDATE` on `self.ids` (D19).
- **`_mes_credits(active_only=True)`** and **`_mes_credited_operations()`:** the bundles' credits, read with elevated rights, and the operations they credit.
- **`_mes_flag_unscanned()`:** for one open bundle, opens the `unscanned` items of D23 when its MO is done or its last operation is credited.
- **`_mes_view(xmlid, extra_context)`:** the action behind the three smart buttons, filtered on the bundle.

All messages are translatable (`self.env._(...)`).

### `mes.terminal` — `models/mes_terminal.py`

`_name = "mes.terminal"`, `_description = "MES Terminal"`, `_inherit = ["mail.thread"]`, `_order = "company_id, name"`,
`_check_company_auto = True`

| Field | Type | Attributes |
|---|---|---|
| `name` | Char | required; `tracking=True`; help *Where the device is, e.g. Line 3 – station 12.* |
| `identity_timeout_min` | Integer | string *Forget Worker After (min)*; required; default `lambda self: self.env.company.mes_identity_timeout_min`; `tracking=True`; help *Minutes without a scan after which the terminal forgets the worker, who must badge again. Long where one person works, a minute or two where several share the terminal.* Replaces `mode` (step 1.1, MES-03) |
| `line_id` | Many2one `mrp.workcenter` | string *Default Line*; `check_company=True`; `tracking=True` |
| `active` | Boolean | default `True`; `tracking=True` |
| `company_id` | Many2one `res.company` | required; default `lambda self: self.env.company`; `index=True` |
| `token_index` | Char | `index=True`; `copy=False`; `groups="base.group_system"` |
| `token_hash` | Char | `copy=False`; `groups="base.group_system"` |
| `token_set_at` | Datetime | string *Token Changed On*; `readonly=True`; `copy=False` |
| `token_set_by` | Many2one `res.users` | string *Token Changed By*; `readonly=True`; `copy=False` |
| `has_token` | Boolean | string *Has Token*; `readonly=True`; `copy=False`. Written with the token fields: True by `_mes_new_token`, False by `action_revoke_token` |
| `network_open` | Boolean | non-stored compute `_compute_network_open`: no network is configured (`not self._mes_allowed_networks_text()`) |

SQL constraint `identity_timeout_positive`: `CHECK (identity_timeout_min > 0)`, message *The idle time must be positive.*

**`_mes_hash(token)`** — `@api.model`: `hashlib.sha256(token.encode()).hexdigest()`.

**`_mes_new_token()`**: `ensure_one()`.
1. `self.check_access("write")`.
2. `token = secrets.token_urlsafe(32)`.
3. `self.sudo().write({"token_index": token[:8], "token_hash": self._mes_hash(token), "has_token": True, "token_set_at": fields.Datetime.now(), "token_set_by": self.env.uid})`.
4. `self._message_log(body=_("New token issued by %s. The device must be set up again.", user name))`: a log note, since `message_post` refuses a user without an email address (`odoo/addons/mail/models/mail_thread.py:2928`), while `_message_log` computes the author with `raise_on_email=False` (`:2868`).
5. Returns `token`.

**`action_new_token()`**: `ensure_one()`. Any record not `active` → `UserError` *Archived terminals cannot get a token.*
1. `token = self._mes_new_token()`.
2. `payload = json.dumps({"mes": 1, "url": self.get_base_url(), "terminal": self.id, "token": token}, separators=(",", ":"))`.
3. `png = self.env["ir.actions.report"].barcode("QR", payload, width=360, height=360, barLevel="M")`.
4. Creates `mes.terminal.token` with `terminal_id` and `qr_image` = `base64.b64encode(png)`.
5. Returns it as `ir.actions.act_window`, `target="new"`, form view `mes_terminal_token_view_form`.

**`action_revoke_token()`**:
1. `self.check_access("write")`.
2. `self.sudo().write({"token_index": False, "token_hash": False, "has_token": False, "token_set_at": now, "token_set_by": uid})`.
3. `self._message_log_batch({terminal.id: _("Token revoked by %s.", user name)})` for all records.

**`_mes_terminal_for_token(token)`** — `@api.model`. Returns the active terminal holding `token`, else an empty recordset:
1. `token` not a string, or shorter than 9 characters → empty.
2. `candidates = self.sudo().with_context(active_test=False).search([("token_index", "=", token[:8])])`.
3. The candidate whose `token_hash` matches `_mes_hash(token)` under `hmac.compare_digest`. None → empty.
4. A match that is not `active` → empty.

**`_mes_allowed_networks_text()`** — `@api.model`: `self.env["ir.config_parameter"].sudo().get_param("mes_capture.allowed_networks", "")`, stripped.

**`split_networks(text)`** — a module-level function in `models/mes_terminal.py`: the non-empty entries of `text` split on commas, semicolons and white space. `res.config.settings` uses it too.

**`_mes_allowed_networks()`** — `@api.model`: the entries of `split_networks(_mes_allowed_networks_text())`. Each entry goes through `ipaddress.ip_network(entry, strict=False)`. An entry that fails is skipped and logged at `WARNING` (*MES: ignoring invalid allowed network %r*). Returns the list of networks.

**`_mes_address_allowed(address)`** — `@api.model`:
1. Empty text (`_mes_allowed_networks_text()`) → `True`: no restriction (MES-16).
2. `address` that `ipaddress.ip_address` cannot read → `False`. An IPv4-mapped IPv6 address is read as its IPv4 address (`.ipv4_mapped`).
3. `True` when it lies in one of `_mes_allowed_networks()`. Text that holds no valid network allows nothing.

Step 2 calls these from the sync endpoint.

**Step 2 adds to `mes.terminal`:**

| Field | Type | Attributes |
|---|---|---|
| `last_sync_at` | Datetime | string *Last Sync*; `readonly=True`; `copy=False` |
| `last_ip` | Char | string *Last Address*; `readonly=True`; `copy=False` |
| `queued_count` | Integer | string *Unsent Scans*; `readonly=True`; `copy=False`: as reported by the device |
| `app_version` | Char | `readonly=True`; `copy=False` |
| `refused_count` | Integer | string *Refused Requests*; `readonly=True`; `copy=False` |
| `last_refused_at` | Datetime | `readonly=True`; `copy=False` |
| `last_refused_reason` | Char | `readonly=True`; `copy=False` |
| `stale` | Boolean | non-stored compute `_compute_stale`, `search="_search_stale"` (D29) |

**`_mes_sync_request(address, authorization, params)`** — `@api.model`, called with elevated rights by the route (D26):
1. `token` = the part after `Bearer ` (scheme case-insensitive) of `authorization`, else `None`; `terminal = _mes_terminal_for_token(token)`.
2. `not _mes_address_allowed(address)` → `_mes_refuse("network", …)`.
3. No `terminal` → `_mes_refuse("not_authorised", …)`.
4. `events = params.get("events")` not a list → `bad_request`; longer than `terminal.company_id.mes_max_events` → `too_many_events`.
5. Returns `terminal._mes_sync(params)`.

**`_mes_refuse(code, address, terminal, detail)`** — `@api.model`: logs a `WARNING` (*MES sync refused from %s: %s (%s)*); when `terminal` is set (the token was valid), adds 1 to its `refused_count` and sets `last_refused_at` and `last_refused_reason`; returns `{"refused": code}`.

**`_mes_sync(params)`**: `ensure_one()`.
1. Writes `last_sync_at` (now), `last_ip` (the address), `queued_count` and `app_version` from `params`.
2. `acks = self.env["mes.scan"]._mes_receive(params["events"], self)`.
3. `reference, digest = self._mes_reference_set()`.
4. Returns `{"server_time": <now in ms>, "acks": acks, "settings": self._mes_settings(), "reference_hash": digest, "reference": reference if params.get("reference_hash") != digest else None}`.

**`_mes_ms(dt)`** — `@api.model`: milliseconds since the epoch of a UTC datetime.

**`_mes_settings()`**: `{"repeat_window_s", "undo_window_s", "refresh_min", "queue_warn_min", "max_events"}` from the company, and `"identity_timeout_min"` from the terminal.

**`_mes_reference_set()`**: `ensure_one()`. Returns `(data, digest)` as in D27: `data = {"employees": …, "bundles": …, "routings": …}`, digest the SHA-256 hex of `json.dumps(data, sort_keys=True, separators=(",", ":"))`. Bundle rows: `[id, name, product display name, qty, routing key]`; routing keys `r1`, `r2` … in order of first use; routing rows `[operation id, number, name]`.

**`_mes_company_working(now)`**: whether the company calendar has working time in the minute before `now` (true without a calendar). **`_compute_stale()`, `_search_stale(operator, value)`**: as D29; the search computes the stale terminals of the user's companies and returns `[("id", "in", ids)]` (or `not in` for a negative search).

### `mes.scan` — `models/mes_scan.py` (step 2)

`_name = "mes.scan"`, `_description = "MES Scan"`, `_order = "scan_time desc, id desc"`, `_rec_name = "uuid"`

| Field | Type | Attributes |
|---|---|---|
| `uuid` | Char | required; `readonly=True`; the device's event ID |
| `event_type` | Selection | `[("scan", "Scan"), ("undo", "Undo")]`; required; `readonly=True` |
| `undo_uuid` | Char | `readonly=True`: for an undo, the scan it cancels |
| `terminal_id` | Many2one `mes.terminal` | required; `readonly=True`; `index=True`; `ondelete="restrict"` |
| `badge`, `coupon` | Char | `readonly=True`: as read |
| `device_time` | Datetime | `readonly=True`: UTC |
| `clock_offset_ms` | Integer | `readonly=True` |
| `clock_verified` | Boolean | `readonly=True` |
| `scan_time` | Datetime | `readonly=True`; `index=True`: `device_time + clock_offset_ms` (D28) |
| `received_at` | Datetime | `readonly=True`; default now |
| `employee_id` | Many2one `hr.employee` | `readonly=True`; `index=True`; `ondelete="restrict"` |
| `bundle_id` | Many2one `mes.bundle` | `readonly=True`; `index=True`; `ondelete="restrict"` |
| `operation_id` | Many2one `mrp.routing.workcenter` | `readonly=True`; `ondelete="restrict"` |
| `result` | Selection | `start`, `finish`, `ignored`, `conflict`, `review`, `undone`, `undo_applied`, `undo_refused`, `error`; `readonly=True` |
| `message` | Char | `readonly=True` |
| `credit_id` | Many2one `mes.credit` | `readonly=True`: the credit the scan started, finished or conflicts with |
| `company_id` | Many2one `res.company` | required; `readonly=True`; `index=True`: the terminal's |

SQL constraint `uuid_unique`: `UNIQUE (uuid)`. **`init()`** creates the indexes `(employee_id, scan_time)` and `(bundle_id, operation_id)` (`odoo.tools.sql.create_index`).

**`_mes_receive(events, terminal)`** — `@api.model`: for each event, in order, inside a savepoint, `_mes_receive_one(event, terminal)`; an exception is logged, and the event stored with result `error` and an `error` review item (D26). Returns the list of acknowledgements `{"uuid", "result", "message"}`.

**`_mes_receive_one(event, terminal)`**:
1. **No `uuid`** → ack `{"uuid": None, "result": "bad_request"}`; nothing stored.
2. **Duplicate:** a scan with that `uuid` exists → its stored `result` and `message`; nothing else.
3. **Store** the event: times from D28, `company_id` the terminal's.
4. **Undo** (`event_type = "undo"`) → `_mes_apply_undo()` (D20).
5. **Scan:** `_mes_resolve()` (D21). A `review` result opens its item. Otherwise `_mes_judge(bundle, operation)`, and a `clock` item when `clock_verified` is false.
6. Returns the scan's ack.

**`_mes_process()`**: D21. Before judging, the scan gets the provisional result `ignored`, so that judging reads it with the coupon's other scans.

**`_mes_apply_undo()`**: D20.

**`_mes_store_error(event, terminal)`** — `@api.model`: the error path of D26, in its own savepoint; if even that fails, the ack is `error` and nothing is stored, so the terminal sends the event again. Step 2.1: in both `_mes_receive` and `_mes_store_error`, an exception in `PG_CONCURRENCY_EXCEPTIONS_TO_RETRY` is re-raised before the general handler (D31).

**`_mes_open_review(review_type)`**, **`_mes_review_items(states)`**, **`_mes_ack()`**, **`_mes_from_ms(value)`**, **`_mes_messages()`**: helpers.

**`_mes_judge(bundle, operation)`** — `@api.model`, with elevated rights: D19. Locks the bundle, reads the coupon's judged scans, decides the holder, writes each scan's `result`, `message` and `credit_id` when changed, creates, updates or archives the credit, and opens or resolves `conflict` items.

Messages by result: `start` *Started*, `finish` *Finished*, `ignored` *Already scanned* (or *Credit removed by a supervisor*), `conflict` *Credited to another worker, saved for checking*, `review` the item's reason (*Unknown badge*, *Unknown ticket*, *Bundle cancelled*), `undone` *Undone*, `undo_applied` *Undo applied*, `undo_refused` *Undo refused: too late or not the last scan of this terminal*, `error` *Saved for checking*.

### `mes.credit` — `models/mes_credit.py` (step 2)

`_name = "mes.credit"`, `_description = "MES Credit"`, `_order = "date_start desc, id desc"`, `_check_company_auto = True`

| Field | Type | Attributes |
|---|---|---|
| `bundle_id` | Many2one `mes.bundle` | required; `readonly=True`; `index=True`; `ondelete="restrict"`; `check_company=True` |
| `operation_id` | Many2one `mrp.routing.workcenter` | required; `readonly=True`; `ondelete="restrict"` |
| `production_id` | Many2one | `related="bundle_id.production_id"`; `store=True`; `index=True` |
| `product_tmpl_id` | Many2one | string *Style*; `related="bundle_id.product_tmpl_id"`; `store=True` |
| `line_id` | Many2one `mrp.workcenter` | `readonly=True`: the bundle's line when the credit was created; not changed afterwards |
| `qty` | Float | `digits="Product Unit of Measure"`; `readonly=True`: the bundle quantity, copied |
| `employee_id` | Many2one `hr.employee` | required; `readonly=True`; `index=True`; `ondelete="restrict"` |
| `source` | Selection | `[("scan", "Scan"), ("manual", "By Hand")]`; required; `readonly=True` |
| `fixed` | Boolean | `readonly=True`: set or moved by a supervisor (D19) |
| `removed` | Boolean | `readonly=True`: removed by a supervisor (D24) |
| `start_scan_id`, `finish_scan_id` | Many2one `mes.scan` | `readonly=True` |
| `date_start` | Datetime | required; `readonly=True` |
| `date_finish` | Datetime | `readonly=True` |
| `credit_date` | Date | required; `readonly=True`; `index=True`: local date of `date_start` (D28) |
| `set_by_id`, `set_at` | Many2one `res.users`, Datetime | `readonly=True`: the last supervisor action |
| `note` | Char | `readonly=True`: the reason of the last supervisor action |
| `active` | Boolean | default `True` |
| `company_id` | Many2one | `related="bundle_id.company_id"`; `store=True`; `index=True` |

**`init()`** creates the partial unique index `mes_credit_active_uniq` on `(bundle_id, operation_id) WHERE active` and the index `(employee_id, date_start)`.

**`_compute_display_name()`**: `"<bundle> · <operation> · <employee>"`.

**`_mes_local_date(dt, company)`** — `@api.model`: the date of `dt` (UTC) in the time zone of `company.resource_calendar_id.tz`, UTC when empty (D28). Scans, credits and review items all use it.

**`_mes_change_refusal()`**: returns `False` (D25). **`_mes_can_change()`**: `not self._mes_change_refusal()`.

**`create(vals_list)`** and **`write(vals)`**: after `super()`, active credits resolve the open `unscanned` review items of their bundle operations.

### `mes.review` — `models/mes_review.py` (step 2)

`_name = "mes.review"`, `_description = "MES Review Item"`, `_order = "state, date desc, id desc"`, `_check_company_auto = True`

| Field | Type | Attributes |
|---|---|---|
| `review_type` | Selection | `conflict`, `unknown_badge`, `unknown_coupon`, `cancelled_bundle`, `clock`, `unscanned`, `error` (strings *Conflict*, *Unknown Badge*, *Unknown Ticket*, *Cancelled Bundle*, *Unverified Clock*, *Unscanned*, *Error*); required; `readonly=True` |
| `scan_id` | Many2one `mes.scan` | `readonly=True`; `index=True` |
| `bundle_id`, `operation_id` | Many2one | `readonly=True` |
| `employee_id` | Many2one `hr.employee` | `readonly=True`: the scanning worker, when known |
| `terminal_id` | Many2one `mes.terminal` | `related="scan_id.terminal_id"` |
| `credit_id` | Many2one `mes.credit` | non-stored: the active credit of `bundle_id`/`operation_id` |
| `date` | Date | required; `readonly=True`: local date of the scan, or of detection |
| `state` | Selection | `[("open", "Open"), ("resolved", "Resolved"), ("dismissed", "Dismissed")]`; required; default `"open"`; `readonly=True` |
| `resolved_by`, `resolved_at` | Many2one `res.users`, Datetime | `readonly=True` |
| `note` | Char | `readonly=True` |
| `company_id` | Many2one `res.company` | required; `readonly=True`; `index=True` |

**`init()`** creates the partial unique indexes `(review_type, scan_id) WHERE scan_id IS NOT NULL` and `(bundle_id, operation_id) WHERE review_type = 'unscanned'`.

**`_mes_open(vals)`** — `@api.model`: opens an item unless one already exists for the same key; an item the system resolved (no `resolved_by`) reopens, one a supervisor settled or dismissed does not. **`_mes_resolve(note, by_user=True)`**: open items → `resolved`, with the time, and the user when `by_user`.

Related fields for the form: `badge`, `coupon`, `scan_time` from `scan_id`.

**`_mes_detect_unscanned()`** — `@api.model`, the scheduled action (D23): collects the bundles of credits written since the watermark (archived included) and of MOs done since (step 2.1: since the watermark minus `UNSCANNED_LOOKBACK`, D32), calls `_mes_flag_unscanned()` on the open ones, then moves the watermark to the time the run started.

**`action_dismiss()`**: opens `mes.review.dismiss` for the items. **`action_credit_by_hand()`** (`unscanned`, `unknown_badge`, `unknown_coupon` items with a bundle operation): opens `mes.credit.change`, `action="assign"`, with the bundle, operation and, when known, the worker. **`action_give_credit()`** (`conflict` items): opens `mes.credit.change`, `action="move"`, on the coupon's active credit with the scan's worker.


### `mrp.production` — `models/mrp_production.py`

`_inherit = "mrp.production"`

| Field | Type | Attributes |
|---|---|---|
| `mes_bundle_ids` | One2many `mes.bundle` | inverse `production_id`; string *Bundles*; `groups="mrp.group_mrp_user,mes_capture.group_mes_supervisor"`, since Inventory users read MOs without any right on bundles |
| `mes_bundle_count` | Integer | non-stored compute `_compute_mes_bundle_count`: the number of open bundles; same `groups` |

**`_mes_open_bundles()`**: `self.sudo().mes_bundle_ids` filtered on `state == "open"`. The hooks below use it, so they work for users without rights on bundles (a stock user cancelling moves, for example).

**`_action_cancel()`**: `res = super()`; then `self.filtered(lambda p: p.state == "cancel")._mes_open_bundles().with_context(mes_mo_cancel=True)._mes_cancel(_("MO cancelled"))`; returns `res` (D4). Step 2 passes the context key, so bundles with credits are cancelled too and keep their credits (D30).

**`button_mark_done()`**: `return super(MrpProduction, self.with_context(mes_bundle_backorder=True)).button_mark_done()` (D5).

**`_split_productions(*args, **kwargs)`**: `res = super()` with the same arguments, so overrides that add arguments keep working. When `self.env.context.get("mes_bundle_backorder")`:
1. Walk `res` in order. A record in `self` becomes the current original. The first record after it that is not in `self` is its backorder.
2. For each original with a backorder: `bundles = original._mes_open_bundles().filtered(lambda b: not b._mes_stays_on_done_mo())`.
3. `bundles.write({"production_id": backorder.id})` (elevated rights, from `_mes_open_bundles`).

Returns `res` (D5).

**`_pre_action_split_merge_hook(merge=False, split=False)`**: `res = super()`. When `merge` or `split`, and any record has an open bundle (`_mes_open_bundles()`) → `UserError` *%(mos)s cannot be split or merged: they have bundles. Cancel the bundles first.* Returns `res` (D6).

**`action_mes_generate_bundles()`**: `ensure_one()`. Returns the `mes.bundle.generate` wizard (`target="new"`) with `default_production_id` = `self.id`.

**`action_mes_view_bundles()`**: `ensure_one()`. Returns `mes_capture.action_mes_bundle`, read through `self.env["ir.actions.act_window"]._for_xml_id(...)`, with domain `[("production_id", "=", self.id)]` and context `{"default_production_id": self.id, "search_default_open": 1}`.

### `res.company` — `models/res_company.py`

`_inherit = "res.company"`

| Field | Type | Default | String |
|---|---|---|---|
| `mes_bundle_size` | Float, `digits="Product Unit of Measure"` | 50 | *Bundle Size* |
| `mes_coupon_symbology` | Selection `[("Code128", "Code 128"), ("QR", "QR")]`, required | `"Code128"` | *Coupon Barcode* |
| `mes_repeat_window_s` | Integer | 30 | *Repeat Window (s)* |
| `mes_undo_window_s` | Integer | 60 | *Undo Window (s)* |
| `mes_identity_timeout_min` | Integer | 120 | *Default Terminal Idle Time (min)*: the default of new terminals' `identity_timeout_min` |
| `mes_refresh_min` | Integer | 5 | *Reference Refresh (min)* |
| `mes_queue_warn_min` | Integer | 240 | *Unsent Scans Warning (min)* |
| `mes_stale_min` | Integer | 60 | *Stale Terminal After (min)* |
| `mes_max_events` | Integer | 500 | *Maximum Events per Sync* |

**`_check_mes_settings()`** — `@api.constrains` on the eight numeric fields: any value ≤ 0 → `ValidationError` *MES settings must be positive.*

### `res.config.settings` — `models/res_config_settings.py`

`_inherit = "res.config.settings"`
- One field per company setting, with the same name: `related="company_id.<field>"`, `readonly=False`.
- `mes_allowed_networks`: Char, `config_parameter="mes_capture.allowed_networks"`, string *Allowed Networks*.

**`_check_mes_allowed_networks()`** — `@api.constrains("mes_allowed_networks")`: each entry, split as in `mes.terminal._mes_allowed_networks()`, must pass `ipaddress.ip_network(entry, strict=False)`. Otherwise `ValidationError` *%(entry)s is not an IP address or network (e.g. 203.0.113.5 or 10.0.0.0/8).*

## Controller (step 2)

### `controllers/main.py` — `MesCaptureController(http.Controller)`

**`sync(**params)`** — `@http.route("/mes/api/sync", type="json", auth="public", methods=["POST"], save_session=False)`: returns `request.env["mes.terminal"].sudo()._mes_sync_request(request.httprequest.remote_addr, request.httprequest.headers.get("Authorization"), params)`. Nothing else (D26).

The request body is a JSON-RPC call whose `params` hold `app_version`, `queued_count`, `reference_hash` and `events`. Each event: `uuid`, `type` (`scan` or `undo`), `badge`, `coupon`, `device_time` (ms), `clock_offset_ms`, `clock_verified`, and `undo_uuid` for an undo.

## Wizards

### `mes.bundle.generate` — `wizards/mes_bundle_generate.py`

`_name = "mes.bundle.generate"`, `_description = "Generate Bundles"` (TransientModel)

| Field | Type | Attributes |
|---|---|---|
| `production_id` | Many2one `mrp.production` | required; `readonly=True`; `ondelete="cascade"` |
| `company_id` | Many2one | `related="production_id.company_id"` |
| `product_uom_id` | Many2one | `related="production_id.product_uom_id"` |
| `mo_qty` | Float | string *MO Quantity*; `related="production_id.product_qty"` |
| `bundled_qty` | Float | string *Already Bundled*; `digits="Product Unit of Measure"`; compute `_compute_bundled_qty` (depends on `production_id.mes_bundle_ids.qty` and `.state`): Σ `qty` of `production_id._mes_open_bundles()` |
| `mode` | Selection | `[("size", "By bundle size"), ("list", "Quantity per bundle")]`; required; default `"size"` |
| `bundle_size` | Float | `digits="Product Unit of Measure"`; compute `_compute_bundle_size` (`production_id.company_id.mes_bundle_size`), `store=True`, `readonly=False`, `precompute=True` |
| `qty_list` | Char | string *Quantities*; help *One quantity per bundle, separated by spaces or commas, e.g. 50 50 48 52.* |
| `shade` | Char | |
| `line_id` | Many2one `mrp.workcenter` | string *Line*; required; `check_company=True`; compute `_compute_line_id` (the line of the production's bundle with the highest number, else empty), `store=True`, `readonly=False`, `precompute=True` |
| `preview` | Char | non-stored compute `_compute_preview`: empty without a production; else `"%(count)s bundles: %(quantities)s"` from `_mes_quantities()`, the quantities written by `_mes_format_quantities` (runs of equal values once: `50 × 4, 30`); or the message of the `UserError` it raises |
| `difference` | Float | `digits="Product Unit of Measure"`; non-stored compute `_compute_preview`: `bundled_qty + Σ new quantities − mo_qty`; 0 when the quantities are invalid |

**`_mes_quantities()`**: `ensure_one()`. Returns the list of new quantities. `rounding = production_id.product_uom_id.rounding or 0.01`. `MAX_BUNDLES = 1000` guards against a bundle size typed far too small.
- **`size`:**
  1. `remaining = mo_qty − bundled_qty`.
  2. `remaining` ≤ 0 (`float_compare`) → `UserError` *The manufacturing order is already bundled (%(bundled)s of %(qty)s). Choose Quantity per bundle to add bundles.*
  3. `bundle_size` ≤ 0 → `UserError` *The bundle size must be positive.*
  4. `remaining / bundle_size > MAX_BUNDLES` → `UserError` *That makes more than %(max)s bundles: check the bundle size.*
  5. Append `bundle_size` while `remaining > bundle_size` (`float_compare`), deducting it each time; then append `float_round(remaining, precision_rounding=rounding)`.
- **`list`:** splits `qty_list` on commas, semicolons and whitespace. An empty list, more than `MAX_BUNDLES` entries, an entry that is not a number, a number that is not finite, or a number ≤ 0 → `UserError` *Enter one positive quantity per bundle, separated by spaces or commas.*

**`_mes_generate()`**: `ensure_one()`.
1. `production_id.state` not in (`confirmed`, `progress`, `to_close`) → `UserError` *Bundles can be generated only for confirmed or running manufacturing orders.*
2. The production has no operation, checked as `mes.bundle._mes_operations()` would on a new bundle of its product → `UserError` *%(mo)s has no operations in its bill of materials: bundles need one coupon per operation.*
3. Creates one `mes.bundle` per quantity from `_mes_quantities()`, in order, with `production_id`, `qty`, `shade` and `line_id`. Numbers are assigned by `create`.
4. Returns the bundles.

**`action_generate()`**: `self._mes_generate()`, then returns `production_id.action_mes_view_bundles()`.

**`action_generate_print()`**: `bundles = self._mes_generate()`. Returns `bundles.action_print_ticket()`.

### `mes.bundle.cancel` — `wizards/mes_bundle_cancel.py`

`_name = "mes.bundle.cancel"`, `_description = "Cancel Bundles"` (TransientModel)

| Field | Type | Attributes |
|---|---|---|
| `bundle_ids` | Many2many `mes.bundle` | required |
| `reason` | Char | required |

**`action_confirm()`**: `self.bundle_ids._mes_cancel(self.reason)`; returns `{"type": "ir.actions.act_window_close"}`.

### `mes.terminal.token` — `wizards/mes_terminal_token.py`

`_name = "mes.terminal.token"`, `_description = "Terminal Setup Code"` (TransientModel)

| Field | Type | Attributes |
|---|---|---|
| `terminal_id` | Many2one `mes.terminal` | required; `readonly=True`; `ondelete="cascade"` |
| `qr_image` | Binary | string *Setup Code*; `attachment=False`; `readonly=True` |

**`action_done()`**: `self.write({"qr_image": False})`; returns `{"type": "ir.actions.act_window_close"}`.

### `mes.credit.change` — `wizards/mes_credit_change.py` (step 2)

`_name = "mes.credit.change"`, `_description = "Change Credit"` (TransientModel)

| Field | Type | Attributes |
|---|---|---|
| `action` | Selection | `[("assign", "Credit by Hand"), ("move", "Move"), ("remove", "Remove")]`; required |
| `bundle_id` | Many2one `mes.bundle` | required for `assign` |
| `operation_id` | Many2one `mrp.routing.workcenter` | required for `assign`; domain: the bundle's operations without an active credit (`allowed_operation_ids`, a non-stored compute) |
| `credit_id` | Many2one `mes.credit` | required for `move` and `remove` |
| `employee_id` | Many2one `hr.employee` | required for `assign` and `move`; domain: the bundle's company |
| `reason` | Char | required |
| `review_id` | Many2one `mes.review` | the item the action came from, resolved by it |

**`action_confirm()`** (D24), with elevated rights after checking the user can write credits:
- **`assign`:** refused when the operation has an active credit (*already credited: move it instead*). Creates the credit with `source="manual"`, `fixed=True`, `date_start` now, `credit_date` today (local), the bundle's line and quantity, `set_by_id`, `set_at`, `note`.
- **`move`:** `credit_id._mes_change_refusal()` → `UserError` with its reason. Writes `employee_id`, `fixed=True`, `set_by_id`, `set_at`, `note`; `date_start` and `credit_date` stay. The coupon is re-judged, so scans in conflict are re-read.
- **`remove`:** as for move; writes `active=False`, `removed=True`, `fixed=True`, `set_by_id`, `set_at`, `note`; re-judges the coupon.
- Then resolves the coupon's open `conflict` items (*Decided by a supervisor*: the move or removal has re-judged the coupon, and the previous holder's scans would otherwise open new conflicts), resolves `review_id`, and logs on the bundle: *%(action)s: %(operation)s, %(old)s → %(new)s, by %(user)s. Reason: %(reason)s*.

### `mes.review.dismiss` — `wizards/mes_review_dismiss.py` (step 2)

`_name = "mes.review.dismiss"`, `_description = "Dismiss Review Items"` (TransientModel): `review_ids` (Many2many `mes.review`, required), `note` (Char, required). **`action_confirm()`**: checks the user can write review items, then open items → `dismissed`, with the note, user and time.

## Data (step 2)

### `data/mes_capture_cron.xml`

`ir_cron_mes_unscanned` (`ir.cron`, `noupdate="1"`): name *MES: detect unscanned operations*; `model_id` `model_mes_review`; `state` `code`; `code` `model._mes_detect_unscanned()`; `interval_number` 15; `interval_type` `minutes`; `user_id` `base.user_root`; `active` True.

## Report

### `report/mes_bundle_ticket_report.xml`

| Record id | Model | Content |
|---|---|---|
| `paperformat_bundle_ticket` | `report.paperformat` | name *Bundle Ticket*; `format` `A4`; `orientation` `Portrait`; `margin_top` 6; `margin_bottom` 6; `margin_left` 6; `margin_right` 6; `header_line` False; `header_spacing` 0; `dpi` 90 |
| `action_report_bundle_ticket` | `ir.actions.report` | name *Bundle Ticket*; `model` `mes.bundle`; `report_type` `qweb-pdf`; `report_name` and `report_file` `mes_capture.report_bundle_ticket`; `print_report_name` `'Ticket - %s' % object.name`; `binding_model_id` `model_mes_bundle`; `binding_type` `report`; `paperformat_id` `paperformat_bundle_ticket` |

### `report/mes_bundle_ticket_templates.xml`

`report_bundle_ticket`:
- `web.html_container`; for each `bundle` in `docs`, `web.basic_layout` around `<div class="page">`, so each bundle starts a new page.
- `t-set="barcode_options"`, one conditional expression on `bundle.company_id.mes_coupon_symbology`:
  - `Code128`: `{'widget': 'barcode', 'symbology': 'Code128', 'width': 600, 'height': 120, 'quiet': 1, 'img_style': 'width:62mm;height:12mm;'}`;
  - `QR`: `{'widget': 'barcode', 'symbology': 'QR', 'width': 240, 'height': 240, 'img_style': 'width:16mm;height:16mm;'}`.
- For each `ticket` in `bundle._mes_tickets()`, a box with a dashed 1 px border, a 4 mm margin below it and `page-break-inside: avoid`:
  - **Header** (a table):
    - `t-set` `variant` (the variant values joined) and `qty` (`'%g' % bundle.qty`) per bundle.
  - left: `bundle.name` and the size, the variant values `bundle.product_id.product_template_attribute_value_ids` joined with `, `, both large; `ticket['title']`, bold, with "`ticket['index']` / `ticket['count']`";
    - right: style `bundle.product_tmpl_id.name`; quantity `bundle.qty` with `bundle.product_uom_id.name`; shade; line `bundle.line_id.name`; MO `bundle.production_id.name`.
  - **Coupons:** `ticket['lines']`, two per row in a table with fixed column widths, `border-collapse: separate; border-spacing: 4mm 6mm`, an empty cell completing an odd row. Each coupon cell:
    - padding 4 mm, a solid 1 px border;
    - the number, large and bold, then `operation.name`, at 14 pt;
    - small: `bundle.name` · `bundle.qty`;
    - `<div t-out="bundle._mes_coupon(operation)" t-options="barcode_options"/>`;
    - the code in small text under the barcode.
  - Rows of coupons are separated by 6 mm of white space (MES §5.6: neighbouring coupons hard to scan by mistake).

### `report/mes_bundle_ticket.py`

`_name = "report.mes_capture.report_bundle_ticket"`, `_description = "Bundle Ticket"` (AbstractModel)

**`_get_report_values(docids, data=None)`**:
1. `docs = self.env["mes.bundle"].browse(docids)`.
2. `docs._mes_check_printable()`.
3. `docs.filtered(lambda b: not b.printed_at).sudo().write({"printed_at": fields.Datetime.now()})`.
4. Returns `{"doc_ids": docids, "doc_model": "mes.bundle", "docs": docs}`.

## Views

### `views/mes_bundle_views.xml`

| Record id | Type | Content |
|---|---|---|
| `mes_bundle_view_list` | list | `name`, `production_id`, `product_id`, `qty`, `product_uom_id` (`groups="uom.group_uom"`), `shade` (`optional="show"`), `line_id`, `state` (`widget="badge"`, `decoration-success="state == 'open'"`, `decoration-muted="state == 'cancelled'"`), `printed_at` (`optional="hide"`), `company_id` (`groups="base.group_multi_company"`, `optional="hide"`) |
| `mes_bundle_view_form` | form | **header:** button `action_print_ticket` *Print Ticket* (`class="btn-primary"`, `invisible="state != 'open'"`); button `action_cancel` *Cancel* (`invisible="state != 'open'"`); `state` (`widget="statusbar"`). **sheet:** `<h1>` `name`. Group 1: `production_id` twice, once with `groups="mrp.group_mrp_user"` and once with `groups="!mrp.group_mrp_user"` and `options="{'no_open': True}"`; `production_state`; `product_id`; `production_qty`. Group 2: `qty` (`readonly="printed_at"`), `product_uom_id` (`groups="uom.group_uom"`), `shade`, `line_id`, `operation_count`, `printed_at`, `cancel_reason` (`invisible="state != 'cancelled'"`), `company_id` (`groups="base.group_multi_company"`). Then `<chatter/>` |
| `mes_bundle_view_search` | search | `name`, `production_id`, `product_tmpl_id`, `product_id`, `line_id`; filters `open` (*Open*, `[("state", "=", "open")]`), `cancelled` (*Cancelled*, `[("state", "=", "cancelled")]`), `not_printed` (*Not Printed*, `[("printed_at", "=", False)]`); group by `production_id`, `line_id`, `state` |
| `action_mes_bundle` | `ir.actions.act_window` | name *Bundles*; `res_model` `mes.bundle`; `view_mode` `list,form`; context `{"search_default_open": 1}`; `help`: *Bundles are generated from a manufacturing order (Generate Bundles), each with a ticket of one coupon per operation.* |

### `views/mes_section_views.xml`

| Record id | Type | Content |
|---|---|---|
| `mes_section_view_list` | list | `editable="bottom"`; `sequence` (`widget="handle"`), `code`, `name`, `active` (`widget="boolean_toggle"`, `optional="hide"`) |
| `mes_section_view_search` | search | `code`, `name`; filter `archived` (*Archived*, `[("active", "=", False)]`) |
| `action_mes_section` | `ir.actions.act_window` | name *Sections*; `res_model` `mes.section`; `view_mode` `list`; `help`: *Sections are the parts of a garment sewn as separate flows (collar, sleeve, front, body …). Give each BoM operation its section: a bundle prints one ticket per section.* |

### `views/mrp_routing_workcenter_views.xml`

| Record id | Inherits | Change |
|---|---|---|
| `mrp_routing_workcenter_tree_view_mes` | `mrp.mrp_routing_workcenter_tree_view` | after `//field[@name='workcenter_id']`, `<field name="mes_section_id" optional="show"/>`. The BoM's operation list (`mrp.mrp_routing_workcenter_bom_tree_view`) inherits this view, so it shows there too |
| `mrp_routing_workcenter_form_view_mes` | `mrp.mrp_routing_workcenter_form_view` | after `//field[@name='workcenter_id']`, `<field name="mes_section_id"/>` |

### `views/mes_terminal_views.xml`

| Record id | Type | Content |
|---|---|---|
| `mes_terminal_view_list` | list | `name`, `line_id`, `identity_timeout_min`, `has_token` (`widget="boolean"`, string *Token*), `token_set_at` (`optional="show"`), `company_id` (`groups="base.group_multi_company"`) |
| `mes_terminal_view_form` | form | **header:** button `action_new_token` *New Token* (`class="btn-primary"`, `invisible="not active"`, `confirm` *The device must be set up again with the new code, and the current token stops working at once. Continue?*); button `action_revoke_token` *Revoke Token* (`invisible="not has_token"`, `confirm` *The device stops syncing at once. Continue?*). **sheet:** `<div class="alert alert-warning" role="alert" invisible="not network_open">` *No allowed networks are set (Settings → Manufacturing → Shop Floor): terminals can sync from anywhere.*; `widget="web_ribbon"` *Archived* when `not active`; `<h1>` `name`. Group: `line_id`, `identity_timeout_min`, `company_id` (`groups="base.group_multi_company"`), `active` (invisible). Group *Token*: `has_token`, `token_set_at`, `token_set_by`. Then `<chatter/>` |
| `mes_terminal_view_search` | search | `name`, `line_id`; filters `no_token` (*Without Token*, `[("has_token", "=", False)]`), `archived` (*Archived*, `[("active", "=", False)]`); group by `line_id` |
| `action_mes_terminal` | `ir.actions.act_window` | name *Terminals*; `res_model` `mes.terminal`; `view_mode` `list,form` |

### `views/mes_scan_views.xml` (step 2)

| Record id | Type | Content |
|---|---|---|
| `mes_scan_view_list` | list | `create="0" edit="0" delete="0"`; `scan_time`, `terminal_id`, `employee_id`, `badge` (`optional="hide"`), `bundle_id`, `operation_id`, `event_type` (`optional="hide"`), `result` (badge: success for `start`/`finish`, warning for `conflict`/`review`/`error`, muted for `ignored`/`undone`), `message` (`optional="show"`), `clock_verified` (`optional="hide"`), `received_at` (`optional="hide"`) |
| `mes_scan_view_form` | form | read-only: every field, the credit link |
| `mes_scan_view_search` | search | `employee_id`, `bundle_id`, `terminal_id`, `badge`, `coupon`; filters by result (*Started*, *Finished*, *Conflicts*, *For Review*, *Undone*, *Errors*), a date filter *Scan Date* on `scan_time` (Odoo 18 accepts no `default_period="today"`); group by terminal, employee, result, day of `scan_time` |
| `action_mes_scan` | `ir.actions.act_window` | *Scans*; `list,form` |

### `views/mes_credit_views.xml` (step 2)

| Record id | Type | Content |
|---|---|---|
| `mes_credit_view_list` | list | `create="0" edit="0" delete="0"`; `credit_date`, `employee_id`, `bundle_id`, `operation_id`, `qty`, `line_id`, `date_start`, `date_finish` (`optional="show"`), `source`, `fixed` (`optional="hide"`), `set_by_id` (`optional="hide"`) |
| `mes_credit_view_form` | form | header (`groups="mes_capture.group_mes_supervisor"`): *Move* (`action_move`), *Remove* (`action_remove`), both `invisible="not active"`; all fields read-only; `web_ribbon` *Removed* when `removed`, *Archived* when not active |
| `mes_credit_view_search` | search | `employee_id`, `bundle_id`, `production_id`, `product_tmpl_id`, `line_id`; filters *By Hand* (`source = manual`), *Set by Supervisor* (`fixed`), *Removed* (`removed`, `active = False`), *Archived*; group by employee, line, `credit_date`, style |
| `action_mes_credit` | `ir.actions.act_window` | *Credits*; `list,form` |

`mes.credit` methods for the buttons: **`action_move()`** and **`action_remove()`** open `mes.credit.change` with the credit, its bundle and the action (`_mes_open_change`).

### `views/mes_review_views.xml` (step 2)

| Record id | Type | Content |
|---|---|---|
| `mes_review_view_list` | list | `create="0" edit="0" delete="0"`; `date`, `review_type`, `employee_id`, `bundle_id`, `operation_id`, `terminal_id` (`optional="hide"`), `credit_id` (`optional="show"`), `state` (badge), `note` (`optional="hide"`) |
| `mes_review_view_form` | form | header (`groups="mes_capture.group_mes_supervisor"`, `invisible="state != 'open'"`): *Credit by Hand* (`action_credit_by_hand`, for `unscanned`, `unknown_badge`, `unknown_coupon` with an operation), *Give Credit to This Worker* (`action_give_credit`, for `conflict`), *Dismiss* (`action_dismiss`); `state` statusbar; read-only fields; the scan's fields (badge, coupon, scan time) |
| `mes_review_view_search` | search | `employee_id`, `bundle_id`; filters *Open* (default), one per type; group by type, `date`, `bundle_id` |
| `action_mes_review` | `ir.actions.act_window` | *Review List*; `list,form`; context `{"search_default_open": 1}` |
| `action_mes_review_dismiss_multi` | binding on `mes.review` (list) | *Dismiss* → `mes.review.dismiss` with `default_review_ids` |

**Step 2 changes to existing views:**
- `mes_bundle_view_form`: header button *Credit by Hand* (`action_credit_by_hand`, `groups="mes_capture.group_mes_supervisor"`, `invisible="state != 'open'"`); smart buttons *Credits* (`credited_count` of `operation_count`), *Scans*, *Review* (`review_count`).
- `mes_terminal_view_list`: `last_sync_at`, `queued_count`, `refused_count` (`optional="show"`), `stale` (`invisible="1"`), with `decoration-warning="stale"`.
- `mes_terminal_view_form`: a group *Sync* with `last_sync_at`, `last_ip`, `queued_count`, `app_version`, and *Refusals* with `refused_count`, `last_refused_at`, `last_refused_reason`.
- `mes_terminal_view_search`: filter *Stale* (`[("stale", "=", True)]`).

### `wizards/mes_credit_change_views.xml`, `wizards/mes_review_dismiss_views.xml` (step 2)

- `mes_credit_change_view_form`: `action` (read-only), `bundle_id` and `operation_id` (visible for `assign`), `credit_id` (read-only, for `move` and `remove`), `employee_id` (for `assign` and `move`), `reason`; footer *Confirm* (`action_confirm`), *Cancel*.
- `mes_review_dismiss_view_form`: `review_ids` (tags, read-only, `force_save`), `note`; footer *Dismiss*, *Cancel*.

### `wizards/mes_bundle_generate_views.xml`

`mes_bundle_generate_view_form`, a form:
- `company_id` invisible.
- **Group 1:** `production_id` (`force_save="1"`), `mo_qty`, `bundled_qty`, `product_uom_id` (`groups="uom.group_uom"`).
- **Group 2:** `mode` (`widget="radio"`); `bundle_size` (`invisible="mode != 'size'"`); `qty_list` (`invisible="mode != 'list'"`, `placeholder` *50 50 48 52*); `shade`; `line_id`.
- **Then:** `preview` (read-only); `difference` (read-only, `decoration-warning="difference != 0"`).
- **Footer:** *Generate and Print* (`action_generate_print`, `class="btn-primary"`), *Generate* (`action_generate`), *Cancel* (`special="cancel"`).

### `wizards/mes_bundle_cancel_views.xml`

`mes_bundle_cancel_view_form`: `bundle_ids` (`widget="many2many_tags"`, read-only, `force_save="1"`), `reason`. Footer: *Cancel Bundles* (`action_confirm`, `class="btn-primary"`), *Discard* (`special="cancel"`).
`action_mes_bundle_cancel`: `ir.actions.act_window` on `mes.bundle.cancel`, `target="new"`, `binding_model_id` `model_mes_bundle`, `binding_view_types` `list`, name *Cancel Bundles*. Context `{"default_bundle_ids": active_ids}`.

### `wizards/mes_terminal_token_views.xml`

`mes_terminal_token_view_form`:
- `terminal_id` (read-only);
- `qr_image` (`widget="image"`, `options="{'size': [360, 360]}"`, `nolabel`);
- a paragraph: *Scan this code on the terminal's setup screen. It is shown only once: close this window when the terminal is set up.*
- Footer: *Done* (`action_done`, `class="btn-primary"`).

### `views/mrp_production_views.xml`

| Record id | Inherits | Change |
|---|---|---|
| `mrp_production_form_view_mes` | `mrp.mrp_production_form_view` | **Header:** after the last button of `//header`, button `action_mes_generate_bundles` *Generate Bundles* (`type="object"`, `groups="mrp.group_mrp_user"`, `invisible="state not in ('confirmed', 'progress', 'to_close')"`). **Button box:** inside `//div[@name='button_box']`, a stat button `action_mes_view_bundles` (icon `fa-tags`, `groups="mrp.group_mrp_user,mes_capture.group_mes_supervisor"`, `invisible="not mes_bundle_ids"`) showing `mes_bundle_count` as *Bundles*, with `mes_bundle_ids` invisible inside it. The header button sits before `//header/field[@name='state']` |

### `views/res_config_settings_views.xml`

`res_config_settings_view_form_mes` inherits `mrp.res_config_settings_view_form`. Inside `//app[@name='mrp']`, at the end, a block *Shop Floor* (`name="mes_capture_setting_container"`) with these settings, the first four `company_dependent="1"`:
- *Bundles:* `mes_bundle_size`, `mes_coupon_symbology` (help *How coupons are printed on bundle tickets. The scanners must read it: 2D scanners read both.*).
- *Scanning:* `mes_repeat_window_s`, `mes_undo_window_s`.
- *Identity:* `mes_identity_timeout_min`, with help *Minutes without a scan after which a terminal forgets the worker; the default for new terminals, each of which can have its own.*
- *Terminals:* `mes_refresh_min`, `mes_queue_warn_min`, `mes_stale_min`, `mes_max_events`.
- *Allowed Networks:* `mes_allowed_networks`, with help *IP addresses or networks the terminals sync from, separated by commas (e.g. the factory's public IP). For the whole server. Empty: no restriction.*

### `views/mes_menus.xml`

| Record id | Parent | Action | Groups | Sequence |
|---|---|---|---|---|
| `menu_mes_root` *Shop Floor* | — | — | `mrp.group_mrp_user`, `group_mes_supervisor` | 146; `web_icon` `mrp,static/description/icon.png` |
| `menu_mes_bundle` *Bundles* | `menu_mes_root` | `action_mes_bundle` | — | 10 |
| `menu_mes_review` *Review List* (step 2) | `menu_mes_root` | `action_mes_review` | — | 5 |
| `menu_mes_credit` *Credits* (step 2) | `menu_mes_root` | `action_mes_credit` | — | 20 |
| `menu_mes_scan` *Scans* (step 2) | `menu_mes_root` | `action_mes_scan` | `group_mes_supervisor` | 30 |
| `menu_mes_configuration` *Configuration* | `menu_mes_root` | — | `group_mes_supervisor` | 100 |
| `menu_mes_terminal` *Terminals* | `menu_mes_configuration` | `action_mes_terminal` | — | 10 |
| `menu_mes_section` *Sections* | `menu_mes_configuration` | `action_mes_section` | `mrp.group_mrp_manager` | 20 |

## Tests

All test classes are tagged `@tagged("post_install", "-at_install")`. The fixtures create a company, products and users, and `test_ticket` renders a report.

### `tests/common.py` — `MesCaptureCommon(TransactionCase)`

**Fixtures** (`setUpClass`):
- `company`: a new `res.company`, *MES Test Co*. `cls.env` becomes `cls.env(context=dict(cls.env.context, allowed_company_ids=[company.id, *cls.env.companies.ids]))`, and `warehouse` = the company's warehouse.
- `line_1`, `line_2`: `mrp.workcenter` of `company`.
- `sec_front` (*Front*) and `sec_body` (*Body*): `mes.section` records whose codes start with a random prefix (`uuid.uuid4().hex[:8]`), since codes are unique and the instance holds real sections.
- `size_attr`: a `product.attribute` *MES Size* (`create_variant="always"`) with values `size_s`, `size_m`.
- `style`: a storable `product.template` *MES Style*, with an attribute line for both sizes. `variant_s`, `variant_m` are its variants.
- `fabric`: a storable component product.
- `bom`: normal, for `style`, `product_qty` 1, `active=True` (outside test runs `mrp_bom_version` creates BoMs archived, `oca/manufacture/mrp_bom_version/models/mrp_bom.py:22-27`). It has one line of 1 × `fabric` and these operations on `line_1`:
  - `op_1` *Placket attach*, sequence 10;
  - `op_2` *Shoulder join*, sequence 20;
  - `op_m` *Size M reinforcement*, sequence 30, with `bom_product_template_attribute_value_ids` = the `size_m` value of `style`.

  `op_1` has section `sec_front`, `op_2` has `sec_body`, `op_m` has none.

  The BoM has no conversion minutes, so `mrp_bom_conversion_cost` leaves its MOs alone.
- `bom_no_ops`: a normal BoM, without a company, for a second product `plain`, with the same line and no operations.
- Users with `company` as their only company:
  - `planner` (`test.mes.planner`): `mrp.group_mrp_user`;
  - `supervisor` (`test.mes.supervisor`): `base.group_user` and `group_mes_supervisor`;
  - `manager` (`test.mes.manager`): `mrp.group_mrp_manager`.

**Helpers:**
- `_mo(product=variant_s, qty=230, confirm=True, bom=bom)`: an `mrp.production`, confirmed unless `confirm=False`.
- `_wizard(mo, **vals)`: creates `mes.bundle.generate` with `production_id` = `mo`, `line_id` = `line_1` and `vals`.
- `_generate(mo, **vals)`: `_wizard(mo, **vals)._mes_generate()`.
- `_as(user)` = `self.env(user=user, context=dict(self.env.context, allowed_company_ids=[company.id]))`.

### `tests/test_bundle.py` — `TestBundle(MesCaptureCommon)`

| Test | Asserts |
|---|---|
| `test_generate_by_size` | `_generate(_mo(qty=230), bundle_size=50, line_id=line_1, shade="A")`: quantities 50, 50, 50, 50, 30; numbers 1–5; names `<MO name>-01` … `-05`; all `open`, on `line_1`, shade *A*. The wizard's `difference` is 0 |
| `test_generate_by_size_default` | the wizard's `bundle_size` defaults to `company.mes_bundle_size` (set to 40 first): `_mo(qty=100)` gives 40, 40, 20 |
| `test_nothing_left_refused` | after a full `size` generation, another `size` generation raises `UserError`. A `list` generation of `"10"` works (positive control): number 6, and the wizard showed `difference` = 10 before it |
| `test_numbering_after_cancel` | with bundles 1–3, cancel bundle 3, then a `list` generation of `"20 20"`: numbers 4 and 5 |
| `test_list_invalid` | `qty_list` `"50 abc"`, `"0"` and `""` each raise `UserError` in `_mes_generate()`, and the wizard's `preview` shows the message without raising |
| `test_generate_states` | an unconfirmed MO (`confirm=False`), and a cancelled MO, each raise `UserError`; nothing is created |
| `test_generate_without_operations` | an MO for `plain` with `bom_no_ops` raises `UserError` |
| `test_default_line` | after a generation on `line_2`, a new wizard for the same MO has `line_id` = `line_2`. For a new MO it is empty |
| `test_qty_locked_after_print` | before printing, writing `qty` works (positive control). After `printed_at` is set, writing `qty` raises `UserError`, while writing `shade` and `line_id` works |
| `test_cancel` | `mes.bundle.cancel` with a reason cancels the bundle: `state` `cancelled`, `cancel_reason` set. Cancelling it again raises `UserError`. A wizard without a reason raises `IntegrityError` on flush (the required column is NOT NULL), in `mute_logger("odoo.sql_db")` and a savepoint |
| `test_unlink_printed_refused` | `unlink()` of a printed bundle raises `UserError`; an unprinted bundle is deleted (positive control) |
| `test_constraints` | a `qty` of 0, and a second bundle with the same `production_id` and `number`, each raise `IntegrityError` on flush (in `mute_logger("odoo.sql_db")` and a savepoint) |

### `tests/test_mo_hooks.py` — `TestMoHooks(MesCaptureCommon)`

| Test | Asserts |
|---|---|
| `test_mo_cancel_cancels_bundles` | `action_cancel()` on an MO with 2 open bundles and 1 cancelled bundle: the open ones become `cancelled` with reason *MO cancelled*; the cancelled one keeps its own reason |
| `test_mo_cancel_through_moves` | cancelling all raw moves of an MO with bundles (`move_raw_ids._action_cancel()`) cancels the MO and its bundles |
| `test_backorder_moves_bundles` | `_mo(qty=100)` with bundles 50, 50. `qty_producing` set to 50 through `Form`; `button_mark_done()`, then the backorder wizard's `action_backorder()`, as in `odoo/addons/mrp/tests/test_backorder.py:63-69`. Both bundles now belong to the backorder (step 1: no bundle stays). Their names are unchanged, though the original MO's name gained a suffix. A `list` generation of `"10"` on the backorder gets number 3 |
| `test_backorder_hook_respects_stay` | as above, with `_mes_stays_on_done_mo` patched (`patch.object`) to return True for bundle 1: bundle 1 stays on the original, bundle 2 moves |
| `test_split_wizard_moves_nothing` | `_split_productions({mo: [60, 40]})` called directly, without the context key, on an MO with bundles: no bundle changes MO |
| `test_split_refused` | `action_split()` on an MO with an open bundle raises `UserError`. With its bundles cancelled, `action_split()` returns an action (positive control) |
| `test_merge_refused` | `(mo_a \| mo_b).action_merge()`, two confirmed MOs of `variant_s` of which `mo_a` has a bundle, raises `UserError` |

### `tests/test_ticket.py` — `TestTicket(MesCaptureCommon)`

| Test | Asserts |
|---|---|
| `test_operations_follow_variant` | a bundle of `variant_s` has `_mes_operations()` = `op_1`, `op_2`; one of `variant_m` has `op_1`, `op_2`, `op_m`. After archiving `op_2`, the `variant_s` bundle has `op_1` only |
| `test_coupon_round_trip` | `_mes_coupon(op_1)` = `"M<bundle id>-<op_1 id>"`, and `_mes_parse_coupon` of it, also with surrounding spaces, returns `(bundle id, op_1 id)`. `_mes_parse_coupon` returns `None` for `"041123456789"`, `"M12-x"`, `"M12"`, `"m12-3"`, `""` and `None` |
| `test_tickets_by_section` | a `variant_s` bundle: `_mes_tickets()` gives 2 tickets, *Front* (1 / 2, line `(1, op_1)`) then *Body* (2 / 2, line `(2, op_2)`). A `variant_m` bundle gives 3: *Front*, *Body*, and a ticket titled *MES Style* with line `(3, op_m)` |
| `test_ticket_order_follows_first_operation` | with `op_1` moved to `sec_body` and `op_2` to `sec_front`: the first ticket is *Body*, numbered `(1, op_1)` |
| `test_render_ticket` | `_render_qweb_html` of `action_report_bundle_ticket` for one `variant_s` bundle: the HTML holds both operation names, both section names, "1 / 2" and "2 / 2", and the bundle name; it holds 2 `data:image/png;base64` images; `printed_at` is now set |
| `test_render_qr` | the same bundle rendered with the default and then with `company.mes_coupon_symbology = "QR"`: the QR rendering holds 2 images, none equal to a Code 128 one |
| `test_reprint_keeps_first_print` | after a first render, `printed_at` is set back one day; a second render leaves it unchanged |
| `test_cancelled_not_printed` | `action_print_ticket()` on a cancelled bundle raises `UserError` |
| `test_section_code_unique` | a second `mes.section` with `sec_front`'s code raises `IntegrityError` on flush |

### `tests/test_terminal.py` — `TestTerminal(MesCaptureCommon)`

| Test | Asserts |
|---|---|
| `test_new_token_and_lookup` | `token = terminal._mes_new_token()`: `token_index` = `token[:8]`; `token_hash` = SHA-256 hex of `token`; `token_set_by` = the current user. `_mes_terminal_for_token(token)` returns the terminal. A wrong token, the token minus its last character, `None` and `""` return empty |
| `test_new_token_replaces` | after a second `_mes_new_token()`, the first token returns empty and the second returns the terminal |
| `test_revoke` | after `action_revoke_token()`: `has_token` False; the token returns empty |
| `test_archived_refused` | after `active = False`, the token returns empty; after `active = True`, it returns the terminal again |
| `test_action_new_token` | `action_new_token()` returns an action on `mes.terminal.token` whose record has a `qr_image`. After its `action_done()`, `qr_image` is empty. The terminal's chatter has a message for the issue |
| `test_address_allowed` | `mes_capture.allowed_networks` set through `ir.config_parameter`:<br>• `""`: any address allowed, `network_open` True;<br>• `"203.0.113.5, 10.0.0.0/8"`: allowed `203.0.113.5`, `10.1.2.3`, `::ffff:10.1.2.3`; refused `198.51.100.1` and `"not-an-ip"`;<br>• `"garbage"`: everything refused |
| `test_idle_time_default` | with `company.mes_identity_timeout_min = 90`, a new terminal's `identity_timeout_min` is 90; an idle time of 0 raises `IntegrityError` on flush (in `mute_logger("odoo.sql_db")` and a savepoint) |
| `test_settings_validation` | `res.config.settings` created with `mes_allowed_networks` `"203.0.113.5, 10.0.0.0/8"` saves (positive control); with `"10.0.0.0/8, abc"` it raises `ValidationError`. A company `mes_bundle_size` of 0 raises `ValidationError` |

### `tests/test_access.py` — `TestAccess(MesCaptureCommon)`

| Test | Asserts |
|---|---|
| `test_manager_is_supervisor` | `manager.has_group("mes_capture.group_mes_supervisor")` is True; `planner.has_group(...)` is False |
| `test_planner` | as `planner`: generating bundles works (positive control); creating a `mes.terminal` raises `AccessError`; `unlink()` of an unprinted bundle raises `AccessError`; reading `sec_front` works and creating a `mes.section` raises `AccessError` |
| `test_supervisor_reads_mo` | as `supervisor`: reading a bundle's `production_id.display_name`, `production_state`, `product_id.display_name` and `line_id.display_name` works; writing `line_id` on the bundle works (positive control); writing `origin` on the MO raises `AccessError`; reading a `stock.move` of the MO raises `AccessError` |
| `test_supervisor_terminals` | as `supervisor`, a user without an email address: creating a terminal and calling `_mes_new_token()` work (positive control). Reading `token_hash` raises `AccessError`; `has_token` reads True. `action_revoke_token()` works and `has_token` reads False |
| `test_company_rule` | a bundle (on an MO for `plain` with `bom_no_ops` in a second new company, with its own work centre, created with that company's `resource_calendar_id`) and a terminal of that company are not found by `search` as `supervisor` |

### Step 2 tests

**`tests/common_capture.py` — `MesCaptureFlow(MesCaptureCommon)`**, the fixtures for the step-2 classes (the company calendar's time zone is set to `Asia/Ho_Chi_Minh`; times are on 2026-12-14):
- employees `worker_a`, `worker_b`, `worker_x`, `worker_y`, `worker_z` of `company`, with Badge IDs made unique by a random prefix;
- `terminal_1`, `terminal_2` of `company`, each with a token from `_mes_new_token()` kept on the class;
- `bundle`: a bundle of 20 on a `variant_s` MO (operations `op_1`, `op_2`);
- `_event(employee, operation, at, terminal=terminal_1, bundle=None, **extra)`: an event dict with a new `uuid`, the badge, the coupon, `device_time` from the local time `at` (a naive datetime in the company's time zone), `clock_offset_ms` 0, `clock_verified` True;
- `_send(terminal, *events)`: `terminal._mes_sync({"events": list(events)})` and returns the acks;
- `_credit(operation, bundle=None)`: the active credit of the bundle operation;
- `_undo(event, at)`, `_scan(event)`, `_items(review_type, **domain)`, `_utc(local)`, `_new_bundle()`, and `_change(action, reason, **vals)`, which creates and confirms `mes.credit.change`.

Times below are local (UTC+7 on the test company's calendar).

**`tests/test_judging.py` — `TestJudging`**

| Test | Asserts |
|---|---|
| `test_start_and_finish` | TC-CAP-01: A starts bundles 101, 102, 103 (three bundles of 20, `op_1`) at 08:02, 08:28, 09:11 and finishes 101 at 08:27. Three credits of 20, all A's; 101 has `date_start` 08:02 and `date_finish` 08:27; 102 and 103 have no finish; results `start`, `finish`, `start`, `start` |
| `test_repeats_and_after_finish` | TC-CAP-02: A at 08:02:00, 08:02:10, 08:02:45, 08:05:00 on one coupon: `start`, `ignored`, `finish`, `ignored` |
| `test_two_workers_offline` | TC-CAP-03: Y's 09:05 scan arrives first → Y credited. X's 09:00 scan arrives later from `terminal_2` → the credit is X's, Y's scan is `conflict` with an open `conflict` item, both scans are kept |
| `test_arrival_order_independent` | the same four events (X 09:00, Y 09:05, X 09:40, Y 09:41) sent in three different orders, each on a fresh bundle: the same holder, start, finish and results each time |
| `test_undo` | TC-CAP-04, server side: A's wrong scan at 10:00:00 undone at 10:00:40 → `undone`, `undo_applied`, the credit archived, no review item; B's later scan of that coupon is `start` and credited. An undo 75 s after its scan → `undo_refused`, the scan stands. An undo sent from `terminal_2` for a `terminal_1` scan → `undo_refused` |
| `test_duplicate_event` | the same event sent twice: one `mes.scan`, the same ack both times |
| `test_review_results` | an unknown badge, a coupon of an unknown bundle, a coupon naming an operation not in the bundle, a coupon of another company's bundle, and a coupon of a cancelled bundle → each `review` with its item type; none makes a credit |
| `test_unverified_clock` | `clock_verified` false → `start` and credited, plus an open `clock` item |
| `test_credit_date_local` | TC-EM-08: a scan at 06:30 local on day D (23:30 UTC on D−1) → `credit_date` D |
| `test_fixed_credit_stands` | a credit moved to Z by a supervisor; then an earlier scan by X arrives → `conflict`; the credit stays Z's |
| `test_removed_credit_not_recreated` | a credit removed by a supervisor; a new scan of that coupon → `ignored`, no active credit |
| `test_change_refused_keeps_holder` | `_mes_change_refusal` patched to return a reason: Y holds the credit; X's earlier scan arrives → `conflict`, the credit stays Y's |
| `test_conflict_item_resolves` | Y's conflict item resolves when X's earlier scan is undone and Y becomes the holder |
| `test_concurrency_reraised` (step 2.1) | `_mes_process` patched to raise `psycopg2.errors.SerializationFailure` for one badge; a batch of a good event, then the failing one, sent inside `self.assertRaises(SerializationFailure)` and `self.env.cr.savepoint()` (the savepoint stands in for the request's rollback, which a direct `_mes_sync` call does not do): the exception propagates; afterwards neither event has a `mes.scan` and the test company has no `error` item (D31) |
| `test_error_stored` | `_mes_process` patched to raise for one badge (its logged traceback muted): the event is stored with result `error`, an `error` item opens, the next event of the batch is processed |

**`tests/test_review.py` — `TestReview`**

| Test | Asserts |
|---|---|
| `test_unscanned_after_last_operation` (each test of the class resets the watermark) | TC-CAP-05: `op_2` (the last) credited, `op_1` not; `_mes_detect_unscanned()` opens one `unscanned` item for `op_1`; running it again opens no second item |
| `test_unscanned_on_done_mo` | the MO marked done with no credits: both operations get items |
| `test_credit_by_hand` | TC-CAP-05 continued: *Credit by Hand* to Z from the item → a `manual`, `fixed` credit dated today, `set_by_id` the user; the item `resolved`; a note on the bundle's chatter naming the operation, Z and the reason |
| `test_move_keeps_date` | a scanned credit dated D moved to B → B's, `fixed`, `credit_date` still D, `date_start` unchanged |
| `test_remove` | *Remove* → the credit archived and `removed`; the bundle's chatter has the note |
| `test_change_refused` | `_mes_change_refusal` patched to return *closed period*: *Move* and *Remove* raise `UserError` with that text |
| `test_unscanned_lookback` (step 2.1) | the watermark set to now; a bundle whose last operation's credit has `write_date` 5 minutes before it (set by SQL after `flush_all()`) gets its `unscanned` item; a second bundle whose credit was written 30 minutes before it gets none (D32) |
| `test_dismiss_needs_note` | a dismissal without a note raises `IntegrityError` on flush (required column; in `mute_logger("odoo.sql_db")` and a savepoint); with a note, the item is `dismissed` with the user |

**`tests/test_sync.py` — `TestSync`**

| Test | Asserts |
|---|---|
| `test_accepted_sync` | `_mes_sync_request("203.0.113.5", "Bearer <token>", params)` with the networks empty: acks for each event; `server_time`; `settings` with the terminal's idle time; `last_sync_at`, `last_ip`, `queued_count`, `app_version` written |
| `test_refused_network` | networks `"10.0.0.0/8"`: `{"refused": "network"}`; a warning logged (`assertLogs`); the terminal's `refused_count` 1 and `last_refused_reason` set; no scan stored |
| `test_refused_token` | a wrong token, a revoked token, an archived terminal's token, no header, a `Basic` header → `not_authorised` |
| `test_refused_batch` | `events` not a list → `bad_request`; `mes_max_events + 1` events → `too_many_events` |
| `test_reference_set` | employees with badges of the company only; open bundles of confirmed MOs; a bundle of an MO done today included, of an MO done 8 days ago (date set by SQL after `flush_all()`) excluded, of a cancelled bundle excluded; two bundles of one style share one routing key; the routing lists `[operation id, number, name]` |
| `test_reference_hash` | the reply carries `reference` when `reference_hash` is missing or stale, and `None` when it matches |
| `test_stale` | with `_mes_company_working` patched to True: a terminal with a token never synced is stale and found by the *Stale* filter; after a sync it is not. With it patched to False, a never-synced terminal is not stale |

**`tests/test_credit_rules.py` — `TestCreditRules`**

| Test | Asserts |
|---|---|
| `test_qty_locked_by_credit` | an unprinted bundle with a credit: writing `qty` raises `UserError` |
| `test_cancel_refused_with_credit` | `_mes_cancel` on a credited bundle raises `UserError`; after removing the credit it works (positive control) |
| `test_mo_cancel_keeps_credits` | cancelling the MO of a credited bundle: the bundle is `cancelled`, the credit stays active, the chatter notes it; a later scan of its coupon is `review` with a `cancelled_bundle` item |
| `test_unlink_refused_with_scan` | an unprinted bundle with only an undone scan cannot be deleted |
| `test_backorder_keeps_credited_bundle` | two bundles, the first with its last operation credited: marked done with a backorder, the first stays, the second moves |
| `test_access` | as `planner`: reading credits, scans and review items works; writing a credit, dismissing an item and the change wizard raise `AccessError`. As `supervisor`: moving a credit works. As `manager`: deleting a scan or a credit raises `AccessError` |

## Step 2.2: repair scans (MES-26, TD-82)

### Decisions

| # | Decision |
|---|---|
| R1 | **The kind.** `mes.credit.kind`, Selection `production` / `repair`, required, default `production`, read-only, `index=True`. Existing credits take the default at the upgrade. A repair credit's `qty` is the pieces cleared for repair when it was judged, not the bundle quantity. |
| R2 | **The index.** `init` drops `mes_credit_active_uniq` when it exists and creates `mes_credit_active_production_uniq` on `(bundle_id, operation_id)` where `active AND kind = 'production'`. A bundle operation may hold several repair credits. |
| R3 | **Production lookups take production only:** `_mes_judge`'s credit of the coupon and its *removed* check; `mes.bundle._mes_credited_operations()` and `_mes_credits()`; the unscanned detection's credits (`mes.review`); `mes.credit.change`'s check that an operation is free. Repair credits never make an operation *credited*. |
| R4 | **The event.** `_mes_receive_one` accepts `type` `repair`, stored with `event_type = repair`, resolved like a scan (badge, coupon, cancelled bundle → `review` as for a scan). An undo may target a `repair` event; it re-judges the coupon. |
| R5 | **Hooks**, on `mes.credit`, answered by `ie_quality`:<br>• `_mes_repair_clearance(bundle, operation, ignore)`: the pieces cleared for repair, not counting those held by the repair credits `ignore`; 0 here.<br>• `_mes_repair_decided()`: whether a repair credit has a result and so stands; False here. |
| R6 | **Judging a coupon** (`_mes_judge`), repairs first:<br>1. **Repair starts:** the coupon's `repair` events with result `repair_start` or `review` of type `repair_not_cleared`, in scan-time order. Repair credits whose `_mes_repair_decided()` is true stand, with their start. The pending repair credits are set aside (`ignore`); then the earliest start, among workers without a standing repair credit after it, takes `_mes_repair_clearance(bundle, operation, pending)` pieces: more than 0 → its repair credit (the existing pending one if it has the same start scan, its `qty` updated; else a new one, `kind = repair`, `source = scan`, the previous pending ones archived), result `repair_start`; 0 → result `review`, item `repair_not_cleared`. Every later start is `review`, item `repair_not_cleared`. Items of starts now credited resolve themselves.<br>2. **Repair finishes:** a worker's plain scans of the coupon after their own credited repair start, up to their next repair start, are the repair's: the first after the repeat window is `repair_finish` (the credit's `finish_scan_id`, `date_finish`), the rest `ignored`, each with the repair credit as `credit_id`.<br>3. **Production:** step 2's judging, over the plain scans not taken by step 2. |
| R7 | **Results:** `repair_start` *Repair Started* and `repair_finish` *Repair Finished* are added. Messages: *Repair started: saved for checking*, *Repair finished*, *Not cleared for repair: saved for checking*. |
| R8 | **Review type** `repair_not_cleared`, *Not Cleared for Repair*, unique per scan like the other scan items. A supervisor dismisses it; a later clearance resolves it at the next judging of the coupon. |
| R9 | **By hand** (`_mes_set_repair(bundle, operation, employee, note)`, supervisors and `ie_quality`'s QC button): a repair credit with `source = manual`, `fixed`, `qty` = the clearance; refused when the clearance is 0: *Nothing of %(operation)s on bundle %(bundle)s is cleared for repair.* The credit-change wizard gains the action *Credit a Repair* (`repair`), which calls it. |
| R10 | **Removing** a repair credit (the wizard's *Remove*) is refused when `_mes_repair_decided()` is true: *This repair has a result: return it to pending first.* |
| R12 | **A removed repair credit stays removed** (as built): its start scan is `ignored` at the next judging, so the scan cannot credit it again. A review item `repair_not_cleared` opens *Credit by Hand* as *Credit a Repair* |
| R11 | **The reference set** is unchanged; the terminal cannot know what is cleared (MES-26). |

### Fields and methods

- `mes.credit`: `kind` (R1); `_mes_repair_clearance`, `_mes_repair_decided`, `_mes_set_repair` (R5, R9).
- `mes.scan`: `event_type` adds `repair`; `result` adds `repair_start`, `repair_finish`; `_mes_judge` gains `_mes_judge_repairs(bundle, operation)`, called first, which returns the plain scans it took (R6).
- `mes.review`: `review_type` adds `repair_not_cleared`.
- `mes.credit.change`: `action` adds `repair` (R9).
- Views: `kind` on the credit list (optional, shown) and form, a filter *Repairs*; the scan list shows the new results.

### Tests: `tests/test_repair_scans.py`

The clearance is patched on the registry class (`mes_capture` answers 0).

| Test | Asserts |
|---|---|
| `test_repair_start` | 3 pieces cleared: a `repair` event credits the scanner, `kind = repair`, `qty` 3; the production credit is untouched |
| `test_not_cleared` | clearance 0: `review`, a `repair_not_cleared` item, no credit; cleared later and re-judged (another event on the coupon): credited, the item resolved |
| `test_repair_finish` | the scanner's next plain scan after the repeat window finishes the repair, not the production credit; a third is `ignored`; another worker's plain scan stays a production conflict |
| `test_earliest_holds` | two workers' repair starts arriving in reverse order: the earlier scan holds the pieces, the other is `review` |
| `test_decided_stands` | a repair credit with a result (patched) keeps its start when an earlier repair start arrives |
| `test_production_lookups` | with a repair credit on an uncredited operation, the operation is still unscanned and `credited_count` does not count it; a production scan still credits it |
| `test_index` | two active repair credits on one coupon are allowed; two production ones are not |
| `test_undo_repair` | undoing a repair start archives its credit |
| `test_by_hand` | *Credit a Repair* credits the chosen worker, `source = manual`, refused when nothing is cleared; removing a decided repair credit is refused |

## Readme

| File | Content |
|---|---|
| `readme/DESCRIPTION.md` | Shop-floor capture for industrial engineering. Bundles are records under the manufacturing order, generated when the cut panels are bundled, each with a quantity, shade and line. Each BoM operation may name a section (collar, sleeve, front, body …). Each bundle prints one ticket per section, with one coupon per operation in Code 128 or QR, which workers scan at terminals. Terminals are registered company devices, each with its own token, which only the MES sync endpoint accepts, from the allowed networks. A *Shop Floor: Supervisor* group works the review list and terminals without manufacturing editing rights. Scans, credits and the review list come with step 2 |
| Step 2 | `DESCRIPTION.md` replaces *Scans, credits and the review list come with step 2* with: terminals sync scan events to `/mes/api/sync`; Odoo turns them into credits, one per bundle operation, the earlier scan keeping the credit; doubtful scans and unscanned operations go to a review list that never blocks anything. `USAGE.md` adds: supervisors work *Shop Floor → Review List* (credit by hand, give the credit to a conflicting worker, dismiss with a note), and move or remove credits under *Credits*, each with a reason |
| `readme/USAGE.md` | Maintain sections under *Shop Floor → Configuration → Sections* and give each BoM operation its section. On a confirmed MO, *Generate Bundles* by bundle size (the last bundle takes the remainder) or by a quantity per bundle, then print the tickets. A ticket's quantity is fixed once printed: cancel the bundle with a reason and generate a new one. Cancelling the MO cancels its bundles; marking it done with a backorder moves its open bundles to the backorder; MOs with bundles cannot be split or merged. Terminals are registered under *Shop Floor → Configuration → Terminals*. *New Token* shows a setup code once, which the device scans; *Revoke Token* stops a lost device at once. Set the factory's public IP under *Settings → Manufacturing → Shop Floor → Allowed Networks* |

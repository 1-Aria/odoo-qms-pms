# IE and MES — Technical Design

**Version:** v1.0 (draft) · 2026-12-11
**Supersedes:** `Archive/IE_Technical_Design_v0.4.md`, kept as history. §0.2 reviews every decision of v0.4 (spec OPEN-16).
**Based on:**
- `IE_Business_Logic_Spec_v1.1.md` (the rules), `IE_Framework_Rationale_v1.1.md`, `MES_Specification_v0.1.md`, `IE_Module_Function_Map_v1.1.md`, `IE_Acceptance_Test_Cases_v1.1.md` with `ie_reference_calc_v1.py`;
- the Odoo core and OCA code the instance runs, and the modules already built here (`hr_attendance_day`, `base_time_parameter_strict`, `qms_catalog`, `mrp_bom_conversion_cost`), read 2026-12-11.

**Purpose:** The models, fields, rules and computations that implement the spec and the MES specification, module by module, with the build order. It contains no code. Each module gets its code-level specification in `docs/modules/<module>.md` when it is built; there the code leads and this design is corrected against it.

**Conventions**
- **Status:** **Agreed** (confirmed by Peter, with the date) or **Proposed** (designed here, awaiting Peter).
- **Source references** are `path:line`, relative to `Odoo-Build/`.
- `[P]` is a parameter (spec §12) or a company setting (§2).
- "Worker" is an `hr.employee` doing SAM work.

---

## 0. Decisions

### 0.1 Decisions of this version

| ID | Decision | Status |
|----|----------|--------|
| TD-53 | **Seven modules.** `mes_capture` (bundles, terminals, scans, credits, review list, endpoints) and `mes_terminal` (the PWA), then `ie_base`, `ie_time`, `ie_quality`, `ie_skill`, `ie_incentive`, in one dependency chain (§1). | Agreed 2026-12-12 |
| TD-54 | **The credit is the record.** `mes.credit` holds one row per credited bundle operation. IE adds its own fields to it (method, SAM, earned minutes, booking date, run, bundle minutes); there is no separate IE production record. | Agreed 2026-12-14 |
| TD-55 | **A coupon's credit is a function of its scans.** On every arrival or undo, the coupon's accepted scans are re-read in scan-time order: the first worker holds the credit, their next scan after the repeat window is the finish, and other workers' scans are conflicts. The result is the same whatever order scans arrive in. A credit set or moved by a supervisor is fixed against later scans; one removed by a supervisor stays removed; when `_mes_can_change()` refuses, the current holder stands. | Agreed 2026-12-14 |
| TD-56 | **Terminals authenticate with a per-terminal MES token** (MES-15), not an Odoo user.<br>• **Storage:** Odoo stores a hash of the token on the terminal's register entry.<br>• **Use:** the device sends it as `Authorization: Bearer <token>` to one route, `auth='public'`. The route checks the network and the token before anything else, then runs the MES methods with elevated rights.<br>• **Why not an Odoo API key** (the first draft of this version): a global API key also works as a password for Odoo's general external API (`odoo/odoo/addons/base/models/res_users.py:2306-2330`, `odoo/odoo/service/common.py:23-29`). A key copied off a device would read whatever its user can. | Agreed 2026-12-11 (MES-15) |
| TD-57 | **Coupon code** `M<bundle id>-<operation id>`, printed as Code 128 through core's barcode route (`odoo/addons/web/controllers/report.py:56-59`). A badge can never look like one: core allows only letters and digits in a Badge ID (`odoo/addons/hr/models/hr_employee.py:441-446`). | Agreed 2026-12-12 |
| TD-58 | **MES knows nothing of IE.** Rules about IE periods (booking dates, refusing changes in closed periods) are added by `ie_base` through a hook on `mes.credit`. | Agreed 2026-12-14 |
| TD-59 | **Bundle minutes are derived by IE,** not stored by capture. Capture keeps start and finish times; `ie_time` computes each credit's bundle minutes from the worker's scans (§6.3).<br>• **Agreed 2026-12-17,** with two precisions from `ie_time`'s module doc: a group ends at the **first** of a member's finish and the next group's start (spec §9.2); credits set by hand and late credits get no bundle minutes.<br>• **Added 2026-12-18 (Peter): credits moved to another worker** get no bundle minutes either. A move keeps the credit's start and finish times, which are the first scanner's (`addons/mes_capture/wizards/mes_credit_change.py`, judging leaves a fixed credit's times, `addons/mes_capture/models/mes_scan.py`, `_mes_judge`); in the new worker's sequence they would cut real bundles short. Only credits whose start scan is the worker's own count (spec §9.2). | Agreed 2026-12-17; moved credits 2026-12-18 |
| TD-60 | **Paid minutes come from `hr.employee._attendance_days()`** (`addons/hr_attendance_day/models/hr_employee.py:43`): (normal + overtime hours) × 60 on days up to the period's completeness date, expected hours × 60 after it. IE reads no attendance intervals. Calendar breaks for bundle minutes come from the contract-aware `_employee_attendance_intervals(…, lunch=True)` (`odoo/addons/hr_contract/models/hr_employee.py:225-232`).<br>• **Agreed 2026-12-17,** checked against the code: `overtime_hours` is approved overtime only (`addons/hr_attendance_day/models/hr_employee.py:205-207`); a day of leave reads 0 expected hours; the lunch intervals fall back to the employee's calendar without a contract (`odoo/addons/hr/models/hr_employee.py:644-650`). | Agreed 2026-12-17 (spec DEC-32 Agreed) |
| TD-61 | **Parameters through `base_time_parameter_strict`** (`_strict_get(code, date, company)`, `addons/base_time_parameter_strict/models/base_time_parameter.py:14`), created per company by a Settings action that never overwrites. IE managers edit only parameters whose code starts with `ie.`, through a record rule.<br>• **Added 2026-12-15:** a second group rule, `[(1, '=', 1)]` for `base_time_parameter.group_time_parameter`. Group rules are OR-ed over the user's groups that have one, and a group without a rule widens nothing (`odoo/odoo/addons/base/models/ir_rule.py:142-161`). Without it, a payroll manager (who holds `group_time_parameter`, `addons/l10n_vn_payroll/security/l10n_vn_payroll_security.xml:20-24`) who is also an IE manager would see only `ie.%` parameters.<br>• **Added 2026-12-15:** the action also sets the company's IE start date (TD-72), and the parameters' first versions are dated on it.<br>• **Read dates follow spec §12:** the bundle-time cap and combined-scan gap on the period's first day; the run break on the first day of the run a day would continue. Callers cache values per job run, since each read is a search. | Agreed 2026-12-15; closes v0.4 TD-OPEN-02 and payroll PTD-OPEN-01; **editing revised by TD-88** (2026-12-26) |
| TD-62 | **MES settings are company settings,** not dated parameters: the repeat and undo windows, the identity timeout, refresh and alert intervals. They govern capture, not pay figures (convention of v0.4 §2). The network allow-list is not one of them: it is server-wide (TD-66, 2026-12-12). | Agreed 2026-12-12 |
| TD-63 | **Bundles of an MO marked done with a backorder** that have no credit on their last operation move to the backorder MO. | Agreed 2026-12-12 |
| TD-64 | **Odoo work orders are left alone.** Capture never calls `button_start` or `button_finish`. The MO's close finishes them with expected durations (`odoo/addons/mrp/models/mrp_production.py:2129`); IE never reads them. Lines keep `costs_hour = 0`. | Agreed 2026-12-12 (follows TD-28) |
| TD-65 | **Ramp classes on the product template** (`ie_ramp_class`), since a style is the product template and runs are per style (spec §8.1).<br>• **Confirmed 2026-12-15:** on this instance a template may name several style numbers (*Quần Tây 026, 066, 043*); they are one style and share its BoM (Peter).<br>• **The selection is R1–R3** (spec DEC-13 amended 2026-12-15); R0 is never set on a style. | Agreed 2026-12-15; **superseded by TD-86** (spec DEC-13 revised 2026-12-26): a style carries no class |
| TD-66 | **Network allow-list in the module** (MES-16).<br>• **The setting:** one server-wide setting (`ir.config_parameter`, shown in Settings) lists the allowed networks (IP addresses or CIDR ranges). It is not per company: the address is checked before the token, so no company is known yet.<br>• **Where it applies:** the sync endpoint only. The app's page and service worker hold no data and are not restricted, which also keeps them out of nginx's cached static-file rule (`location ~* \.(…\|js\|…)$` in `images/odoo/nginx.conf`, which sends no `X-Forwarded-Host`).<br>• **The client address:** read through the reverse proxy.<br>&nbsp;&nbsp;– Cloudflare sits in front for part of the traffic (about 45% of client addresses on test, 2026-12-12). nginx restores the client address from `CF-Connecting-IP` for requests from Cloudflare's ranges (`real_ip_header`, `set_real_ip_from`). Peter applied this on test and production on 2026-12-12.<br>&nbsp;&nbsp;– nginx then sends `X-Forwarded-Host` and `X-Forwarded-For`. With `proxy_mode` on, Odoo applies werkzeug's ProxyFix with `x_for=1` (`odoo/odoo/http.py:184-185, 2555`). It reads only the last `X-Forwarded-For` entry, the one nginx appended, so a forged header is ignored.<br>• **Hosting:** the same setting serves online and on-site hosting. | Agreed 2026-12-11 (MES-16); revised 2026-12-12 (sync endpoint only, server-wide, Cloudflare) |
| TD-67 | **Limits and refusal logging** (MES-17, MES-19).<br>• At most `[P 500]` events per sync.<br>• Every refusal is written to the server log with address and reason: outside the allow-list, unknown or revoked token, inactive terminal, oversized batch.<br>• When the terminal is known, the refusal is also counted on its register entry. | Agreed 2026-12-11 |
| TD-68 | **The MES supervisor group** (MES-21).<br>• **Group and category:** `mes_capture.group_mes_supervisor`, *Supervisor*, in its own category *Shop Floor*, whose parent is `base.module_category_manufacturing`. The user form shows it under Manufacturing as its own selection, and MRP's User/Administrator selection stays intact. A group added to MRP's own category outside its implication chain would turn that category into checkboxes (`odoo/odoo/addons/base/models/res_users.py:1843-1858`).<br>• **Implications:** it implies `base.group_user` only. `mrp.group_mrp_manager` implies it.<br>• **Access:** the module grants it read access to `mrp.production`, `mrp.bom`, `mrp.routing.workcenter` and `mrp.workcenter`. MES has its own menu.<br>• **The MO on screen:** the bundle form shows the MO's product, quantity and state, and does not open the MO form, which reads stock moves (`stock.move` is readable only by Inventory users).<br>• **Why not MRP User:** `mrp.group_mrp_user` implies `stock.group_stock_user` (`odoo/addons/mrp/security/mrp_security.xml:12`), and all 10 internal users hold it (2026-12-12). | Agreed 2026-12-12 (MES-21) |
| TD-69 | **IE master data in timeSSD's structure** (spec DEC-38, restoring fit-gap FG-16 to FG-19).<br>• **`ie.machine.type`:** code, name, purpose, complexity, `skill_evaluated` (stored compute from complexity, editable).<br>• **`ie.family.machine_type_id`:** required. The family's `skill_evaluated` follows its machine type. A method's machine type is its family's (related).<br>• **`ie.product.type`:** code, name. `product.template.ie_product_type_id` names the style's product type, as `ie_ramp_class` sits on the template (TD-65).<br>• **Sections:** `mes.section`, owned by `mes_capture`, named on BoM operations (MES-22). IE reads them for reports and may extend the model when line engineering returns.<br>• **No machine principles** (TD-38 stays superseded) and **no precedence builder** (FG-20, deferred). | Agreed 2026-12-12 (DEC-38) |
| TD-70 | **Booking at creation** (spec DEC-41).<br>• **When:** `ie_base` extends `mes.credit` `create` and `write`. It sets `ie_date` and `ie_period_id` when a credit is created, and again when `credit_date` changes while the booking period is open.<br>• **The booking:** the period of `credit_date`; when that is `closing` or `closed`, the first day of the first open period. Credits dated before the company's IE start date, or of a company without one, get no booking and stay outside IE.<br>• **Locks:** booking reads the period row `FOR SHARE`; the close button sets `closing` under `FOR UPDATE`. A sync that started before the close therefore commits before the period turns `closing`. One that reaches the lock after it waits, fails on the concurrent update and is retried by Odoo (`odoo/odoo/http.py:2167`, `service_model.retrying`), then books into the next period. The module doc checks this path.<br>• **Periods are never created by booking.** Two syncs creating the same month would hit its unique constraint and store their events as `error`. Periods are created ahead (TD-72).<br>• **The refusal hook:** `_mes_change_refusal()` (not `_mes_can_change()`, which only negates it) refuses a credit whose `ie_period_id` is `closing` or `closed`. A late credit is booked in the open period, so it can be moved or removed.<br>• **Not refused:** judging writes a late finish onto a credit booked in a closed period without asking the hook (`addons/mes_capture/models/mes_scan.py`, `_mes_judge`). Harmless: IE never recomputes a closed period.<br>• SAM, family and run stay with the enrichment job (TD-71). <br>• **Added 2026-12-16 (review):** a credit dated after today (the company's local date) stays unbooked, since only a wrong clock gives one; this replaces the earlier "month without a period" condition. The daily job books unbooked credits once their date has come, and those dated on or after a start date set later than they were made. An unbooked credit is rebooked when its `credit_date` changes, as one booked in an open period is.<br>• **Added 2026-12-16 (review): the retry needs `mes_capture` step 2.1.** `_mes_receive` catches every exception per event in a savepoint (`addons/mes_capture/models/mes_scan.py:122-125`), so a serialization failure from a lost lock race (a sync during a close, a finish written while the enrichment job writes the same credit) would be stored as an `error` event, never retried. Step 2.1 re-raises `PG_CONCURRENCY_EXCEPTIONS_TO_RETRY` (`odoo/odoo/service/model.py:25`) so Odoo retries the whole sync; it lands before `ie_base` step 2.| Agreed 2026-12-15 |
| TD-71 | **Enrichment by a flag, not a watermark.**<br>• **Why:** `write_date` is the time the writing transaction started. A sync that starts before the job and commits after it carries an older `write_date` than the new watermark, so a watermark misses it.<br>• **The flag:** `mes.credit.ie_to_enrich`, Boolean, with a partial index where true. It is set at booking (TD-70), on changes to a credit's worker, operation, dates or `active`, and on the credits of open periods when a SAM version or a method's family changes, or an operation's method changes (a style's ramp class change no longer flags, TD-75 amended 2026-12-17; body corrected 2026-12-15: credits carry no family grade or skill flag, TD-73, so changes to those flag nothing). The job reads flagged credits, archived ones included (an undo must rebuild runs), and clears the flag.<br>• **The close:** the job skips a company while one of its periods is `closing`, so the two never write the same credits at once (`workers = 2` runs crons in parallel).<br>• **`mes_capture` follow-up:** its unscanned-operations job has the same watermark race. A look-back (re-reading a few minutes before the watermark) fixes it there, since that job may safely run twice over a credit. A later small step of `mes_capture`. | Agreed 2026-12-15 |
| TD-72 | **The IE start date and periods** (spec DEC-40).<br>• **Where:** `res.company.ie_start_date`, the first day of a month, set by the *Create missing parameters* action (TD-61). Without it a company is outside IE: no booking, no enrichment, no jobs.<br>• **Periods:** the action creates periods from the start date to the current month; a daily job creates the next month ahead. Periods have no gaps.<br>• **Closed dates:** a date up to the last closed period's `date_to` counts as closed, whether or not its month has a period.<br>• **Mode:** `ie.period.mode` is read-only, refreshed from `ie.mode` on `date_from` while the period is open (§9.5); not editable by hand. <br>• **Added 2026-12-16 (review): SAM versions** are shared master data, so a version is frozen when its `date_from` is a closed date for any company with a start date. A change checks both the old and the new `date_from`, so a version can be moved neither out of nor into a closed period. Only the garment company uses IE; revisit if a second company starts IE.<br>• **As built in `ie_base` (2026-12-16/17):** the start action is *Industrial Engineering → Configuration → Start IE*, not a Settings button (Settings needs Administration rights); the start date is **set once**, not changeable until a period closes, since a change would delete or create periods and rebook credits.<br>• **Mode dropped 2026-12-26** (TD-89).| Agreed 2026-12-15 |
| TD-73 | **`ie_base` fields and access, corrected against the code** (2026-12-15).<br>• **No `ie_product_tmpl_id`** on credits: `mes.credit.product_tmpl_id` (stored related, *Style*) already exists in `mes_capture`.<br>• **No `ie_grade` or `ie_skill_evaluated`** copied onto credits: nothing reads them there, and they would go stale when a family is regraded. Skill and grade read the family.<br>• **`ie.family.code`:** a code like the other master data (§2), so imports have a key.<br>• **Garment SAM** per variant, from the operations that apply to it (`_skip_operation_line`), not Σ over all of the BoM's operations (the module doc settles where it shows).<br>• **Access:** IE engineers are MRP administrators (Peter, 2026-12-15), so `ie_base` adds no write access on BoMs, operations, work centres, product templates or sections. IE users get read access to `mes.credit`, `mes.bundle`, `mrp.routing.workcenter` and `mrp.workcenter`. | Agreed 2026-12-15 |
| TD-74 | **The archive's OB items, decided by name** (2026-12-15).<br>• **Kept (v0.4 TD-12):** BoM operation times follow the current SAM. When an operation gets a method, or its method's current SAM changes, `time_cycle_manual` becomes the current SAM and `time_mode` manual. Work orders finish with expected durations (TD-64), so these stay meaningful.<br>• **Kept (fit-gap R1, R2):** the line's warning banner shows `costs_hour ≠ 0` and a capacity other than 1.<br>• **Not built (fit-gap R3):** "no *Plan* on bundle MOs" stays a usage rule.<br>• **Dropped (fit-gap FG-16's table):** the timeSSD workflow code on the BoM (`ie_workflow_code`); it can be added if the IE asks for it. | Agreed 2026-12-15 |
| TD-75 | **Runs: difficulty and familiarity** (spec DEC-13 amended, DEC-41; amends TD-44's note).<br>• **Days:** runs are built on `credit_date`, from active production credits with a method. A late credit (booked in a later period than its credit date) never adds a production day: it takes its line and style's run on its credit date when that day is a run day, else no run (r = 1).<br>• **Class:** the style's `ie_ramp_class` (else `ie.default_class`), lowered by familiarity: none when the line's last production day of the style is within `ie.repeat_days`; else lowered by one per earlier run of the style on the line whose last production day is within `ie.return_days` (new parameter, 365, read on the run's first day); none when the run starts within `ie.repeat_days` of the IE start date.<br>• **Fields on the run:** `class_source` (`style`, `default`, `override`); `familiarity` (`new`, `return`, `repeat`, `start`); `earlier_runs` (the count). The applied `ramp_class` may be R0. The `ie.ramp_curves` parameter keeps its R0 entry for overrides. <br>• **Added 2026-12-16 (review):** runs are rebuilt per line, for all its styles, from the earliest changed `credit_date`, since a run break counts the line's production days of any style: a credit of another style can end a run.<br>• **Amended 2026-12-17 (Peter): the style class is fixed on the run** when the run is created, like its curve. A change to a style's ramp class reaches only runs that start afterwards; a running run changes only through the override, with its reason and log. A style's ramp class change no longer flags its credits. The style's *Ramp Class* and *Product Type* are tracked in its chatter.<br>• **As built in `ie_base` (2026-12-17):** the builder treats only `closed` periods as frozen, so the close builds its own `closing` period; a line is rebuilt from the earliest of a credit's date and the start of the run it was linked to; runs starting on or after the rebuild date are set aside, without their days and invisible to the walk, until reused; a run spanning the rebuild date is reset to its earlier days.<br>• **Revised 2026-12-26 (TD-86):** runs, production days, late credits, rebuilds and labels stay. The class, its default, the lowering by earlier runs, the curve, r and the override are removed.| Agreed 2026-12-15; revised 2026-12-26 |
| TD-76 | **Bundle minutes and worker-days are rebuilt for every open period on a timer** (`ie_time`), not from `write_date` watermarks or a queue of changes.<br>• **Why:** a watermark misses a source that commits after a run with an older `write_date`, and a deleted attendance leaves none. A queue needs hooks on every source (credits, grants, attendance, the completeness date) and misses any dependency outside them: a credit on D+1 changes D's bundle minutes; leaves, holidays and calendars change paid minutes. A full rebuild needs no hooks and corrects itself on every run.<br>• **How:** a scheduled job rebuilds all open periods, writing only what changed; nightly to start, hourly once the simulation (§14.3) shows it is quick enough. A change of the completeness date, *Recompute Period* and the close trigger it at once; the close rebuilds its own period.<br>• **The cost:** figures up to one run old, which monthly figures and next-day grants do not need to beat.<br>• Enrichment and runs keep their flags (TD-71, TD-75).<br>• **Added 2026-12-18 (Peter): worker-days stop at yesterday** (company-local). Today's day would read the calendar's full expected minutes, all idle, until the next run.<br>• **Added 2026-12-18 (Peter): one worker at a time.** The rebuild writes bundle minutes onto credits that syncs (late finishes) and the enrichment job also write, so one transaction for everything would lose the whole run to a single conflict. Each worker is rebuilt in its own savepoint; a failure rolls back that worker only, is logged, and the next run redoes it. Called by the scheduled job, the rebuild commits after each worker and reports progress through `ir.cron._notify_progress` (`odoo/odoo/addons/base/models/ir_cron.py:734`); the framework itself commits only between calls of a job (`:390-445`). Tests and the close never commit: the close keeps its single savepoint, all or nothing, and isolates no worker: a worker who fails during the close raises, so the close rolls back and the period returns to open with the message (a reviewer's point, adopted 2026-12-18), since a closed period has no next run. | Agreed 2026-12-17; yesterday and one worker at a time 2026-12-18 |
| TD-77 | **Grants by request and approval** (spec DEC-31 revised 2026-12-18), replacing limits by role.<br>• **States:** `requested`, `approved`, `refused` on `ie.offstandard`, with who decided and when, and a refusal reason. Only approved grants count; approved and refused grants are locked; an approver can send one back while its period is open.<br>• **The approver** is a group of its own, `ie_time.group_ie_grant_approver`, implying the line leader. Not `mrp.group_mrp_manager`, which IE engineers hold (TD-73), and not implied by the IE manager: approval is production management's decision.<br>• **Checks at approval:** the day's approved grants within the worker's paid minutes (final up to the completeness date, else the calendar's expected minutes, TD-60), and within the code's cap per worker-day (`ie.offstandard.code.max_minutes`, 0 = none). Worker-days flag days whose grants exceed paid minutes once attendance is in.<br>• **The close** refuses while a grant dated in the period is `requested`.<br>• **Removed:** `limited`, the leader limit and the parameter `ie.leader_grant_limit` (dropped from `ie_base`'s catalogue in its next version; a created one stays, unused).<br>• **Why:** `ie_time` step 1's UI check (2026-12-18) showed a line leader editing a production manager's grant, and the limit counting only leaders' grants, so a worker-day passed 60 minutes. | Agreed 2026-12-18 |
| TD-78 | **Defects as attributions on QC's inspection lines** (spec DEC-42), replacing IE's own `ie.defect`.<br>• **Model:** `ie.defect.attribution` on `qc.inspection.line`, in `ie_quality`, which bridges `qms_quality_control` and `mes_capture`; it depends on `ie_time`, `qms_quality_control` and `quality_control_mrp_oca`.<br>• **States:** editable while the inspection is `draft` or `ready`; counted when `success` or `failed`; booked on the local date of `date_done` (not `date`, the plan date); reset and cancel refused while booked in a closed period.<br>• **Derived:** credit, worker (the current holder), family, SAM, `k_def` and the deduction are written by the rebuild for open periods and frozen by the close, so the central list can be grouped by them.<br>• **Limits under concurrency:** the bundles' rows are touched (`UPDATE … SET id = id`) before the checks, since a plain `FOR UPDATE` does not refresh a repeatable-read snapshot.<br>• **Entry:** a coupon field on the attribution row; a keyboard-wedge 2D scanner or typing; `barcodes.barcode_events_mixin` can be added later. | Agreed 2026-12-18 |
| TD-79 | **Repairs** (spec §6.5, DEC-05), completing TD-25 and TD-26.<br>• **The repairer** is the worker who made the defect or someone else; always entered, by badge or name, never filled in.<br>• **When:** recorded once the inspection is confirmed; its result set from then on too, and booked on the later of the day it is set and the day the inspection's result became final, so a repair is never booked before its defect (amended 2026-12-21; first only once the inspection was final).<br>• **The result** is set by QC on the repair itself, with no re-inspection record in QMS. Its date is the day it is set, not typed.<br>• **Partly passed:** the passed pieces pass, the rest become a failed repair.<br>• **An operation is needed:** without one there is no SAM to credit, so no repair is recorded. With one, the responsibility does not matter.<br>• **Corrections:** QC returns a result to pending while its period is open. An inspection with repairs cannot be cancelled, reset or approved again until they are deleted.<br>• **The same defect found again** on a repaired piece is a failed repair, not a second attribution (a QC instruction, not a check).<br>• **Figures:** repaired pieces are not credited pieces, so they do not enter defect rates. Pending repairs do not block the close. | Agreed 2026-12-21 (Peter); **recording amended 2026-12-22 (TD-82):** a repair is scanned as a repair credit, no longer entered by badge or name on a form |
| TD-80 | **Every attributed defect ends in an outcome** (spec DEC-43): repaired, or closed without repair with a usage decision.<br>• **Why:** a defect could only end by being repaired, so pieces that are scrapped, downgraded or accepted stayed on the repair list for ever.<br>• **The decision** is a `qms.disposition`, the nonconformity's own list, set by QC on the attribution for all the pieces not repaired. A nonconformity per piece would be too heavy; it stays for serious or repeated problems. A plain *no repair* tick would not say what became of the piece.<br>• **A status** (`open`, `repair`, `repaired`, `closed`), derived from the repairs and the decision.<br>• **No effect** on IE figures or on stock: the deduction stays, and scrap and downgrades are booked with the *Scrap* form (`stock_scrap_downgrade`). So a decision can change in any period.<br>• ***Downgrade to Seconds*** (`downgrade`) is added to the dispositions, guarded.<br>• **Limit:** a failed inspection line without an attribution has no outcome; it stays on the inspection. | Agreed 2026-12-21 (Peter) |
| TD-81 | **Quality analysis is QC's** (spec DEC-44).<br>• **IE:** no quality report of its own and no line rate. The worker and family defect rate is computed where skill reads it (§8.1, `ie.skill.evaluation.defect_rate`) from the worker-day family lines' `defective_qty` and `qty`; failed repairs by repairer are a grouping of the repairs list.<br>• **QC's line:** a bridge module, `qms_quality_report_mes` (`qms_quality_report`, `mes_capture`; installed automatically with both), gives an inspection the line of its order's bundles when they share one, before the work orders' work centre. Work orders exist on few orders (155 of 2,000 on test) and carry the BoM's planned work centre, not the line that sewed the bundles.<br>• **Defects by operation** for QC: a pivot on `ie_quality`'s defect follow-up, without workers (`ie_quality` step 3). | Agreed 2026-12-22 (Peter) |
| TD-82 | **Repairs are scanned as credits** (spec DEC-45, MES-26), replacing repairs entered on a form (TD-79's recording).<br>• **`mes.credit.kind`** `production` / `repair`. The unique index on active credits covers `production` only; a bundle operation may hold several repair credits over time.<br>• **The scan:** `mes.scan.event_type` `repair` (the *Repair* key or the `MES-REPAIR` card, then a coupon). Judging asks the hook `mes.credit._mes_repair_clearance(bundle, operation)` for the pieces cleared for repair; `mes_capture` answers none, `ie_quality` answers the open pieces of the defects of confirmed inspections that name that operation. Cleared: a repair credit with `qty` = those pieces. Not: `review`, type `repair_not_cleared`. A repair credit never touches the production credit.<br>• **Order:** a coupon's repair starts are judged like production scans (TD-55) among its repair credits still pending a result: the earliest holds the cleared pieces, a decided repair credit stands. The worker's scans of the coupon after their repair start belong to the repair: the first after the repeat window is its finish.<br>• **`ie.repair` stays as the allocation:** one line per defect the repair credit covers (`credit_id`, `attribution_id`, `qty`, `result`), created by `ie_quality` when the credit is created. QC's pass, fail, partly passed, return to pending and the outcomes (TD-80) work on these lines as before. The repairer is the credit's worker.<br>• **Figures:** the repair credit's earned minutes are its passed lines' pieces × SAM (`ie_quality` sets `ie_em_gross`); its booking is the later of the result date and the inspection's final date, empty while nothing is decided (`ie_quality` extends the booking). Its bundle minutes come from its own scans, on its credit date, like any credit (§6.3).<br>• **Worker-days** (`ie_time`): `em_production` and `qty` count production credits only; `em_repair` the repair credits; `em_gross` both. The further earned minutes of `ie_time` step 5 (D13) are no longer used by `ie_quality`; the extension point stays.<br>• **By hand:** a supervisor, or QC from the defect, sets a repair credit by hand (`source = manual`), with no bundle minutes. | Agreed 2026-12-22 (Peter) |
| TD-83 | **Skill: family results as data, the grade decided by the IE** (spec DEC-29 revised), replacing `ie.qualification` and its confirmations (§8).<br>• **`ie.skill.evaluation`** per close × worker × family: the window's figures and the result `proven` / `below` / `not_evaluated`, with the family's grade as it was (a snapshot; only skill-evaluated families are evaluated), so closed periods never change when master data does.<br>• **`ie.skill.family`** per worker × family: the current result and the evaluation it comes from; the history is the evaluations.<br>• **`ie.worker.period`** per worker × period: the profile's grade (from the families proven at the previous close), the approved grade, the proposal (`upgrade` / `downgrade` / none) and its target grade, `inactive`. The approved grade is a plain field written by decisions and the close, never a compute, so it freezes at the close.<br>• **`ie.grade.decision`** keeps every proposal's outcome and every grade set by hand or by inactivity: worker, period, from, to, kind (`approve`, `reject`, `manual`, `inactivity`), reason, user, date. A rejection needs a reason.<br>• **The close** evaluates, refreshes the families, then creates the next period's records: the approved grade carried, unless a decision already made in that period stands; the proposal when the profile's grade differs; inactivity applied. A proposal is recreated at every close while it differs.<br>• **No** `qualified`, warning, failure count or per-family lapse. Parameters `ie.fails_to_lose` and `ie.lapse_days` give way to `ie.inactive_days` (365; 180 until 2026-12-23). <br>• **Amended 2026-12-26 (TD-85):** the profile counts each family's grade at the close, not the snapshot, and G2 needs a Grade B or A family.| Agreed 2026-12-22 (Peter) |
| TD-84 | **The bonus module** (`docs/modules/ie_incentive.md`; spec DEC-46).<br>• **No step of its own in the close:** the monthly figures are written with the worker-days' rebuild, which the close runs for its period. They depend on nothing `ie_skill`'s step writes, which only touches the next period.<br>• **Ramp lines per run day,** with the ramp allowance (TD-OPEN-15).<br>• **Output above paid time:** a figure on the worker-day and a count on the period; nothing blocked.<br>• **Reports:** 8.6, 8.8's observed runs and 8.13 (line and style efficiency) here, the worker's monthly sheet (8.14) as its last step; 8.12 deferred. <br>• **Amended 2026-12-26:** ramp lines per ramp day (TD-86); no leeway, mode or payable flag (TD-89).| Agreed 2026-12-23 (Peter) |
| TD-85 | **Family scores, and the grade derived from them** (spec DEC-11 revised).<br>• **On `ie.family`:** `score_q`, `score_h`, `score_j` (1 to 3), a note, and a chatter that keeps each change with who and when. The three are given together or not at all.<br>• **`grade` becomes a non-stored compute:** the rule in force today for the current company. Families are shared by all companies while parameters belong to one, and a stored grade would go stale on the day a threshold changes. It can no longer be grouped by in lists.<br>• **`ie.family._ie_grade_on(date, company)`** gives the grades for a close: the scores as they are, the thresholds in force on the date.<br>• **The thresholds** are one parameter, `ie.family_grades`. `ie.grades` rows gain a fourth value, the families of Grade B or A.<br>• **At the close** (`ie_skill`) the evaluation keeps the grade as a snapshot, empty for a family without scores; **the profile reads the grade at the close**, so a new grade reaches every worker. Until now it read the snapshot of each worker's last evaluation, which would have kept an old grade for whoever no longer works in the family.<br>• **No dated scores:** a close uses the scores of its moment, the evaluations keep what was used, the chatter keeps the rest. | Agreed 2026-12-26 (Peter) |
| TD-86 | **Ramps as records of their own, in `ie_incentive`** (spec DEC-13 revised).<br>• **A run is a fact, a ramp is a pay decision.** `ie_base` keeps runs, their days and their label. `ie_incentive` holds `ie.ramp`, next to the threshold it lowers, the worker-days its estimate needs and the reports.<br>• **The key is line × style × method** (spec §8.2): credits already carry the method (`ie_method_id`), and a new version of the OB keeps it.<br>• **Before the run.** A request keeps its request date. It attaches to the run the line is in on that date, by the builder's own break rule, else to the first run of the style that starts after it. A run record deleted by a rebuild releases its ramps, which attach again the same way.<br>• **The operation's days** are not stored for every operation: they are the distinct dates of the run's production credits with that method, booked on their own date. Closed months cannot change them, since credits booked there are frozen. `ie.ramp.day` stores them for ramps only, with r.<br>• **The 90-day rule** compares the run's first day with the line's last production day of the style before it (`date_previous` on the run). A request not decided yet that breaks it is refused by the system, with that reason; an approved ramp stands and gets a warning (Peter, 2026-12-26).<br>• **Refreshed** in the worker-day rebuild's preparation (`_ie_prepare`, §6.4), so the close uses the same code.<br>• **Alternative set aside:** r on every operation day of every run, about 3,000 rows a month, nearly all of them 1.<br>• **Decided one at a time,** with no bulk approval. | Agreed 2026-12-26 (Peter) |
| TD-87 | **SAM versions by approval** (spec DEC-47, §3.3), on TD-77's pattern.<br>• **States** `requested`, `approved`, `refused` on `ie.sam.version`; only approved versions are found by `_ie_sam_at`. Decided versions are locked; an approver can send one back while its date is not closed.<br>• **Nobody approves their own:** `requested_by_id` is whoever last set the SAM or its date, not only the creator, so a change by a second engineer moves it.<br>• **The approver** is a group of its own, `ie_base.group_ie_sam_approver`, implied by no other.<br>• **Effects move to the decision:** operation times and the re-rating of open credits run on approval and on sending back, no longer on creation.<br>• **Bulk:** *Approve* works on a selection of the list.<br>• **Versions that exist at the upgrade** become approved: they are the standards in use. | Agreed 2026-12-26 (Peter) |
| TD-88 | **Parameters under control** (spec DEC-47, §12.1).<br>• **The group** `ie_base.group_ie_parameter_manager`; IE managers read parameters and no longer write them.<br>• **The check is in code,** on `base.time.parameter` and its versions, for codes starting with `ie.`: record rules and access rights cannot do it, since `base_time_parameter.group_time_parameter`, which payroll managers hold, has all rights on every parameter.<br>• **Locked once in force:** a version whose date has come cannot be changed or deleted, and a new one must lie ahead, on the first day of a month (company-local). IE's parameters themselves cannot be renamed, retyped or deleted.<br>• **Values are checked when entered,** so a badly formed list is refused on the screen and not by the close.<br>• **A history,** `ie.parameter.change`: version date, old and new value, who, when. A model of its own rather than a chatter on OCA's parameter, which would appear on payroll's parameters too.<br>• **The system is exempt** (elevated rights): *Start IE* and the upgrades create and convert parameters, and the simulation's scripts can set them. | Agreed 2026-12-26 (Peter) |
| TD-89 | **No leeway and no mode** (spec DEC-07 and DEC-16 removed).<br>• **Fields removed:** `mode` on the period; `leeway`, `im`, `m2`, `mode` and `payable` on the monthly record; `leeway` and `em_before` on its family lines, which stay for the sheet and the reports. `excess` = max(0, `em_net` − `tm`).<br>• **Parameters retired:** `ie.mode`, `ie.k_learn`, `ie.leeway_cap`, `ie.default_class`, and the three left unused earlier (`ie.fails_to_lose`, `ie.lapse_days`, `ie.leader_grant_limit`). The upgrade deletes them (`ie.default_class` in step D, when the run builder stops reading it; the others in step B), so that management's screen shows only values that do something. They exist on the test instance only.<br>• **The payroll read** loses `mode` and `payable`; nothing reads it yet. | Agreed 2026-12-26 (Peter) |

### 0.2 Review of v0.4's decisions (spec OPEN-16)

| v0.4 | Subject | In v1.0 |
|------|---------|---------|
| TD-01 | Naming `ie_*`, `mes_*` | Kept (Agreed 2026-10-21) |
| TD-02 | `ie.period` | Kept (Agreed) |
| TD-03 | Groups | IE's four groups kept (Agreed); MES groups revised (§3.1) |
| TD-04 | Cadence: built by jobs, frozen at close | Kept (Agreed) |
| TD-05 | Production record layer | Superseded by TD-54 |
| TD-06 | Scan journal | Kept, revised (`mes.scan`, §3.5) |
| TD-08 | Event time rule | Superseded: device time + learned offset (MES §5.5) |
| TD-10 | Line on the MO | Superseded: line on the bundle |
| TD-11 | Credit date = local date of the credit | Kept (Agreed), from the start scan |
| TD-12 | SAM versions per method | Kept, with operation times following the current SAM (TD-74) |
| TD-13 | IE's own parameter helper | Superseded by TD-61 |
| TD-14 | Badges resolved with elevated rights | Kept |
| TD-19 | Time accounting per worker-day | Kept, revised (§6.4) |
| TD-20 | `attendance_through` on the period | Kept |
| TD-21 | Bundle time inside attendance intervals | Superseded (spec v1.1: no intervals) |
| TD-22 | Blocking exceptions | Superseded by the review list (§3.8) |
| TD-24 | Defects with DD at the credited SAM | Kept, against the credit's current holder (§7.1, TD-78) |
| TD-25 | Repair credit on pass | Kept (spec DEC-05 Agreed); rules in TD-79 |
| TD-26 | QC users record defects and repairs | Kept: in their inspections (TD-78); line leaders record repairs as pending, QC sets the result (TD-79) |
| TD-27 | Single scan | Superseded by start + finish scans (spec DEC-26) |
| TD-28 | No Odoo timer | Kept, extended by TD-64 |
| TD-29 | One stretch per work order | Superseded by TD-59 |
| TD-30 | Worker field edit on the work order | Superseded by credit moves in the back office (§3.9) |
| TD-31 | Grants of minutes | Kept (Agreed); approved by request and approval since 2026-12-18 (TD-77) |
| TD-32 | Daily cap | Superseded by limits by role, then on 2026-12-18 by approval with the paid-minutes check and caps per code (TD-77) |
| TD-33 | Bundle time ignores grants | Kept |
| TD-34 | Station protocol | Kept (MES-04) |
| TD-35 | No maintenance link | Kept (Agreed) |
| TD-36 | R5: BoM lines not assigned to operations | Withdrawn: nothing calls `button_finish` any more |
| TD-37 | IE's own master data in timeSSD's shape | Kept (Agreed) |
| TD-38 | Machine principle for tiers | Superseded: no machine classes |
| TD-39 | Scope changes of chunk 3 | Kept: runs in `ie_base`, `ie_incentive` in v1 |
| TD-40 | Daily figures, ratios of sums | Kept, revised (§6.4) |
| TD-41 | IE scope per period | Kept (spec DEC-14) |
| TD-42 | Skill evaluated at close | Kept, revised to family results and grade decisions (§8, TD-83) |
| TD-43 | Learner factor per family per month | Kept, simplified to one factor; dropped 2026-12-26 with the leeway (TD-89) |
| TD-44 | Production runs | Revised (TD-75, §5.7); since 2026-12-26 without a class: ramps by approval (TD-86, §9.1) |
| TD-45 | Fitted profiles shown | Superseded: observed-curve report only |
| TD-46 | θ per day, excess per month | Kept (Agreed); lowered per ramped operation since 2026-12-26 (§9.2) |
| TD-47 | Monthly record | Kept, revised (`ie.worker.period`) |
| TD-48 | Close: checks, order, background job, no reopen | Kept. No reopen is in spec DEC-33; the background job agreed 2026-12-18 (Peter), as built in `ie_base` (§10) |
| TD-49 | Payroll pulls the closed record | Kept (Agreed); refusing open periods is in spec §11.5 |
| TD-50 | Eligibility | Superseded: dropped |
| TD-51 | Parameter dates | Agreed 2026-12-18 (Peter; spec DEC-21a) |
| TD-52 | Conversion cost before `ie_valuation` | Kept; the hand-over is deferred with valuation |

### 0.3 Fit-gap decisions on master data (agreed 2026-10-20)

Version 1.0 first dropped these through the design review's summary, without a decision. Their status since 2026-12-12 (spec DEC-38):

| Fit-gap | Subject | In v1.0 |
|---------|---------|---------|
| FG-16 | Master data follows timeSSD: products, groups, machines, methods | Restored: product types and machine types in `ie_base`; groups as `mes.section` in `mes_capture` (TD-69) |
| FG-17 | A family's methods share one machine type | Restored (TD-69) |
| FG-18 | The skill-evaluated switch sits on the machine type, defaulting from complexity | Restored; the family follows its machine type (TD-69) |
| FG-19 | Product type from the style | Restored, on the product template (TD-69) |
| FG-20 | Default precedence from sections | Deferred with line engineering |

---

## 1. Modules, dependencies and build order

| # | Module | Holds | Depends on |
|---|--------|-------|------------|
| 1 | `mes_capture` | Bundles, sections and tickets, terminals and their tokens, scans, credits, judging, the review list, the sync endpoint with its network and token checks, the supervisor group and settings | `mrp` (step 1), `hr` (step 2) |
| 2 | `mes_terminal` | The PWA at `/mes`: shell, service worker, local queue, reference set, scanner input, feedback, undo, setup | `mes_capture` |
| 3 | `ie_base` | Machine types, families with their scores and grade, methods, SAM versions and their approval, product types; IE fields on BoM operations, product templates, variants, work centres and credits; the IE start date; booking and credit enrichment; production runs; periods and the close framework; parameters and their control; IE groups | `mes_capture`, `base_time_parameter_strict` |
| 4 | `ie_time` | Off-standard codes and grants; completeness date; bundle minutes; worker-days with paid, granted and net minutes, earned minutes, family shares and idle time | `ie_base`, `hr_attendance_day` |
| 5 | `ie_quality` | Attributions of QC's inspection lines to bundle operations; clearance for repair and the repair lines of repair credits, with QC's results; deductions on worker-days (TD-78, TD-82) | `ie_time`, `qms_quality_control`, `quality_control_mrp_oca` |
| 6 | `ie_skill` | Skill evaluation, family results, grade proposals and decisions, inactivity, the monthly record (skill part), the close's skill step (TD-83) | `ie_quality` |
| 7 | `ie_incentive` | Ramps with their requests and approval, θ per day, threshold, excess, the monthly record (pay part), the payroll read, the reports | `ie_skill` |

- **Not built in v1:** `ie_line`, `ie_valuation`, `ie_realtime` (spec §15).
- **Dependencies are additive.** `mes_capture` depends only on core. Every IE rule about MES records is added by inheritance (TD-58).
- `hr_attendance_day` brings `hr_contract`; `qms_quality_control` brings `qms_catalog`, `qms_nonconformity` and `quality_control_oca`. All are installed on the instance.

**Build order and readiness:**

| Step | Module | Ready when |
|------|--------|-----------|
| 1 | `mes_capture` | The capture parts of TC-CAP-01 to 05 (credits, repeats, conflicts, undo on the server, unscanned operations and credits by hand) and TC-EM-08 (credit date) pass as model tests, with arrival order not changing the outcome; the sync route answers `curl`. Done 2026-12-14 (75 tests) |
| 2 | `mes_terminal` | Installed, routes checked with `curl` (done 2026-12-14). TC-CAP-04 (the undo on the device), TC-CAP-09, TC-CAP-10 and the manual terminal checks (§14.3) run when the terminal hardware is ready, in parallel with the IE modules, and do not block them (Peter, 2026-12-14). V5 runs with the simulation (§14.3) |
| 3 | `ie_base` | Credits carry their booking, method, SAM and earned minutes; TC-EM-07, TC-CAP-06 (booking a late scan in the open period), TC-PER-03 (the start date), the refusal part of TC-EM-09 and the run cases TC-CO-01 to 07 pass. Done 2026-12-17 (steps 1–3.1; 55 tests; UI checked; module doc `docs/modules/ie_base.md`) |
| 4 | `ie_time` | TC-TA-01 to 09, the bundle minutes of TC-CAP-01, 07 and 08, TC-MET-01, 02 pass (M1 without deductions; TC-MET-01's 76.4% in `ie_quality`). The simulation (§14.3) is built with it. Done 2026-12-18 (steps 1–3, 47 tests; UI checked; module doc `docs/modules/ie_time.md`) |
| 5 | `ie_quality` | TC-EM-01 to 06, 09, 10 pass, and TC-MET-01's M1 (76.4%). Done 2026-12-23 (steps 1–5, 49 tests; UI checked) |
| 6 | `ie_skill` | TC-SK-01 to 14 pass. Done 2026-12-23 (steps 1–2, 26 tests; UI checked, except proposals, which need a first close). Changes of 2026-12-26 below |
| 7 | `ie_incentive` | TC-INC-01 to 13, TC-MET-03, TC-PER-01, 02, TC-PAY-01, 02 pass. Done 2026-12-24 (steps 1–4, 28 tests; UI checked) |

IE starts in production once steps 1–7 and the changes below pass their P1 cases and the setup of §15 is done.

**Order agreed 2026-12-14 (Peter):** the IE modules follow `mes_capture` without waiting for terminal hardware: credits by hand and the simulation feed them. When the hardware is ready, the device checks run and one line pilots the terminals alongside the IE work, so scanning discipline settles before IE starts. `mes_capture` step 3 (manual transfer, MES-14) stays later.

**Replaced 2026-12-18 (Peter)** by `docs/Roadmap — Path to Shadow Mode v0.1.md`: nothing reaches production or a real line before every workstream is ready, documented and approved. The device checks, V5 and ticket trials run on the test instance with test data; the simulation comes after the code base as the stability gate; no one-line pilot before go-live.

**Changes of 2026-12-26** (TD-85 to TD-89), in this order. Each step leaves every module installable and its suite passing; a step on two modules is delivered together, and upgrading `ie_base` upgrades the modules above it in the same run.

| Step | Modules | Content | Ready when |
|------|---------|---------|-----------|
| A | `ie_incentive` step 5 | The leeway, incentive minutes, M2, mode and payable out (TD-89) | TC-INC-01 to 04, 09, TC-PAY-01 pass |
| B | `ie_base`, `ie_skill` | Family scores and the derived grade; the grading thresholds; the Grade B or A condition; the family's grade at the close; the period's mode and the retired parameters out (TD-85, TD-89) | TC-SK-08, 09, 12, 15, 16 pass |
| C | `ie_base` | SAM approval; the parameter managers, the lock, the value checks and the history (TD-87, TD-88) | TC-EM-07, 11, TC-INC-10, the SAM part of TC-TA-09 pass |
| D | `ie_base`, `ie_incentive` | The class, curve, r and override out of runs, with `ie.default_class`; `ie.ramp` with requests, approval, operation days, the estimate and θ (TD-86) | TC-CO-01 to 08, TC-INC-07, 08, the ramp part of TC-TA-09 pass |
| E | `ie_incentive` | Reports: requests and allowance against the estimate, runs against the curves of their ramps, the worker's sheet (§11) | Their totals match the cases |

- **A comes first** because `ie_incentive` reads the parameters and the period's mode that B removes.
- **Until D is in,** no period is closed on the test instance: a close is final and would use the old rules.

---

## 2. Conventions

| Topic | Rule |
|-------|------|
| Names | `name` is `Char(required=True, translate=True)` on master data; generated names (bundles) are not translated. |
| Codes | `code` is `Char(required=True)`, unique per table (SQL constraint). |
| Minutes, SAM | `Float(digits=(16, 4))`. Full precision; rounding for display only. |
| Quantities | The *Product Unit of Measure* precision. |
| Datetimes | UTC, as Odoo stores them. |
| Local dates | Stored `Date` fields in the timezone of the company's working calendar (`company.resource_calendar_id.tz`, Asia/Ho_Chi_Minh on the instance). Every grouping by day or period uses them. |
| Company | Business records carry `company_id`. Master data (machine types, families, methods, SAM versions, product types, sections, codes) is shared. |
| Writes by the system | Builders, jobs and the judging code run with elevated rights; user actions run as the user. |
| Settings and parameters | Values that pay or skill figures use are dated parameters (TD-61). Values that govern capture or data entry are company settings (TD-62). |
| Chatter | Models with a chatter are created with `mail_create_nolog` (`odoo/addons/mail/models/mail_thread.py:315`), so creation writes no message. |
| Tests | `TransactionCase`. Fixtures creating core records (`product.*`, `res.partner`, `res.users`) are `post_install`. No `HttpCase` on this image: routes stay thin and their logic lives in model methods. |
| Scripts | Scripts run through `odoo shell` live outside `addons/`, since auto-reload restarts the server for any `.py` under it. |

---

## 3. `mes_capture`

### 3.1 Groups and access

**The supervisor group** (TD-68, MES-21): `mes_capture.group_mes_supervisor`, *Supervisor*, in its own category *Shop Floor* under Manufacturing.
- It implies `base.group_user` only, and `mrp.group_mrp_manager` implies it.
- It reads MOs, BoMs, operations and work centres through read access the module adds, and holds no MO editing or stock rights.
- **Who:** MRP administrators automatically; line leaders and production managers by hand.
- **Planners** use core's `mrp.group_mrp_user`: bundles, tickets, generation.
- **Terminals are not users.** They hold a token (TD-56) that only the sync endpoint accepts; MES has no terminal group.

| Model | MRP user | Supervisor | MRP manager |
|-------|----------|------------|-------------|
| `mes.bundle` | read, write, create | read, write, create | all |
| `mes.section` | read | read | all |
| `mes.terminal` | — | read, write, create (token fields: system administrators only) | all |
| `mes.scan` | read | read | read |
| `mes.credit` | read | read, write, create | read, write, create (as supervisor) |
| `mes.review` | read | read, write | read, write |

- **Company rules** limit bundles, terminals, scans, credits and review items to the user's companies. Sections are shared master data.
- **Credits are written** only by the judging code and by supervisors' actions (§3.9). Their fields are read-only in views.
- **Nobody deletes** scans or credits; undone and superseded credits are archived (§3.6).
- **Two-factor login** is enforced for all employees through core's `auth_totp_mail_enforce` (MES-20, setup §15).

### 3.2 `mes.bundle`
`_inherit = ["mail.thread"]`.

| Field | Type | Notes |
|-------|------|-------|
| `name` | Char | Set once at creation: `<MO name>-<number, 2 digits>`, e.g. `WH/MO/00412-03`. Never recomputed: a backorder renames its MO (`odoo/addons/mrp/models/mrp_production.py:1918-1919`) and printed tickets must keep matching |
| `production_id` | Many2one `mrp.production` | Required, index, `ondelete='restrict'` |
| `number` | Integer | Within the MO. Unique `(production_id, number)` |
| `product_id`, `product_tmpl_id` | Many2one | Related from the MO, stored. `product_tmpl_id` is the style |
| `qty` | Float | Required, > 0. Refused on write once the ticket is printed (step 1) or a credit exists (step 2) |
| `shade` | Char | Advisory |
| `line_id` | Many2one `mrp.workcenter` | Required. Default: the MO's last bundle line, else empty |
| `state` | Selection | `open` / `cancelled` |
| `cancel_reason` | Char | Required to cancel |
| `printed_at` | Datetime | First ticket print |
| `operation_count`, `credited_count` | Integer | Non-stored: the MO's BoM operations, and those with an active credit |
| `company_id` | Many2one | Related from the MO, stored |

**Rules:**
- **Operations** are the MO's BoM operations that apply to its variant: `_skip_operation_line(product)` false (`odoo/addons/mrp/models/mrp_routing.py:167-179`), ordered by `sequence`. The last operation is the highest sequence.
- **Generation** (`mes.bundle.generate`, transient), for one MO:
  - mode *by size*: a bundle size, default from the setting `[P 50]`, with the last bundle taking the remainder of the MO quantity not yet bundled;
  - mode *list*: quantities typed per bundle;
  - shade and line for all; numbering continues after the MO's highest number.
  - The difference between the bundled total and the MO quantity is shown, not refused.
  - Only for MOs in state `confirmed`, `progress` or `to_close` with at least one operation.
- **Cancelling** needs a reason. A bundle with an active credit cannot be cancelled until its credits are moved or removed (§3.9).
- **MO hooks** (by inheritance, calling super first):
  - `_action_cancel` (`odoo/addons/mrp/models/mrp_production.py:1756`) cancels the open bundles of MOs that end up cancelled, reason "MO cancelled". It is used rather than `action_cancel` because cancelling stock moves cancels the MO through `_action_cancel` directly (`odoo/addons/mrp/models/stock_move.py:617-622`); a flexible-BoM MO may end up done instead (`mrp_production.py:1795`);
  - marking done with a backorder: `button_mark_done` sets a context key, and `_split_productions` (`mrp_production.py:1878`) moves the original's open bundles without a credit on their last operation to the backorder that follows it (TD-63). Without the key (split wizard, subcontracting) nothing moves.
- **Deleting** a printed bundle, or one with any scan or credit, is refused; it is cancelled instead.
- **Splitting and merging MOs** that have open bundles is refused, in `_pre_action_split_merge_hook` (`mrp_production.py:2794`), which both `action_split` and `action_merge` call.
- **Code-level specification:** `docs/modules/mes_capture.md`.

### 3.3 Sections, tickets and codes
- **Sections** (MES-22, TD-69): `mes.section` (code, name, sequence, active), shaped like timeSSD's Group, shared master data. `mrp.routing.workcenter.mes_section_id` names an operation's section. Not related to `qms.object.part`: aligned by codes only (FG-26). Details: `Bundle Tickets — Design Note v0.1.md` §4–5.
- **Report:** `mes_capture.action_report_bundle_ticket`, QWeb PDF on `mes.bundle`.
  - **One ticket per section:** in the order of each section's first operation; operations without a section form one ticket titled with the style.
  - **Header:** bundle name and size, largest; section and "*n* of *N*"; style, quantity, shade, line, MO.
  - **Coupons:** the operation's number in the whole OB and its name, large; the bundle name and quantity; the barcode; the code in plain text.
- **Barcode:** the QWeb `barcode` widget, which embeds the image (`odoo/odoo/addons/base/models/ir_qweb_fields.py:741-781`), so the PDF renderer fetches nothing over HTTP. The value is `M<bundle id>-<operation id>` (TD-57); the symbology is the company setting `mes_coupon_symbology`, Code 128 or QR (MES-23).
- **Paper format:** the report's own format, editable in Odoo (TD-OPEN-11, decided by the pilot).
- **Printing** sets `printed_at` once. Reprints show the same codes. Cancelled bundles are not printed.
- **Badges:** core's employee *Badge ID* and *Print Badge* report (`odoo/addons/hr/models/hr_employee.py:145, 625-627`; `odoo/addons/hr/report/hr_employee_badge.xml`).

### 3.4 `mes.terminal`

| Field | Type | Notes |
|-------|------|-------|
| `name` | Char | e.g. "Line 3 – station 12" |
| `identity_timeout_min` | Integer | *Forget Worker After (min)*: the idle time after which the terminal forgets the worker; default the company's `mes_identity_timeout_min`; > 0. No modes (MES-03) |
| `line_id` | Many2one `mrp.workcenter` | Default line, for display |
| `token_index` | Char, index | The token's first 8 characters, for look-up. `groups="base.group_system"` |
| `token_hash` | Char | SHA-256 of the token. Never shown; `groups="base.group_system"`, written with elevated rights after an access check |
| `has_token` | Boolean | Stored, written with the token fields; for display and filters |
| `token_set_at`, `token_set_by` | Datetime, Many2one `res.users` | |
| `active` | Boolean | |
| `last_sync_at`, `queued_count`, `app_version` | Datetime, Integer, Char | From each sync (§3.10); added in step 2 |
| `stale` | Boolean, non-stored | No sync for `[P 60 min]` during the company calendar's working hours |
| `last_ip` | Char | Address of the last accepted sync |
| `refused_count`, `last_refused_at`, `last_refused_reason` | Integer, Datetime, Char | Refusals of requests carrying this terminal's token (TD-67) |
| `company_id` | Many2one | |

**Terminal token** (supervisor actions, TD-56):
- **New token:**
  - It generates a random token (`secrets.token_urlsafe(32)`) and stores only `token_index` and `token_hash`, replacing any earlier token at once.
  - It shows the token once, as a setup QR holding the server URL, the terminal's ID and the token. It is never shown again. The QR is drawn in Python (`ir.actions.report.barcode`), never through the `/report/barcode` URL, which would put the token in the request logs.
  - Issuing and revoking post a message in the terminal's chatter.
- **Revoke** empties `token_index` and `token_hash`.
- **Look-up:** the endpoint finds the terminal by `token_index` and compares the hash with `hmac.compare_digest`. An archived terminal is refused.

### 3.5 `mes.scan`: the journal
One row per event received. Rows are append-only, except the result fields the judging code updates.

| Field | Type | Notes |
|-------|------|-------|
| `uuid` | Char | Client event ID. Unique, required |
| `event_type` | Selection | `scan` / `repair` / `undo`; `repair` after the *Repair* key or the `MES-REPAIR` card (TD-82) |
| `undo_uuid` | Char | For `undo`: the scan it cancels |
| `terminal_id` | Many2one `mes.terminal` | Required |
| `badge`, `coupon` | Char | As read |
| `device_time` | Datetime | Sent in milliseconds since the epoch (UTC) |
| `clock_offset_ms` | Integer | Server minus device, as known when the scan was made |
| `clock_verified` | Boolean | False when the terminal had not synced since starting |
| `scan_time` | Datetime | `device_time + clock_offset_ms`, indexed |
| `received_at` | Datetime | |
| `employee_id` | Many2one `hr.employee` | From the badge, with elevated rights (`hr_employee.py:145`, readable by HR officers only) |
| `bundle_id`, `operation_id` | Many2one | From the coupon |
| `result` | Selection | `start`, `finish`, `repair_start`, `repair_finish`, `ignored`, `conflict`, `review`, `undone`, `undo_applied`, `undo_refused`, `error` |
| `message` | Char | |
| `credit_id` | Many2one `mes.credit` | |
| `company_id` | Many2one | The terminal's |

**Indexes:** `(employee_id, scan_time)`; `(bundle_id, operation_id)`.

### 3.6 `mes.credit`

| Field | Type | Notes |
|-------|------|-------|
| `bundle_id` | Many2one `mes.bundle` | Required, index |
| `operation_id` | Many2one `mrp.routing.workcenter` | Required |
| `production_id` | Many2one | Related from the bundle, stored |
| `line_id` | Many2one `mrp.workcenter` | The bundle's line when the credit was created; not changed afterwards |
| `qty` | Float | The bundle quantity, copied |
| `employee_id` | Many2one `hr.employee` | Required, index |
| `source` | Selection | `scan` / `manual` |
| `kind` | Selection | `production` / `repair` (TD-82); `qty` of a repair credit is the pieces cleared for repair when it was judged |
| `fixed` | Boolean | Set by a supervisor's credit, move or removal. The judging code no longer changes the worker |
| `removed` | Boolean | Removed by a supervisor: archived, and its scans cannot recreate it |
| `note` | Char | The reason of the last supervisor action |
| `start_scan_id`, `finish_scan_id` | Many2one `mes.scan` | |
| `date_start` | Datetime | The start scan's time, or the moment it was set by hand |
| `date_finish` | Datetime | The finish scan's time, if any |
| `credit_date` | Date | Local date of `date_start` (TD-11) |
| `set_by_id`, `set_at` | Many2one `res.users`, Datetime | For credits set or moved by hand |
| `active` | Boolean | False for undone or superseded credits |
| `company_id` | Many2one | |

- **Uniqueness:** a partial unique index on `(bundle_id, operation_id)` where `active` and `kind = 'production'` (TD-82).
- **Hook** `_mes_repair_clearance(bundle, operation)`: the pieces cleared for repair, 0 in `mes_capture`; `ie_quality` overrides it.
- **Index:** `(employee_id, date_start)`.
- **Hook** `_mes_change_refusal()` returns False, or the reason a change is refused; `_mes_can_change()` is its negation. `ie_base` overrides the first to refuse changes to credits booked in closed IE periods (TD-58).

### 3.7 Judging (TD-55)
`mes.scan._mes_receive(events, terminal)` handles a batch in order and returns one acknowledgement per event:

1. **Duplicate:** an event whose `uuid` already exists returns its stored result, and nothing else happens.
2. **Store** the event with its times (§3.5).
3. **Undo:**
   - It is applied when its target exists, was made on the same terminal, and the gap between the two device times is within the undo setting `[P 60 s]`.
   - The target becomes `undone`, this event `undo_applied`, and the target's coupon is re-judged (step 6).
   - Otherwise this event is `undo_refused`.
4. **Resolve:**
   - the badge to an active employee of the terminal's company;
   - the coupon (`^M(\d+)-(\d+)$`) to a bundle of that company and one of its operations.

   An unknown badge or coupon, or a cancelled bundle, gives `review` and a review item.
5. **Unverified clock:** the scan is judged normally, plus a review item (spec §4.4).
6. **Re-judge the coupon.** Take its scans with result in (`start`, `finish`, `ignored`, `conflict`), sorted by `scan_time`.
   - **If the coupon's credit was removed by a supervisor,** its scans are `ignored` and no credit is made.
   - **If the coupon has a `fixed` credit,** its worker stands. Their scans are judged as below, and every other worker's scan is `conflict`.
   - **Otherwise** the first scan's worker holds the credit, and that scan is `start`.
   - **The holder's first scan more than the repeat setting `[P 30 s]` after the start** is `finish`. Their other scans are `ignored`.
   - **Other workers' scans** are `conflict`.
   - **The active credit** is created or updated to match: worker, start, finish, `credit_date`. When it changes, `_mes_can_change()` is checked first; if it refuses, the current holder stands and the other worker's scans are `conflict`.
   - **Review items** of type `conflict` are opened for conflicting scans, and resolved for scans no longer in conflict.
   - **If no scan remains** (all undone), the credit is archived.
6a. **Repair scans** (TD-82, MES-26). A `repair` event re-judges the coupon's repair starts among its repair credits still pending a result, in scan-time order: the earliest whose worker has no pending repair credit on the coupon holds the pieces `_mes_repair_clearance` returns, as a repair credit (`kind = repair`), and the scan is `repair_start`; a repair start with nothing cleared, or after another worker's pending repair credit holds the pieces, is `review` with a `repair_not_cleared` item. A worker's plain scans of the coupon after their own repair start, before their next repair start, are taken out of step 6: the first after the repeat window is `repair_finish`, the rest `ignored`. A decided repair credit stands.
7. **Messages** for the terminal: "Started", "Finished", "Already started", "Credited to another worker, saved for checking", and so on.

**Errors:** each event runs in a savepoint; an unexpected error stores the event with result `error` and an `error` review item, so a bad event never blocks a terminal's queue. A concurrency failure (serialization, deadlock, lock not available) is not such an error: it fails the whole sync, which Odoo retries (`mes_capture` step 2.1, TD-70).

**Concurrency:** the coupon's rows are locked (`SELECT … FOR UPDATE` on the bundle) while it is re-judged, so two batches touching one coupon are applied one after the other.

### 3.8 `mes.review`: the review list

| Field | Type | Notes |
|-------|------|-------|
| `review_type` | Selection | `conflict`, `unknown_badge`, `unknown_coupon`, `cancelled_bundle`, `clock`, `unscanned`, `repair_not_cleared`, `error` |
| `scan_id` | Many2one `mes.scan` | For scan items |
| `bundle_id`, `operation_id` | Many2one | |
| `employee_id` | Many2one | The scanning worker, when known |
| `date` | Date | Local date of the scan, or of detection |
| `state` | Selection | `open` / `resolved` / `dismissed` |
| `resolved_by`, `resolved_at`, `note` | | |
| `company_id` | Many2one | |

- **Uniqueness:** `(review_type, scan_id)` for scan items; `(review_type, bundle_id, operation_id)` for `unscanned`.
- **Unscanned detection:** a scheduled job, every `[P 15 min]`, over the bundles touched since its last run (credits changed, MOs done). For each open bundle whose last operation has an active credit, or whose MO is done, every operation without an active production credit gets an `unscanned` item; repair credits do not count. An item resolves itself when a credit appears.
- **Dismissing** needs a note. Every action records the user and time.
- **Follow-up (`mes_capture` step 2.1, TD-70, TD-71):** concurrency failures re-raised so syncs are retried; the detection job re-reads a few minutes before its watermark, since `write_date` is a transaction's start time and a sync committing after a run would otherwise be missed (`mes_capture` step 2.1, later).

### 3.9 Supervisor actions
In the back office, on the review list or the bundle:
- **Credit by hand:** pick the bundle operation and the worker. This creates a `manual`, `fixed` credit with `date_start` = now, `set_by_id` and `set_at`.
- **Move a credit:** pick another worker. The credit becomes `fixed` and keeps its `date_start` and `credit_date`. `_mes_can_change()` must allow it.
- **Remove a credit:** archive it and mark it `removed`, with a note; `_mes_can_change()` must allow it.
- **Every action needs a reason.**
- **Notes on the bundle.** Each action logs a note in the bundle's chatter (`_message_log`, which works for users without an email address): the operation, the old and new worker, the user and the reason.
- **Cancelling a bundle** by hand is refused while it has an active credit. **Cancelling its MO** cancels it anyway, and its credits stay: the work was done (TD-OPEN-14, decided 2026-12-14).
- **Manual transfer upload** (MES-14, low priority, `mes_capture` step 3): a file of events is passed to `_mes_receive`, for a terminal chosen on upload.

### 3.10 The sync endpoint
- **Route:** `POST /mes/api/sync`, our own JSON route with `auth='public'` and `save_session=False`, so terminals create no sessions: not Odoo's general JSON-RPC API (`/jsonrpc`, `/web/dataset/call_kw`), which needs a user. It checks, in this order:
  1. the client address against the server-wide allow-list (TD-66);
  2. the `Authorization: Bearer` token against an active terminal (TD-56);
  3. the batch size (TD-67).

  It refuses with no data on the first failure and logs it. A refusal is returned as a plain result, never raised (codes `network`, `not_authorised`, `bad_request`, `too_many_events`; agreed 2026-12-14): on a `type='json'` route Odoo turns any exception into a reply carrying the traceback (`odoo/odoo/http.py:432-442, 2397-2412`). Otherwise it delegates to `mes.terminal._mes_sync(terminal, params)` with elevated rights.
- **The terminal** is the one the token belongs to. Any terminal ID in the payload is ignored.
- **Parameters:** `app_version`, `queued_count`, `events` (see below), `reference_hash`.
- **Each event carries** `uuid`, `type`, `badge`, `coupon`, `device_time`, `clock_offset_ms`, `clock_verified`, and `undo_uuid` for an undo.
- **The reply holds:**
  - `server_time`;
  - an acknowledgement per event: `uuid`, `result`, `message`;
  - the settings the terminal needs (windows, timeout, refresh interval);
  - `reference` and its hash, when the terminal's hash differs.
- **Each accepted call updates** the terminal's `last_sync_at`, `last_ip`, `queued_count` and `app_version`.
- **Testing:** the route's wiring and its refusals are checked with `curl`. The logic, including the address, token and size checks as model methods, is tested in `TransactionCase`.

### 3.11 The reference set (MES-06, MES-13)
- **Employees:** `[badge, name]` for every active employee of the company with a Badge ID.
- **Bundles:** `[id, name, style and variant, qty, routing key]` for every open bundle of the company whose MO is not cancelled and not done, or done within the last 7 days, whose late scans are valid (TD-OPEN-14, decided 2026-12-14).
- **Routings:** `{key: [[operation id, number, name], …]}`, one per distinct operation list of those bundles (operations filtered by variant), the number being the position in the OB.
- **Size:** a few hundred rows, rebuilt on request and compared by hash.

### 3.12 Settings (TD-62, TD-66)
**Company settings** on `res.company`, shown in *Settings → Manufacturing → Shop Floor*:

| Setting | Default |
|---------|---------|
| `mes_bundle_size` | 50 |
| `mes_coupon_symbology` | `Code128` (or `QR`, MES-23) |
| `mes_repeat_window_s` | 30 |
| `mes_undo_window_s` | 60 |
| `mes_identity_timeout_min` | 120: the default idle time of new terminals |
| `mes_refresh_min` | 5 |
| `mes_queue_warn_min` | 240 |
| `mes_stale_min` | 60 |
| `mes_max_events` | 500 |

**Server-wide:** the allowed networks, `ir.config_parameter` `mes_capture.allowed_networks`: comma-separated IP addresses or CIDR ranges (TD-66). While empty, the terminal register shows a warning that terminals can sync from anywhere.

---

## 4. `mes_terminal`

### 4.1 The app
- **The shell:** `GET /mes` (`auth='public'`) serves the shell page. It holds no data, so it is not restricted by the allow-list (TD-66 revised); without a token it can do nothing. It can be installed and opened offline.
- **HTTPS only:** browsers allow service workers only on secure sites, so on-site hosting needs a certificate too.
- **The service worker:** served by a route without a file extension (e.g. `GET /mes/sw`) with scope `/mes/`. The nginx rule `location ~* \.(…js|css|…|ogg)$` caches such files publicly for 60 minutes with a 30-day expiry (`images/odoo/nginx.conf`), which suits neither a service worker nor app updates; the module's scripts, styles and sounds are served the same way, by routes.
- **Plain JavaScript,** with no dependency on Odoo's web client, so it stays small and works offline on modest devices (TD-OPEN-10).
- **Storage:** IndexedDB stores for the queue, the reference set, recent scans and the device settings: terminal ID, token, settings, clock offset. The current worker is kept in memory only, so a reload asks for the badge again. The device is locked to the app (MES-18), which keeps the stored token out of reach.

### 4.2 Behaviour
The MES specification §5 is the behaviour of record. Its implementation points:
- **Scanner input** is read as keyboard events from HID scanners that read 1D and 2D codes; no camera scanning (MES-24). A setup code, the `MES-UNDO` command, a coupon and a badge are told apart by their shape (TD-57).
- **Identity:**
  - one rule for every terminal (MES-04): the identity stays until another badge, the terminal's `identity_timeout_min` without a scan, or the local day change;
  - the current worker's name stays on screen and in every confirmation.
- **Feedback** comes from the reference set, and from the reply when online. Every scan with a worker is queued, whatever the screen shows.
- **Undo:** only the last scan made on the device, within the undo window, measured on the device clock, by the on-screen button or the `MES-UNDO` command card (MES-12). It queues an `undo` event.
- **Sync loop:**
  - when online, it sends the queue oldest first in batches of `[P 200]`;
  - it deletes acknowledged events;
  - it updates the clock offset from `server_time`, and the reference set when the hash changes;
  - it retries with backoff.
- **Warnings:** unsent events older than `mes_queue_warn_min` are shown, along with the count of unsent events, the last sync time and the online state.
- **Export:** the queue as a file, for manual transfer (MES-14, built last).
- **Setup:** a supervisor scans the setup QR (§3.4) on the device once. The device stores the terminal ID and token, and sends the token as `Authorization: Bearer` on every sync.
- **Refusals:** a refusal arrives as a plain result (`{"refused": code}`, §3.10, agreed 2026-12-14), not an HTTP error. `network` or `not_authorised` stops syncing and shows "Terminal not authorised: call a supervisor"; the queue is kept. Details: the `mes_terminal` module doc.

### 4.3 What the app never does
- Read pay figures, or any data outside the reference set.
- Write anything except scan and undo events.
- Connect to the database.
- Need the network to accept a scan.

---

## 5. `ie_base`

### 5.1 Groups and access (TD-03, Agreed; TD-73)
Category "Industrial Engineering".

| Group | Implies | Holds |
|-------|---------|-------|
| `ie_base.group_ie_user` | `base.group_user` | Read IE data, the monthly records included. Payroll officers get it. |
| `ie_base.group_ie_line_leader` | User | Off-standard grant requests (§6.1) |
| `ie_base.group_ie_engineer` | User | Master data (machine types, families, methods, product types), entering SAM versions, scoring families, requesting ramps (§9.1), grade decisions (§8.3) |
| `ie_base.group_ie_manager` | Engineer, Line leader | Periods and the close, the IE start date, dismissing; reads parameters. The approvals and the parameters need their own groups |
| `ie_base.group_ie_sam_approver` | User | Approving, refusing and sending back SAM versions (TD-87) |
| `ie_base.group_ie_parameter_manager` | User | IE parameters (TD-88): a small management group |

- **Decision groups are implied by no other group:** SAM approver, parameter manager, `ie_time`'s *Grant Approver* (§6.1) and `ie_incentive`'s *Ramp Approver* (§9.1). Each is given by name, and one person may hold several.

- **IE engineers are MRP administrators** (Peter, 2026-12-15). They set methods on OB operations, product types on styles, sections and the line flags with those rights. `ie_base` adds no write access on core models or on `mes.section` (TD-73).
- **IE users read capture data:** `ie_base` grants `group_ie_user` read access to `mes.credit`, `mes.bundle`, `mrp.routing.workcenter` and `mrp.workcenter`. `mes_capture`'s company rules apply.

| Model | IE user | Engineer | Manager |
|-------|---------|----------|---------|
| `ie.machine.type`, `ie.family`, `ie.method`, `ie.product.type` | read | read, write, create, unlink | all |
| `ie.sam.version` | read | read, write, create, unlink (waiting versions only, by the rules of §5.2) | as engineer; the decisions need *SAM Approver* |
| `ie.parameter.change` | read | read | read |
| `ie.period` | read | read | read, write |
| `ie.production.run`, `ie.production.run.day` | read | read | read |

- **Runs** are written by the builder with elevated rights, and by nobody else.
- **The user form** shows the IE groups as checkboxes, not one selection: line leader and engineer both imply IE user and neither implies the other (`odoo/odoo/addons/base/models/res_users.py:1843-1858`).
- **Periods** are created by the start action and the daily job (§5.4), never by hand.

### 5.2 Master data (TD-69, TD-73)

**`ie.machine.type`** (shaped like timeSSD's Machine)

| Field | Type | Notes |
|-------|------|-------|
| `code` | Char | unique, e.g. `LOCK1` |
| `name` | Char | translate |
| `purpose` | Char | optional, e.g. "Sewing machine", "Pressing" |
| `complexity` | Selection | `automat` / `semiautomat` / `mechanic` / `manual` |
| `skill_evaluated` | Boolean | stored compute from `complexity` (True for `mechanic` and `manual`), `readonly=False`: the IE can override it (DEC-12). Changing the complexity recomputes it |
| `active` | Boolean | |

**`ie.family`**

| Field | Type | Notes |
|-------|------|-------|
| `code` | Char | unique: the key for imports (TD-73) |
| `name` | Char | translate |
| `machine_type_id` | Many2one `ie.machine.type` | required (FG-17) |
| `score_q`, `score_h`, `score_j` | Selection `1` / `2` / `3` | Quality consequence, positioning and handling, judgement, with the spec's degrees as labels. All three or none. Tracked |
| `score_note` | Text | why; why a harder method stays in the family (spec §3.1). Tracked |
| `grade` | Selection `A` / `B` / `C` | non-stored: today's rule on the scores, for the current company (TD-85). Empty without scores, when the family is not skill-evaluated, or without IE parameters |
| `skill_evaluated` | Boolean | related `machine_type_id.skill_evaluated` |
| `active` | Boolean | |

It has a chatter, which keeps every change of a score.

- **The rule:** `ie.family._ie_grade_on(date, company)` returns `{family: grade}` from the scores as they are and `ie.family_grades` in force on the date: A when H + J ≥ `a_hj` and Q ≥ `a_q`; C when H + J ≤ `c_hj`; else B.
- **Not scored:** the list has a filter for skill-evaluated families without scores.
- Skill reads the grade and the flag at the close (§8); credits carry no copy of them (TD-73).

**`ie.method`**: the library operation.

| Field | Type | Notes |
|-------|------|-------|
| `code` | Char | unique: the library operation code |
| `name` | Char | translate |
| `family_id` | Many2one `ie.family` | required |
| `machine_type_id` | Many2one | related `family_id.machine_type_id`, stored |
| `tst`, `allowance` | Float | optional, for reference |
| `sam_version_ids` | One2many `ie.sam.version` | |
| `sam` | Float | non-stored: the approved version in force today; 0 without one |
| `active` | Boolean | |

**`ie.product.type`** (shaped like timeSSD's Product)

| Field | Type | Notes |
|-------|------|-------|
| `code` | Char | unique, e.g. `SHR` |
| `name` | Char | translate |
| `active` | Boolean | |

**`ie.sam.version`**

| Field | Type | Notes |
|-------|------|-------|
| `method_id` | Many2one | required, `ondelete='cascade'` |
| `date_from` | Date | required; unique with `method_id` |
| `sam` | Float (16, 4) | SQL CHECK `sam > 0` |
| `reason` | Selection | `initial` / `method_change` / `standard_error` |
| `note` | Text | |
| `state` | Selection | `requested` (default) / `approved` / `refused`; read-only, index |
| `requested_by_id` | Many2one `res.users` | whoever last set the SAM or its date; read-only |
| `decided_by_id`, `decided_at`, `refusal_reason` | | who decided, when, and why it was refused; read-only |

- **Lookup:** `ie.method._ie_sam_at(date)` returns the **approved** version with the latest `date_from ≤ date`. Without one, a credit's SAM and earned minutes are 0 until a version is approved.
- **Approval (TD-87),** by SAM approvers, on one or many versions:
  - **Approve** (`action_ie_approve`): from `requested`; refused as a whole when one of them was requested by the user.
  - **Refuse** (wizard, a reason required) and **Send back** (`action_ie_reset`, from `approved` or `refused`).
  - Every action needs a `date_from` that is not closed (below).
  - **Locked:** a decided version is changed or deleted by nobody; a waiting one by any engineer.
- **The method** has a chatter: decisions and send-backs are logged there, since a version is a line of the method.
- **Closed periods (spec DEC-41, TD-72):** a version whose `date_from` is a closed date (§5.4) for any company with an IE start date cannot be created, changed or deleted. A change checks both the old and the new `date_from`. Versions dated in closed periods are history; a correction is a new version.
- **Re-rating:** approving a version or sending an approved one back flags that method's credits booked in open periods for enrichment (§5.6).
- **Credits keep their version:** `mes.credit.ie_sam_version_id` is `ondelete='restrict'`.
- **Operation times (v0.4 TD-12, TD-74):** when a version is approved or an approved one is sent back, the BoM operations with that method get `time_cycle_manual` = the method's current SAM. The daily job (§5.4) does the same for versions that came into force that day.

### 5.3 Extensions of core models

| Model | Field | Type | Notes |
|-------|-------|------|-------|
| `mrp.routing.workcenter` | `ie_method_id` | Many2one `ie.method`, `ondelete='restrict'` | The OB operation's method. Choosing it fills `name` when empty, sets `time_mode` to `manual` and `time_cycle_manual` to the current SAM (TD-74) |
| `mrp.routing.workcenter` | `ie_family_id`, `ie_machine_type_id` | related | display. The operation's section is `mes_section_id`, from `mes_capture` (§3.3) |
| `product.product` | `ie_garment_sam` | Float, non-stored | Σ the current SAM of the operations with a method of the variant's BoM (`mrp.bom._bom_find`) that apply to it (`_skip_operation_line`, `odoo/addons/mrp/models/mrp_routing.py:167-179`) (TD-73). Computed with elevated rights, since only MRP and Inventory users read BoMs; shown on both variant forms, the full one and the one a template's *Variants* button opens |
| `product.template` | `ie_product_type_id` | Many2one `ie.product.type`, tracked | The style's product type (TD-69), IE's only field on a style: a template is the style, and the style numbers it names share its BoM; labelled *IE Product Type*, since core's `type` is *Product Type* |
| `mrp.workcenter` | `ie_is_line` | Boolean | Marks a sewing line, for reports and domains |
| `mrp.workcenter` | `ie_config_warning` | Char, non-stored | For lines: set when `costs_hour ≠ 0` (fit-gap R2, TD-64), or `default_capacity ≠ 1` or product capacities exist (`capacity_ids`) (fit-gap R1, TD-74). Shown as a banner; it blocks nothing |
| `res.company` | `ie_start_date` | Date | The first day of a month. Set by the start action (§5.5) and read-only on screen. Empty: the company is outside IE (TD-72, spec DEC-40) |

### 5.4 `ie.period` (TD-02, TD-72)

| Field | Type | Notes |
|-------|------|-------|
| `name` | Char | `YYYY-MM`, stored |
| `date_from`, `date_to` | Date | The calendar month |
| `state` | Selection | `open` / `closing` / `closed` |
| `closed_by`, `closed_at`, `close_message` | | |
| `company_id` | Many2one | Unique `(company_id, date_from)` |

- **Created ahead, without gaps:**
  - the start action (§5.5) creates the periods from the start date to the current month;
  - a daily job creates the next month for every company with a start date, and books the credits waiting for it (below).

  Booking never creates a period: two syncs creating the same month would hit the unique constraint and store their events as `error` (TD-70).
- **Closed dates:** `ie.period._ie_closed_through(company)` is the `date_to` of the company's last `closing` or `closed` period. A date up to it is closed, whether or not its month has a period. The run builder counts `closed` periods only (`closed_only=True`, §5.7).
- **Booking:** `ie.period._ie_booking(date, company)` returns the booking date and period (TD-70):
  - **nothing** when the company has no start date or `date` is before it;
  - **`date` and its period** when `date` is after the closed dates;
  - **the first open period's first day** when `date` is a closed date;
  - **nothing yet** when `date` is after today, in the company's time zone: only a wrong terminal clock gives one. Such a credit waits unbooked; the daily job books it once its date has come.

  The daily job also books unbooked credits dated from the start date to today, such as credits made before the start date was set.

  It reads the period rows `FOR SHARE`, so a booking and the close button wait for each other (§10).
- **The first open period:** `ie.period._ie_first_open(company)`.
- **Closing** is §10. A `closing` period counts as closed for entries and builders.

### 5.5 Parameters and the start date (TD-61, TD-72)

**Reading:** `base.time.parameter._strict_get(code, date, company)`. A stored 0 or False is a value; a missing one raises. Each read is a search, so builders cache values per run.

**Catalogue.** Every code is created per company:

| Code | Type | Start value | Read on (spec §12) |
|------|------|-------------|--------------------|
| `ie.theta`, `ie.theta_floor` | float | 0.70, 0.30 | period's first day |
| `ie.k_def` | float | 1.0 | detection date |
| `ie.eff_min`, `ie.dr_max` | float | 0.80, 0.015 | period's first day |
| `ie.min_volume` | float | 600 | period's first day |
| `ie.window_days`, `ie.inactive_days` | integer | 60, 365 | period's first day. |
| `ie.family_grades` | json | `{"a_hj":5,"a_q":2,"c_hj":3}` | period's first day |
| `ie.grades` | json | `[["G4",6,2,0],["G3",4,1,0],["G2",2,0,1]]` | period's first day. Each row: grade, families, of which Grade A, of which Grade B or A. Rows are tried from G4 down, and a grade may have several rows, so a second way to G2 is one more row |
| `ie.ramp_curves` | json | `{"R1":[0.75,0.90],"R2":[0.5,0.6875,0.875],"R3":[0.40,0.55,0.70,0.85,0.95]}` | the operation's first day in the run |
| `ie.repeat_days`, `ie.return_days` | integer | 90, 365 | run's first day. The first also refuses ramps (§9.1); both label runs (§5.7) |
| `ie.run_break_days` | integer | 2 | the first day of the run a day would continue |
| `ie.bundle_cap`, `ie.combined_gap_min` | float | 3.0, 2.0 | period's first day |

**Starting IE and creating parameters.** *Industrial Engineering → Configuration → Start IE* (the `ie.start` wizard), for IE managers, for the current company (TD-72):
- **The first time,** it takes a start date, the first day of a month, writes `res.company.ie_start_date`, and creates the periods from it to the current month (§5.4).
- **Every time,** it creates the missing codes with their start values, dated on the start date. It never changes an existing parameter.
- **Set the start date ahead.** Until it comes, the starting values can still be corrected; from that day they are locked (below).
- **The start date** is set once and shown read-only afterwards.
- **Then** it books the company's waiting credits (§5.6).
- **Not at install:** OCA's company rule hides parameters without a company (`oca/server-tools/base_time_parameter/security/security.xml:6-13`), seeding must not fail an install, and IE is switched on per company.

**Editing (TD-88).** Parameter managers only, for codes starting with `ie.`:
- **Access:** they read parameters and read, write, create and delete versions, limited by a group rule to `code =like 'ie.%'`. IE managers get read access with the same rule. OCA's company rule still applies.
- **The second group rule,** `[(1, '=', 1)]` for `base_time_parameter.group_time_parameter`, keeps every parameter visible to users who hold that group too: group rules are OR-ed (`odoo/odoo/addons/base/models/ir_rule.py:142-161`), and payroll managers hold it (`addons/l10n_vn_payroll/security/l10n_vn_payroll_security.xml:20-24`).
- **The check in code.** That group also has all access rights on parameters (`oca/server-tools/base_time_parameter/security/ir.model.access.csv`). `create`, `write` and `unlink` are therefore extended on both models and, for IE codes and without elevated rights:
  - refuse a user who is not a parameter manager;
  - refuse a version whose `date_from`, before or after the change, is today or earlier in the company's time zone, or is not the first day of a month;
  - refuse creating, renaming, retyping, moving or deleting an IE parameter itself.
- **Values** (`_ie_check_value`): numbers in their range; `ie.family_grades` with its three numbers; `ie.grades` as rows of a grade and three counts; `ie.ramp_curves` with R1 to R3, each a list of shares above 0 and up to 1 (an R0 left from earlier versions is ignored).
- **`ie.parameter.change`:** `parameter_id`, `code`, `date_from`, `old_value`, `new_value`, `kind` (`create`, `write`, `unlink`), `user_id`, `date`, `company_id`. Written by the same methods, with elevated rights, for every change including the system's. Never edited or deleted. Menu: *Configuration → Parameter Changes*.

**At the upgrade** (step B): `ie.grades` versions with three values per row gain the fourth (1 for G2, 0 for the others); `ie.family_grades` is created for companies that have started, dated on their start date; the retired parameters are deleted, except `ie.default_class`, which goes with step D (TD-89).

### 5.6 IE fields on credits (TD-54, TD-70, TD-71, TD-73)
`ie_base` adds these fields to `mes.credit`. They are plain stored fields, never computed, so closed periods stay frozen.

| Field | Type | Notes |
|-------|------|-------|
| `ie_date` | Date | Booking date: `credit_date`, or the first open period's first day for a late credit (spec DEC-41) |
| `ie_period_id` | Many2one `ie.period` | The booking period; index |
| `ie_to_enrich` | Boolean | *Waiting*: waiting for the enrichment job; partial index where true |
| `ie_method_id`, `ie_family_id` | Many2one | From `operation_id.ie_method_id`. Empty: the credit is not IE work and is left out of IE figures |
| `ie_sam_version_id`, `ie_sam` | Many2one (`ondelete='restrict'`), Float | The approved version in force on `credit_date`, the day the work was done, also for a late credit |
| `ie_em_gross` | Float (16, 4) | `qty × ie_sam` |
| `ie_run_id` | Many2one `ie.production.run` | Set by the run builder (§5.7); `ondelete='set null'` |
| `ie_late` | Boolean, non-stored, searchable | Booked in a later period than its credit date |

The style is `mes.credit.product_tmpl_id`, which `mes_capture` already stores (TD-73).

**Booking (TD-70),** in `create` and `write`:
- **At creation,** `ie_date` and `ie_period_id` come from `ie.period._ie_booking(credit_date, company)`.
- **When `credit_date` changes** (judging found an earlier start) while the booking period is open, or the credit is unbooked, the booking is redone.
- **An unbooked credit** (before the start date, a company outside IE, dated after today) stays outside IE figures.

**The change hook:** `_mes_change_refusal()` is overridden (TD-58, TD-70). A credit whose `ie_period_id` is `closing` or `closed` cannot change worker or start, or be archived: "This credit is booked in closed period YYYY-MM." A late credit is booked in the open period, so it can be moved or removed. A late finish written by judging onto a credit booked in a closed period is not refused; IE never recomputes a closed period.

**The enrichment job (TD-71),** every `[P 5 min]`, with elevated rights:
- **Which credits:** those with `ie_to_enrich`, archived ones included, of companies with a start date and no `closing` period.
- **For each:** a credit booked in an open period gets the method, family, SAM version, SAM and `ie_em_gross`; any other credit only has its flag cleared.
- **Then** it rebuilds the runs (§5.7) of the lines affected, all their styles, from the earliest changed `credit_date` of each line.
- **The flag is set:**
  - by booking (creation, a new `credit_date`);
  - when a credit's worker, operation, start, `credit_date` or `active` changes;
  - on a method's credits in open periods, when one of its SAM versions is approved or sent back, or its family changes;
  - on an operation's credits in open periods, when its method changes;

**Lists for the IE** (*Industrial Engineering → Credits*, IE's own read-only views of credits without the MO, so IE users need no manufacturing rights): all booked credits, with *Late* and *Waiting* filters; credits without a method, so the IE can give their operations one; unbooked credits of companies with a start date.

### 5.7 Production runs (spec §8.1, TD-75, TD-86)
A run is a fact: which style a line made, on which days. It holds no ramp.

**`ie.production.run`**

| Field | Type | Notes |
|-------|------|-------|
| `line_id` | Many2one `mrp.workcenter` | |
| `product_tmpl_id` | Many2one | The style |
| `date_start`, `date_last` | Date | First and last production day |
| `day_count` | Integer | |
| `date_previous` | Date | The line's last production day of the style before the run; empty when none is known. The 90-day rule reads it (§9.1) |
| `familiarity` | Selection | The label: `new`, `return`, `repeat`, `start`. Information only |
| `day_ids` | One2many | |
| `company_id` | Many2one | |

Unique `(line_id, product_tmpl_id, date_start)`.

**`ie.production.run.day`:** `run_id`, `date`, `day_number`. Unique `(run_id, date)`.

**Building** (with elevated rights, per line, for all its styles, from the earliest changed `credit_date`, since a run break counts the line's production days of any style (TD-75); dates up to the last `closed` period are never touched; a `closing` period is built, by its close):
- **A production day** of a line is a `credit_date` with at least one active production credit with a method on that line, booked on that same date (`ie_date = credit_date`). A late credit never makes a production day (spec DEC-41).
- **Walking the line's production days** in order, each style produced that day either continues a run or starts one:
  - it **continues** the latest run of that line and style when the line had at most `ie.run_break_days` (read on that run's first day) production days without the style since the run's last day;
  - otherwise it **starts** a run.
- **The label of a new run,** the first that applies, with the parameters of its first day:
  - **`start`:** it starts fewer than `ie.repeat_days` days after the company's IE start date;
  - **`repeat`:** `date_previous` lies within `ie.repeat_days` before its first day;
  - **`return`:** within `ie.return_days`;
  - **`new`:** otherwise.

  `date_previous` includes runs in closed periods, which are read only.
- **Credits get `ie_run_id`:** a credit on a run day gets that run. A late credit gets the run of its line and style that has its `credit_date` as a run day, if any; otherwise none.
- **Rebuilds** start, for each line, at the earliest of the changed credits' dates and the start of the runs they were linked to (a credit can move later or be archived), raised past the last `closed` period. Runs starting earlier keep their records and their earlier days; a run spanning the rebuild date is reset to those days. Runs starting on or after it are set aside, without their days and invisible to the walk, until a run with the same line, style and first day reuses the record; the rest are deleted. A run that began in a closed period keeps its days there and continues into the open period.

**An operation's production days in a run** are the distinct `credit_date` of the run's active production credits with that method, booked on their own date. `ie.production.run._ie_operation_days(method)` reads them from the credits; they are stored for ramps only (§9.1).

**Removed** in step D: the ramp class on styles; on runs `style_class`, `ramp_class`, `class_source`, `override_reason`, `curve` and `earlier_runs`, and the override wizard; `r` on run days.

---

## 6. `ie_time`

### 6.1 Off-standard grants (spec §5.2, TD-77)

**`ie.offstandard.code`:** `code`, `name` (translate), `max_minutes` (Float (16, 4), *Cap per Worker-Day*: 0 means no cap, since a code nobody may use is archived instead), `active`. Seeded `noupdate` with OS-01 to OS-04 and OS-06 to OS-10 and their spec names, without caps: project vocabulary, edited freely by the IE.

**`ie.offstandard`** has a chatter.

| Field | Type | Notes |
|-------|------|-------|
| `employee_id` | Many2one | required, index, tracked |
| `date` | Date | required, default today (local), tracked |
| `code_id` | Many2one | required, tracked |
| `minutes` | Float (16, 4) | SQL CHECK `> 0`, tracked |
| `note` | Text | |
| `state` | Selection | `requested` (default) / `approved` / `refused`; read-only, tracked, index |
| `decided_by_id`, `decided_at` | Many2one `res.users`, Datetime | Who approved or refused it, and when; read-only |
| `refusal_reason` | Text | Required to refuse; read-only |
| `period_id`, `company_id` | Many2one | |

The requester is `create_uid` (*Requested By*).

**The grant approver:** `ie_time.group_ie_grant_approver`, *Grant Approver*, in the Industrial Engineering category. It implies `ie_base.group_ie_line_leader`, so approvers also request and read IE. No other group implies it: production managers receive it by name (TD-77). The user form shows it as a checkbox beside the other IE groups (§5.1).

**Rules:**
- **Requests.** Line leaders create grants in `requested`. While a grant is `requested`, its requester or an approver can change or delete it.
- **Approve** (`action_ie_approve`, approvers, on one or many `requested` grants): each must be dated in an open period. Grants are taken by worker and date, the day's already approved grants first:
  - **paid minutes:** the day's approved minutes plus this grant may not exceed the worker's paid minutes that day, from one `employee._attendance_days(date, date)` call (TD-60): (`normal_hours` + `overtime_hours`) × 60 when `date ≤ period.attendance_through`, else `expected_hours` × 60, and 0 for a date the method does not return. *"Approving %(minutes)s min would give %(name)s %(total)s min of grants on %(date)s, above the %(paid)s paid minutes."*
  - **the code's cap:** where `code_id.max_minutes` > 0, the day's approved minutes of that code plus this grant may not exceed it. *"OS-03 is capped at 120 min per worker-day; %(name)s would have %(total)s min on %(date)s."*
  - A refusal raises and approves none of the batch. Otherwise `state = approved`, `decided_by_id`, `decided_at`.
- **Refuse** (wizard `ie.offstandard.refuse`, approvers, one or many `requested` grants): a reason is required; `state = refused` with the reason and the decision fields.
- **Send back** (`action_ie_reset`, approvers, approved or refused grants in an open period): `state = requested`, decision fields cleared; the chatter records it through tracking.
- **Locked.** An `approved` or `refused` grant cannot be written or deleted, except through these actions and the rebuild's `day_id` (step 3, §6.5). Refused grants stay, for the audit.
- **Open periods only,** for create, write, unlink and every action.
- **Several workers at once:** the wizard `ie.offstandard.grant` creates one request per worker, all or none. For approvers it also offers *Request and Approve*, which approves the new grants at once under the same checks.
- **Concurrency:** two approvals of the same worker-day at the same moment could each pass the paid-minutes check. Approval locks the worker-day's grants (`SELECT … FROM ie_offstandard … FOR UPDATE`): a grant the other approval changed fails this transaction on the concurrent update, and Odoo retries it on a fresh snapshot. Locking an unchanged row such as the worker's `hr_employee` would not help under repeatable read, since the snapshot taken before the lock would still miss the other approval (corrected 2026-12-18, while writing `ie_time` step 1.1). A grant created and approved in one go by another transaction is not caught; the worker-day's *Grants above paid minutes* listing (§6.4) is the safety net.
- **Only approved grants count** in worker-days (§6.4).

**Access:**

| | IE user | Line leader | Grant approver | IE manager |
|--|---------|-------------|----------------|------------|
| `ie.offstandard` | read | read, write, create, unlink (requested only, by the rules above) | as line leader, plus the actions | as line leader |
| `ie.offstandard.code` | read | read | read | all |
| `ie.offstandard.refuse` | | | all | |

IE managers approve only if they also hold *Grant Approver*.

### 6.2 Completeness date
`ie.period.attendance_through` (Date) is the last date with complete attendance. IE managers set it after each import.
- Days up to it read final paid minutes.
- Days after it read provisional minutes (§6.4).
- The close requires it to have reached the period's last day (§10).

### 6.3 Bundle minutes (TD-59; spec §9.2)
`ie_time` adds to `mes.credit`:
- `ie_bundle_minutes` (Float 16, 4);
- `ie_group_key` (Char: the credit IDs of its combined group);
- `ie_open` (Boolean: no end yet).

**For one worker,** over the credits with `source = scan` and `active`, sorted by `date_start`:
1. **Groups.** Consecutive credits of the same bundle whose starts are within `ie.combined_gap_min` of the previous one form a group. Otherwise each credit is its own group.
2. **The group's end** is the first of (spec §9.2):
   - the earliest member's `date_finish`;
   - the next group's first `date_start`.

   With neither, the group is `ie_open` and its minutes are 0 for now.
3. **Minutes** = end − start, less the worker's calendar breaks inside, from `employee._employee_attendance_intervals(start, end, lunch=True)` (contract-aware, `odoo/addons/hr_contract/models/hr_employee.py:225-232`).
4. **The cap** is `ie.bundle_cap` × the group's Σ `ie_em_gross`. Members without a SAM contribute no cap and get 0.
5. **The split:** the group's minutes go to its credits in proportion to `ie_em_gross`.

The rebuild (TD-76, §6.4) computes it for every worker over the credits dated in the open periods, the first credit after them giving the last group's end. Repair credits from scans are in the worker's sequence like production credits, with their own start and finish (TD-82). Credits set by hand, repair credits included, credits moved to another worker (their start scan is not the worker's own, TD-59) and late credits (their credit date lies in a closed period) have no bundle minutes.

### 6.4 `ie.worker.day` (spec §7.1)

| Field | Type | Notes |
|-------|------|-------|
| `employee_id`, `date` | | Unique together |
| `period_id`, `company_id` | Many2one | |
| `line_id` | Many2one | The line with the most EM_g that day, repair credits included, else the line of the nearest credit in the period, earlier first |
| `provisional` | Boolean | `date > period.attendance_through` |
| `paid_minutes` | Float | See below |
| `os_minutes` | Float | Σ approved grants |
| `nam` | Float | max(0, paid − OS) |
| `em_production` | Float | Σ `ie_em_gross` of the worker's production credits (`kind = production`) with a method and `ie_date` = date |
| `em_repair` | Float | Σ `ie_em_gross` of the worker's repair credits with `ie_date` = date (TD-82) |
| `em_gross` | Float | `em_production` + `em_repair` (TD-82). Until 2026-12-22 repairs came as further earned minutes (`ie_time` step 5); that extension point stays, unused |
| `em_net` | Float | `em_gross`; `ie_quality` subtracts the day's deductions. Stored, so M1 is a ratio of sums in SQL (`ie_time` step 3, 2026-12-18) |
| `qty` | Float | pieces of production credits only: repaired pieces never lower a defect rate |
| `bundle_minutes` | Float | Σ `ie_bundle_minutes` of credits with `credit_date` = date |
| `idle_minutes` | Float | max(0, paid − OS − bundle minutes) |
| `os_line_ids` | One2many `ie.worker.day.os` | `code_id`, `minutes`, of approved grants |
| `os_over_paid` | Boolean | `os_minutes > paid_minutes`: the filter *Grants above paid minutes*, for the approver to correct while the period is open (spec §5.2, TC-TA-04) |
| `family_line_ids` | One2many `ie.worker.day.family` | See below |

**Paid minutes** come from one call per worker and range, `employee._attendance_days(date_from, date_to)` (`addons/hr_attendance_day/models/hr_employee.py:43`, keys at `:241-249`):
- **final days:** (`normal_hours` + `overtime_hours`) × 60;
- **provisional days:** `expected_hours` × 60;
- **dates the method does not return:** 0.

**`ie.worker.day.family`:**

| Field | Notes |
|-------|-------|
| `family_id` | One line per family with credits that day |
| `em_gross`, `qty`, `bundle_minutes` | The family's part of the day's figures |
| `nam_share` | The day's NAM × the family's share of the day's bundle minutes. If the day has no bundle minutes, × its share of the day's EM_g, repair credits included. All families count in the total (spec §9.2) |

**Scope (spec DEC-14):** worker-days are built only for workers with at least one credit with a method, a repair credit, or a defect deduction in the period. For them, every date of the period with paid minutes or an IE event gets a day.

**The rebuild** (TD-76; `ie.worker.day._ie_rebuild(periods=None)`, with elevated rights) recomputes, for every open period, the bundle minutes (§6.3) and then every in-scope worker's days up to yesterday, writing only what changed and deleting days that no longer have paid minutes, grants or credits. Worker-days stop at yesterday (company-local): a provisional day reads the calendar's expected minutes, so today would show a full day of idle time. Each worker is rebuilt in its own savepoint; the scheduled job commits after each worker, the close does not (TD-76).
- **A scheduled job** runs it nightly to start with, hourly once the simulation (§14.3) shows it is quick enough.
- **It is triggered at once** when a period's `attendance_through` changes and by the manager's *Recompute Period*.
- **The close** (§10) rebuilds its own period.
- Closed periods are never rebuilt. Later modules (`ie_skill`, `ie_incentive`) refresh the open periods' monthly records after it (§8.5, §9.3).

### 6.5 Metrics (spec §7.3)
Views over worker-days compute every ratio from grouped sums, never by averaging, through a `read_group` override or SQL report views (the module doc chooses):
- M1, M3, M4, M5 and M7 from worker-days;
- M6 pace from credits with bundle minutes;
- M8 idle ratio from worker-days.
- **On one row**, a ratio with a zero denominator is stored as 0 (a Float column holds no empty value); grouped ratios use `NULLIF` and stay empty.
- **M5 by code** is shown as minutes by code: its denominator, paid minutes, belongs to the whole day, not to a code line.
- **M6's numerator** counts only credits that have bundle minutes (2026-12-18): credits set by hand, moved, late or not yet ended have earned minutes but no bundle minutes, and would inflate pace.

**The grant audit by line** (function map 8.9, spec §5.2): grants carry the requester and approver but no line, and the worker-day's code lines carry the line but not the people. The rebuild writes each grant's worker-day onto the grant, and its line with it, so one pivot shows code × requester or approver × line (`ie_time` step 3, 2026-12-18).

---

## 7. `ie_quality`

Defects are QC's records: attributions on the lines of QMS inspections (spec §6.1, DEC-42, TD-78). `ie_quality` is the bridge between the inspection line (`qms_quality_control`) and bundles and coupons (`mes_capture`), with QC's rights and the inspection's lock. IE only reads the attributions.

### 7.1 `ie.defect.attribution` (spec §6.1–6.4)

| Field | Type | Notes |
|-------|------|-------|
| `inspection_id` | Many2one `qc.inspection` | required, `ondelete='cascade'`: attributions are listed on the inspection, each naming its line, since a row of the inspection's lines cannot hold a list |
| `inspection_line_id` | Many2one `qc.inspection.line` | required, `ondelete='cascade'`: a failed line of that inspection, with `qms_defect_code_id` and `qms_qty_failed` (`addons/qms_quality_control/models/qc_inspection_line.py`) |
| `defect_code_id` | Many2one | related: the line's `qms_defect_code_id`, stored |
| `coupon` | Char | non-stored: a scanned coupon fills bundle and operation through `mes.bundle._mes_parse_coupon` (`addons/mes_capture/models/mes_bundle.py:213`); typing it works too |
| `bundle_id` | Many2one `mes.bundle` | required; offered from the inspection's object: an MO inspection (`quality_control_mrp_oca` adds `mrp.production`) offers the bundles of that MO and its backorders (TD-63); a product inspection, the bundles of that product's MOs; otherwise the company's. A coupon outside that set is refused |
| `operation_id` | Many2one `mrp.routing.workcenter` | one of the bundle's operations; required when responsibility is *operator* |
| `qty` | Float | > 0 |
| `responsibility` | Selection | `operator` / `material` / `cutting` / `machine` / `unknown`, required, default `operator` |
| `line_id`, `company_id` | Many2one | related from the bundle, stored |
| `ie_date`, `ie_period_id` | Date, Many2one `ie.period` | **The booking:** set when the inspection's state becomes `success` or `failed`, from the local date of its `date_done`, through `ie.period._ie_booking` (§5.4); cleared when it leaves those states |
| `credit_id`, `employee_id`, `family_id`, `sam`, `k_def`, `dd` | | **Derived, written by the rebuild** for attributions booked in the periods being rebuilt, frozen by the close: `credit_id` the active credit of the bundle operation; `employee_id` its **current** worker when responsibility is *operator* (spec §6.2); `family_id` the credit's, else the operation's method's; `sam` the credit's `ie_sam`, else the method's SAM on `ie_date`, else 0; `k_def` = `ie.k_def` on `ie_date`; `dd` = `qty × sam × k_def` when `employee_id` is set, else 0 |
| `repaired_qty`, `failures`, `open_qty`, `closed_qty`, `status` | | stored, from repairs and the decision (TD-79, TD-80): passed pieces; failed repairs; `qty` less pending and passed pieces, 0 once decided; the pieces a decision covers; `open` / `repair` / `repaired` / `closed` |
| `disposition_id`, `disposition_by_id`, `disposition_at` | Many2one `qms.disposition`, … | the usage decision (TD-80), cleared when the inspection leaves its confirmed states |

**The inspection's states** (`quality_control_oca`, `oca/manufacture/quality_control_oca/models/qc_inspection.py:70-80, 133-175`):
- **Editable** while the inspection is `draft` or `ready` (answers are entered once *ready*); refused from `waiting` on.
- **Counted** when `success` or `failed`. `qc.inspection.date` is the *plan* date (`:44-49`); `date_done` is set when the state turns `success` or `failed` and cleared on reset (`:112-118`), so the booking follows `date_done`.
- **Corrected** through `action_draft` and a new confirmation. `ie_quality` refuses `action_draft` and `action_cancel` (and a `write` of `state` to `draft` or `canceled`) while an attribution of the inspection is booked in a `closing` or `closed` period: "This inspection's defects are booked in closed IE period YYYY-MM."
- **Held by repairs** (step 2, TD-79): while an attribution has a repair, the inspection's state changes only from `waiting` to a final one.

**Limits** (spec §6.4), checked on create and on a write of `qty`, `bundle_id`, `operation_id` or `inspection_line_id`, counting the attributions of every inspection that is not cancelled:
- Σ `qty` of a line's attributions ≤ its `qms_qty_failed`: checked at confirmation only, since both are entered in one save;
- Σ `qty` of a bundle operation's attributions ≤ the bundle's quantity (an empty operation counting as one).

**The lock (TD-78):** before checking, the bundles' rows are *touched*, `UPDATE mes_bundle SET id = id WHERE id IN …`, not only selected `FOR UPDATE`. Odoo's transactions are repeatable read (`odoo/odoo/sql_db.py:303`): after waiting on a plain row lock, the second transaction still reads from its older snapshot and misses the first one's attribution. A touched row makes it fail on the concurrent update, and Odoo retries it on a fresh snapshot.

**`qc.inspection`:** `ie_detection_point` (Selection `inline` / `end_of_line` / `final_audit`), one value per inspection.

**Re-inspections** (`qms_reinspection`) carry no attributions (Peter, 2026-12-21): their pieces were deducted when first found, and the outcome belongs on the repair.

**The central list:** *Industrial Engineering → Quality → Defects*, attributions read-only for viewing and reporting; entry stays in the inspection.

### 7.2 Repairs (TD-79, TD-82)
**A repair is a repair credit** (`mes.credit`, `kind = repair`, §3.6, §3.7), scanned and timed by MES. `ie_quality` answers the clearance hook and keeps the allocation to the defects:
- **Clearance** (`mes.credit._mes_repair_clearance`): Σ `open_qty` of the bundle operation's attributions whose inspection is `waiting`, `success` or `failed` and whose status is `open`. The attributions' rows are touched first (§7.1).
- **`ie.repair`, one line per defect a repair credit covers:**

| Field | Type | Notes |
|-------|------|-------|
| `credit_id` | Many2one `mes.credit` | the repair credit; required, cascade |
| `attribution_id` | Many2one `ie.defect.attribution` | required, `ondelete='restrict'` |
| `employee_id` | Many2one | related: the credit's worker |
| `qty` | Float | the attribution's open pieces taken by the credit |
| `result` | Selection | `pending` / `pass` / `fail`; written only by QC users' actions |
| `decided_by_id`, `decided_at` | | |
| `ie_date`, `ie_period_id` | Date, Many2one | the later of the local dates of `decided_at` and the inspection's `date_done`; empty while the inspection waits |
| `sam`, `em` | Float | the attribution's SAM; `qty × sam` when `pass` |

- **The credit's figures:** `ie_em_gross` = Σ its lines' `em`; its booking (`ie_date`) the latest booking of its passed lines, empty while none is passed. `ie_base`'s enrichment leaves both to `ie_quality` for repair credits.
- **Results** (QC users, as in step 2.1): pass, fail, partly passed, return to pending, per line or per credit. Partly passed splits a line.
- **Undo or removal** of a repair credit with a decided line is refused, as for a credit booked in a closed period.
- **By hand:** QC's *Record Repair* on a defect becomes a repair credit set by hand for the chosen worker, with its lines; it has no bundle minutes.

**On the inspection** (TD-80): each defect with its status, *Record Repair* and *Close Without Repair*, and the inspection's repairs with their results. *Defect Follow-up* lists the defects of all confirmed inspections, for QC and line leaders.

**Worker-day additions:**
- `dd` and `defective_qty`: the worker's attributions by `ie_date`;
- `em_repair` comes from `ie_time` now (§6.4, TD-82);
- `em_net` = `em_gross` − `dd`;
- on family lines: `dd`, `defective_qty`; repair credits enter their family's `em_gross` and bundle minutes like any credit;
- `qty` stays the production credits' pieces;
- scope: workers with a deduction or a passed repair in the period (spec DEC-14).

The rebuild refreshes the derived fields of the periods' attributions first, then rebuilds the workers, so a moved credit moves its deduction in the same run.

**Repairs and the day's shares** (spec §9.2): scanned repairs have bundle minutes from their own scans, so the repaired family takes its share of the day. Repairs set by hand have none (TD-OPEN-16).

### 7.3 Access (TD-26, TD-78, TD-79, TD-80)

| Model | QC user (`quality_control_oca.group_quality_control_user`, `oca/manufacture/quality_control_oca/security/quality_control_security.xml:12`) | IE user | Line leader | IE manager |
|-------|------|---------|-------------|------------|
| `ie.defect.attribution` | read, create, write, unlink (while the inspection is editable) | read | read | read |
| `ie.repair` | read, create, write, unlink (pending only), and the result | read | read, create, write, unlink (their own pending ones) | as line leader, which it implies |
| the usage decision | set and removed | read | read | read |
| `qms.disposition` | read | read | read | read |

---

## 8. `ie_skill`

Families are data; the grade is the IE's decision (spec §9, DEC-29 revised, TD-83).

### 8.1 Evaluation (spec §9.3, §9.4)
At the close of period p, with window W = [p's last day − `ie.window_days` + 1, p's last day], for each worker and skill-evaluated family with EM_g in W:
- **volume** = Σ `em_gross` of the family lines in W (production and repair credits);
- **NAM_f** = Σ `nam_share`;
- **EM_n,f** = Σ `em_gross` − Σ `dd`;
- **efficiency** = EM_n,f ÷ NAM_f;
- **pieces** = Σ `qty` (production only); **defective** = Σ `defective_qty`; **defect rate** = defective ÷ pieces.
- **Evaluated** when volume ≥ `ie.min_volume`, NAM_f > 0 and pieces > 0. Then **proven** when efficiency ≥ `ie.eff_min` and defect rate ≤ `ie.dr_max`, else **below**. Otherwise **not evaluated**.

**`ie.skill.evaluation`** (one per period × worker × family evaluated or not): `period_id`, `employee_id`, `family_id`, `window_from`, `window_to`, `volume`, `nam`, `em_net`, `efficiency`, `pieces`, `defective`, `defect_rate`, `result` (`proven`, `below`, `not_evaluated`), `family_grade` (the grade used by this close, §5.2, kept as a snapshot; empty for a family without scores), `company_id`. Read-only; written by the close.

### 8.2 `ie.skill.family`: the current result
One row per worker × skill-evaluated family ever evaluated: `employee_id`, `family_id`, `result` (`proven`, `below`, `not_yet`), `evaluation_id` (the evaluation it comes from), `result_date`, `company_id`. Unique per worker and family.
- **At each close,** an evaluated family's row takes the evaluation's result; a family not evaluated keeps its row as it is.
- **Inactivity** (§8.4) sets every row of the worker back to `not_yet`; the evaluations stay as history.

### 8.3 Grade (spec §9.5–9.7)
**The profile's grade:** from the worker's `proven` rows whose family is skill-evaluated now, each with its family's grade **at this close** (`ie.family._ie_grade_on(period's first day)`, §5.2), whether or not the worker was evaluated in it this time (TD-85). `ie.grades` on the period's first day gives the rows, tried from G4 down: the first whose three minimums are met (families, of which Grade A, of which Grade B or A), else G1. A family without scores counts among the families only.

**`ie.worker.period`**, the monthly record, skill part:

| Field | Type | Notes |
|-------|------|-------|
| `employee_id`, `period_id` | Many2one | Unique together |
| `profile_grade` | Selection `G1`–`G4` | The profile's grade after the previous close; written by the close |
| `grade` | Selection `G1`–`G4` | **The approved grade,** which payroll reads. Written by decisions and by the close, never computed, so it freezes at the close |
| `proposal` | Selection | `upgrade` / `downgrade` / empty: set by the close when `profile_grade` ≠ `grade` |
| `proposal_grade` | Selection | The grade proposed |
| `proven_family_ids` | Many2many `ie.family` | The families proven on the period's first day, behind `profile_grade`; for payroll, the worker's sheet and the reports |
| `inactive` | Boolean | Set by the close (§8.4) |
| `decision_ids` | One2many `ie.grade.decision` | |
| `company_id` | Many2one | |

**`ie.grade.decision`**: `worker_period_id`, `employee_id`, `period_id`, `kind` (`approve`, `reject`, `manual`, `inactivity`), `grade_from`, `grade_to`, `reason` (required for `reject` and `manual`), `user_id`, `date`, `company_id`. Never edited or deleted.

**Decisions in an open period** (IE engineers, spec §9.6):
- **Approve** the proposal: `grade` = `proposal_grade`; the proposal is cleared.
- **Reject** with a reason: `grade` stays; the proposal is cleared for this period.
- **Set by hand** with a reason: `grade` = the chosen grade.
- Each writes an `ie.grade.decision`. A decision applies to the whole period it is made in, the one holding today, whichever record holds the proposal: on 3 December, November's proposal is decided on December's record (TC-SK-13). Records of closed periods are read-only, and decisions wait while a period is closing.

**Created:** at the previous close for every worker with a record or an evaluation, and by the worker-day builder when a worker enters scope (with `grade` from the worker's last record, else G1).

### 8.4 The close (spec §11.2)
For period p, after `ie_quality`'s step:
1. **Evaluate** (§8.1) and refresh `ie.skill.family` (§8.2).
2. **Inactivity:** a worker with no active credits dated in the `ie.inactive_days` up to p's last day, and no grade set by hand since the first of them: their family rows back to `not_yet`, and, in p + 1, `grade` G1 with an `inactivity` decision.
3. **Next period's records:** for each worker with a p record or an evaluation, the p + 1 record: `grade` = p's `grade`, unless a decision already made in p + 1 stands; `profile_grade` from the refreshed families; `proposal` when they differ, recreated at every close while they differ, whatever was decided before, except for archived employees; `proven_family_ids`. A worker inactive in p and still without work gets no further record.
4. **p's records** are frozen with the period.

### 8.5 Screens (function map 8.11)
- **Grade review:** the open period's records with a proposal, with the evaluations behind them (efficiency, defect rate, volume per family) and the history of decisions; *Approve*, *Reject* (reason), *Set Grade* (reason).
- **Skill matrix:** a pivot of family results by worker and family.
- **Decisions:** the list of `ie.grade.decision`, by worker, kind and user.

---

## 9. `ie_incentive`

### 9.1 `ie.ramp`: requests and approval (spec §8.2, TD-86)
It has a chatter.

| Field | Type | Notes |
|-------|------|-------|
| `line_id`, `product_tmpl_id`, `method_id` | Many2one | The line, the style and the operation, required, index. The method is offered from the style's OB |
| `curve` | Selection `R1` / `R2` / `R3` | required, tracked |
| `reason` | Text | required, tracked |
| `state` | Selection | `requested` (default) / `approved` / `refused`; read-only, tracked, index |
| `requested_by_id`, `request_date` | Many2one `res.users`, Date | whoever last set the operation or the curve; the local date of the request |
| `decided_by_id`, `decided_at`, `refusal_reason` | | read-only. A refusal by rule has a reason and no user |
| `run_id` | Many2one `ie.production.run` | `ondelete='set null'`; empty while the run has not started |
| `day_ids` | One2many `ie.ramp.day` | `date`, `day_number`, `r`; unique `(ramp_id, date)` |
| `date_start`, `period_id` | Date, Many2one | the operation's day 1 in the run and its period; empty before it |
| `recent_style` | Boolean | *Made within 90 Days*: the warning on an approved ramp that breaks the 90-day rule; read-only, tracked |
| `curve_values` | Json | the curve in force on `date_start` |
| `estimate` | Float (16, 4) | the threshold minutes it is expected to give away; set at the request, renewed while it waits |
| `allowance` | Float (16, 4) | what it gave away so far: Σ of its worker-day lines (§9.2) |
| `company_id` | Many2one | from the line |

**For the approver** (non-stored, on the form): the run's label and `date_previous`; the last date the line did this operation in any style; the earlier requests for the same style and operation on any line, with their decisions and allowance.

**The estimate:** Σ over the curve's days of (θ − max(θ_floor, θ × r)) × the operation's share of the garment SAM × the line's NAM per day.
- **The share:** Σ SAM of the OB's operations with that method ÷ the garment SAM, from the BoM of the style (§5.3).
- **The line's NAM per day:** its average over the line's last 10 days with worker-days.
- Without an OB or worker-days it stays empty and reads *not available*; the request can still be decided.

**Groups:** IE engineers request. *Ramp Approver* (`ie_incentive.group_ie_ramp_approver`, implying IE user, implied by no other) decides: production planning.

**Rules:**
- **Several at once:** the wizard `ie.ramp.request` takes a line, a style and one row per operation with its own curve and reason, and creates one request per row.
- **One per operation and run:** creating or approving is refused while another request for the same line, style and method is waiting or approved for the same run, or for the next one. The style's row is touched first, so two users cannot both pass.
- **Approve and refuse** (`action_ie_approve`; wizard with a reason), from `requested`, by approvers, never on a request of their own. **One request at a time,** from its form, where the facts above are shown: the list has no bulk approval, unlike grants and SAM versions (Peter, 2026-12-26: each operation is a case of its own).
- **Send back** (`action_ie_reset`), from `approved` or `refused`.
- **Open periods:** each action is refused once `period_id` is `closing` or `closed`. Before the operation's day 1 there is no period, and nothing to refuse.
- **Locked:** a decided ramp is changed or deleted by nobody; a waiting one by an engineer.
- **An approval or a send-back** triggers the worker-day job, so θ follows.

**Attaching and days,** in `ie.worker.day._ie_prepare(periods)` (§6.4) before the workers are rebuilt, so also in the close:
1. **Attach** each ramp without a run: to the line's run of the style on `request_date`, meaning the latest run started by then with at most `ie.run_break_days` production days of the line since its last day; else to the first run that starts after it.
2. **The 90-day rule,** when `run.date_start` − `run.date_previous` ≤ `ie.repeat_days` (read on the run's first day):
   - **`requested`:** becomes `refused`, without a user, reason *The line made this style within 90 days.* When the run is already known, the request itself is refused with the same message;
   - **`approved`:** stays approved and counts. `recent_style` is set, which shows a warning on the form and puts the ramp in the filter *Approved, Made within 90 Days*. It is cleared when the dates change back.

   Ramps whose day 1 lies in a closed period are left alone.
3. **Days** of approved ramps: from `_ie_operation_days` (§5.7), numbered from 1; r = `curve_values[n − 1]`, or 1 beyond. Days in closed periods are never touched.

**The close check:** no `requested` ramp whose operation has a production day in the period (§10). A request still waiting for its run does not block.

### 9.2 θ per day (spec §8.4)
Added to `ie.worker.day`:
- `theta_day`: max(θ_floor, θ × [Σ s_o r_o + (1 − Σ s_o)]), where s_o is the share of the day's `em_gross` in production credits whose run, method and `credit_date` match a day of an approved ramp with r < 1. Everything else counts at r = 1: other operations, repair credits, a late credit whose date is not one of the ramp's days. A day without EM_g has θ. Stored as a percentage, like M1 to M8.
- `tm` = `theta_day` × `nam`.
- `ramp_line_ids` (`ie.worker.day.ramp`): `ramp_id`, `day_number`, `r`, `share`, `allowance`; one line per ramp day, since late credits of two days can be booked on one date. `allowance` splits the day's (θ − θ_day) × `nam` over its lines by share × (1 − r). The run, line, style, operation and curve are related, stored for grouping.
- `em_unpaid`: the production earned minutes booked on their own date above `paid_minutes`, on a day that is not provisional (spec §5.1, DEC-46). `ie.period` counts such days.

θ and θ_floor are read on the period's first day (DEC-21a).

### 9.3 Monthly figures
Added to `ie.worker.period`:

| Field | Value |
|-------|-------|
| `paid`, `os`, `nam` | Σ over worker-days |
| `os_by_code` | Json: {code: minutes} |
| `em_gross`, `dd`, `em_net` | Σ over worker-days |
| `tm` | Σ of the days' `tm` |
| `excess` | max(0, `em_net − tm`) |
| `m1`, `m3` | `em_net ÷ nam`, `em_gross ÷ paid` |
| `em_unpaid` | Σ over worker-days |

**`ie.worker.period.family`:** one line per family with EM_g in the period: `family_id`, `skill_evaluated`, `proven` (on the period's first day: the record's own `proven_family_ids`), `em_period`. For the worker's sheet and the *Proven Families* filter of the reports. No pay figure reads it.

Minutes with 2 decimals, from unrounded sums. The period's state is `ie_skill`'s `period_state`.

**Refreshed** with the worker-days' rebuild while open, the close's included; **frozen** at close.

### 9.4 Payroll read (TD-49)
`hr.employee.ie_period_record(date)`:
- returns the employee's `ie.worker.period` for the period containing `date`;
- raises "IE period YYYY-MM is not closed" when that period is open or closing;
- returns an empty record for a worker outside scope in a closed period, whose figures read as 0.

Payroll reads `excess`, `grade` and the other fields. The record holds no money, and does not say whether the month is paid: that is payroll's decision (spec §11.5).

---

## 10. Period close (TD-48)
`ie.period.action_close()`, for IE managers.

**Checks,** reported together:
- the period has ended;
- every earlier period of the company is closed;
- `attendance_through ≥ date_to` (`ie_time`);
- no grant dated in the period is `requested` (`ie_time`, TD-77, spec DEC-33 as amended 2026-12-18): *"%(count)s grant requests dated in the period are waiting for approval."*
- no SAM version dated in the period is `requested` (`ie_base`, TD-87);
- no ramp whose operation has a production day in the period is `requested` (`ie_incentive`, TD-86).

Open review items do not block the close (spec DEC-33); their count is shown.

**The button** locks the period row (`FOR UPDATE`), so it waits for bookings in progress (§5.4), and sets `closing` (TD-70). From then on new credits dated in the period are booked in the next one, and the enrichment job skips the company (TD-71).

**The job.** The button then triggers a scheduled job (`ir.cron._trigger`, `odoo/odoo/addons/base/models/ir_cron.py:644`). The job runs with elevated rights, inside a savepoint, and each module adds its step by inheritance:
1. **`ie_base`, `ie_time`, `ie_quality`:** enrich credits, build runs, compute bundle minutes and rebuild worker-days for the period.
2. **`ie_skill`:** evaluate, refresh the family results, apply inactivity, create the next period's monthly records with their proposals (§8.4).
   `ie_incentive` has no step here: step 1's rebuild writes the final monthly figures (§9.3, TD-84).
3. **Lock:** `closed`, `closed_by`, `closed_at`.

On an error everything rolls back, the period returns to `open`, and the error goes to `close_message`.

**After close:**
- builders skip the period;
- grants, defects, repairs, grade decisions and credit changes booked in it are refused;
- late credits are booked in the first open period, with the SAM and the operation's ramp of their credit date (§5.6, §9.2);
- SAM versions dated in it cannot be created, changed, deleted or decided (§5.2);
- ramps whose operation started in it cannot be decided or sent back (§9.1).

There is no reopening.

---

## 11. Reports and screens (v1)

| Function map | Screen | Over |
|--------------|--------|------|
| 5.4 | Review list | `mes.review` |
| 8.1 | Pace by family and operation | credits with bundle minutes |
| 8.3 | Lost time by code, line and worker | worker-day off-standard lines |
| 8.4 | Quality (TD-81): the worker and family defect rate in the skill screens (8.11); failed repairs by repairer, grouped in *Repairs*; defects by operation in the follow-up's pivot. Defects by code, checkpoint and line, DHU and the Pareto are QMS's quality report | evaluations; repairs; attributions; QMS |
| 8.6 | Incentive health: projected excess, share above threshold, ramp days against normal days | monthly records, worker-days |
| 8.8 | Runs with their labels (`ie_base`). Ramps: requests by state, style, line, approver and reason, with the allowance against the estimate. Observed efficiency by run day, and by the operation's own day beside the ramp's curve | runs; `ie.ramp`, `ie.worker.day.ramp`; `ie.run.observation` |
| 8.9 | Grant audit: approved grants by code, requester, approver and line; refused requests by requester; worker-days with grants above paid minutes | grants, worker-days |
| 8.10 | Idle time by worker, line and day | worker-days |
| 8.11 | Grade review, skill matrix, decisions | monthly records, evaluations, family results, grade decisions |
| 8.13 | Efficiency by line, product type, style and month | `ie.run.observation` |
| 8.14 | The worker's monthly sheet, printed | monthly records |

Lists, pivots and graphs on stored fields; Excel through the views' export.

**`ie.run.observation` changes its grain** (step E): one row per run, date, worker and **method** instead of family, with `operation_day` (a dense rank of the operation's dates in the run), `ramp_id`, and `curve` from the ramp's day, 100% without one. A run's later days show the line's normal level beside its ramp days. Line and style efficiency (8.13) reads the same rows and gives the same totals.

**No validation reports** (spec §14.2): the values are reviewed by hand from these screens.

---

## 12. Security summary

| Group | MES | IE |
|-------|-----|----|
| Terminal (device token, no Odoo user) | The sync endpoint only, from allowed networks | — |
| MRP user (planner) | Bundles, tickets; read credits and the review list | — |
| MES supervisor (*Shop Floor: Supervisor*, TD-68) | Review list, credits by hand and moves, terminals and their tokens; reads MOs without editing them | — |
| IE user (incl. payroll officers) | — | Read everything in IE |
| IE line leader | — | Grant requests; repairs |
| IE grant approver (`ie_time`) | — | Approving, refusing and sending back grants, within paid minutes and the codes' caps (TD-77) |
| IE engineer | — | Master data, family scores, entering SAM versions, requesting ramps, grade decisions (approve, reject with a reason, set by hand). As MRP administrators: methods on OB operations, product types on styles, sections (TD-73) |
| IE SAM approver (`ie_base`) | — | Approving, refusing and sending back SAM versions, never their own (TD-87) |
| IE ramp approver (`ie_incentive`) | — | Approving, refusing and sending back ramps, never their own (TD-86): production planning |
| IE parameter manager (`ie_base`) | — | IE parameters, dated ahead (TD-88): a small management group |
| IE manager | — | Everything an engineer and a line leader can; periods and the close; the IE start date. Reads parameters. The four decisions above and the grants need their own groups |
| QC user | — | Attributions on their inspections; repairs and their results (TD-78) |
| MRP manager | Everything a supervisor can (implied); sections | Nothing by itself: production managers who approve grants get *Grant Approver* |

**Network and devices** (MES specification §9.2):
- The sync endpoint answers only allowed networks (TD-66); behind Cloudflare, nginx restores the client address from `CF-Connecting-IP` (applied on test and production 2026-12-12).
- Terminals hold a token that opens nothing but the sync endpoint (TD-56).
- Devices are company-owned and locked to the app (MES-18).
- Refusals are logged and counted (TD-67).

**Back-office accounts:** two-factor login for all employees, enforced by core's `auth_totp_mail_enforce` with the policy *Employees only* (MES-20, agreed 2026-12-12).

**Open (v0.4 TD-OPEN-08):** every IE user reads every worker's monthly record. Narrowing line leaders to their own line's workers waits until it is asked for.

---

## 13. Schedule and volumes

| Job | Module | Every |
|-----|--------|-------|
| Unscanned detection | `mes_capture` | `[P 15 min]` |
| Credit enrichment and runs | `ie_base` | `[P 5 min]` |
| Next period ahead, waiting bookings, operation times of versions coming into force | `ie_base` | Daily |
| Ramps attached and their days, bundle minutes, worker-days, monthly records of open periods: a full rebuild (TD-76, TD-86) | `ie_time` and later | Nightly; hourly once the simulation shows it is quick |
| Close | `ie_base` | On demand |

Judging runs inside each sync call (§3.7). It is small: one coupon's scans.

**Expected volumes,** for about 4,000 garments a day:

| Records | Per day | Per month | Per year |
|---------|---------|-----------|----------|
| Bundles | ≈ 80 | ≈ 2,100 | ≈ 25,000 |
| Scans | 2,000–4,000 | ≈ 100,000 | ≈ 1.2 million |
| Credits | 1,200–2,000 | ≈ 42,000 | ≈ 500,000 |
| Worker-days | ≈ 150 | ≈ 4,000 | ≈ 48,000 |
| Worker-day family lines | ≈ 300 | ≈ 8,000 | ≈ 100,000 |
| Skill evaluations | | ≈ 750 | ≈ 9,000 |
| Ramps and their days | a few | tens | hundreds |

- **Indexes:** as in §3.5, §3.6 and §5.6, plus `(ie_period_id)`, `(employee_id, ie_date)`, `(line_id, credit_date)` and the partial index on `ie_to_enrich` on credits.
- **Uploads:** offline-first means workers never wait for the server, so `workers = 2` limits upload throughput only. The V5 test measures it (§14.3).

---

## 14. Test strategy

### 14.1 Model tests
- **One test class per area** of the acceptance cases, in the module that owns the rule (§1). Expected figures come from `IE_Acceptance_Test_Cases_v1.1.md`, which `ie_reference_calc_v1.py` keeps consistent.
- **Order:** P1 cases first; a module is ready when its P1 cases pass.
- **Judging tests** feed `_mes_sync` batches in different arrival orders and check that the outcome is the same (TD-55).
- **Bundle minutes, paid minutes and shares** are tested against `_attendance_days` fixtures: employees with contracts and calendars, as `hr_attendance_day`'s own tests build them.

### 14.2 Rules from building (`addons/CLAUDE.md`)
- `post_install` for core-record fixtures.
- `allow_inherited_tests_method` when tests are inherited.
- Fixture codes unique.
- Count the tests and read the FAIL and ERROR lines, never just the exit code.
- No `HttpCase`, and no imports from core tests packages.
- Act as test users through company-limited environments.
- After a step that extends another module's model, run that module's suite too.

### 14.3 Outside the test runner
- **Routes:** `curl` against `/mes` and `/mes/api/sync`:
  - a valid token from an allowed address, with duplicates, an undo and a conflicting batch;
  - refusals: a wrong token, a revoked token, an archived terminal, an oversized batch, a request from an address outside the allow-list. For the last, set the list to exclude the tester's own address: a forged `X-Forwarded-For` cannot produce it, since nginx appends the real address and ProxyFix reads only the last entry (`odoo/odoo/http.py:185`).
- **The PWA** is checked by hand on a device used by one person and one shared by several:
  - scanning online and offline;
  - a day's queue synced at once;
  - the identity timeout, the undo, unknown codes;
  - the clock offset after changing the device clock.

  JavaScript test suites cannot run on this image (its build strips the test assets).
- **The simulation** (agreed 2026-12-14): a script outside `addons/`, like the IE prototype, creates workers with badges, bundles and tickets, and sends a realistic month of scans for about 150 workers through the real sync route as terminals would: batches from several terminals, late batches, conflicts, undos, missing finishes. It feeds the IE modules with realistic data, start and finish times included, and is the scaled production test.
  - **It creates attendance as well as scans** (2026-12-18): the test instance holds no attendance after May 2026, so final worker-days would read 0 paid minutes.
  - **It measures** how many bundle groups end at the cap (TD-OPEN-17).
- **V5 (viability gate),** run with the simulation: a synthetic day of 4,000 scans, uploaded in batches from several terminals at once with `workers = 2`. Measure throughput, and check that the outcome matches the same scans sent in order.

---

## 15. Setup before the start
Data and configuration, not design:
- **Badges:** a Badge ID and printed card for every worker who scans; none exist today.
- **Accounts:** install `auth_totp_mail_enforce` and enforce two-factor login for employees (MES-20); outgoing mail must work, since users without an authenticator app get codes by email.
- **Scanners:** 2D imagers are recommended: they read Code 128 and QR coupons and the setup QR (Bundle Tickets note §8.3).
- **Tickets:** the pilot of the Bundle Tickets note §9 settles media, printer, layout and symbology.
- **Devices and users:**
  - company-owned devices locked to the app (kiosk or screen pinning), each with a register entry and a token;
  - the factory's fixed public IP in the server-wide allowed networks;
  - Odoo users for the line leaders who request grants, the production managers who approve them (*Grant Approver*), the planners who approve ramps (*Ramp Approver*), the person who approves SAMs (*SAM Approver*, not the engineer who enters them), the parameter managers and the supervisors who work the review list, with two-factor login (MES-20).
  - Caps per worker-day on the off-standard codes where the IE wants them; none are set at the start (spec §5.2).
- **Optional, outside the module:** an nginx rule limiting `/mes` to the factory address, and a request-rate limit like the one on `/web/login`.
- **Master data:**
  - machine types; families on their machine types, **settled and scored before the start** (spec §3.1), the grading thresholds tried on this list first (OPEN-01); methods with SAM versions, approved in bulk by a second person; product types on styles;
  - sections; BoM operations pointing to methods and naming their sections;
  - `ie_is_line` on sewing lines, with `costs_hour = 0` and a capacity of 1 (TD-64, TD-74).
- **Start IE** for the garment company (§5.5): the start date, its periods and the IE parameters. **Do it before the start date comes,** since the starting values are locked from that day (TD-88). In the first 90 days the system does not know what the lines made before: the ramp approver judges from their own knowledge (spec §8.2).
- **Attendance:** imports kept up to date, and `attendance_through` set after each import. *Attendance Complete Through* is set when payroll closes attendance, and the IE period is closed only after that: attendance corrected after the IE close never reaches the closed period. The two are linked by procedure, not in code (2026-12-18).
- **No initial grades:** every worker starts G1 in the first period; the first months give the evaluations their data (spec §9.8).
- **Whether the first months are paid** is payroll's and management's decision (spec §14), not a setting here.

---

## 16. Interfaces and effects on other modules

| Module | Effect |
|--------|--------|
| `l10n_vn_payroll` | Its design (Payroll Technical Design v0.7 §10.4) reads `ie_units` and an attainment from `ie_period_record`. IE v1 provides `excess` and the approved grade instead, and no attainment (Peter, 2026-12-10). It also has to settle how the grade leads to a pay level, and attainment while a worker learns a new family (spec OPEN-20). Payroll's design is updated through payroll's own workflow, which plans around IE (TD-OPEN-12). |
| `mrp_bom_conversion_cost` | Unaffected. Valuation from IE's SAM is deferred. |
| `hr_attendance_day` | Read only, through `_attendance_days` and `hr.attendance` write dates. |
| `qms_catalog`, `qms_quality_control` | Defect codes, and the failed inspection lines QC attributes (TD-78). |
| `qms_quality_report` | Its inspection work centre takes the line of the order's bundles, through `qms_quality_report_mes` (TD-81). |
| `quality_control_mrp_oca` | Closing MOs still needs Quality Control / User (FG-30), independently of IE. |

---

## 17. Open items and flag resolution

### 17.1 Open items

| ID | Item |
|----|------|
| TD-OPEN-08 | Who reads monthly records: every IE user, for now (§12). |
| TD-OPEN-10 | **Closed 2026-12-14:** settled in `docs/modules/mes_terminal.md` (plain classic scripts, IndexedDB stores, generated sounds, routes without extensions, the app at `/mes/`). |
| TD-OPEN-11 | Ticket paper format and printer (MES OPEN-M3). |
| TD-OPEN-12 | Payroll's read of IE: `excess` and the grade instead of units and attainment (§16); the grade's pay level and learners' attainment (spec OPEN-20). |
| TD-OPEN-13 | **Closed 2026-12-17:** TD-59 and TD-60 agreed with `ie_time`'s module doc. TD-53, 57, 62, 63 and 64 were agreed on 2026-12-12; TD-54, 55 and 58 on 2026-12-14; TD-61 and TD-65 on 2026-12-15. DEC-21a (parameter dates) and TD-51 agreed on 2026-12-18. |
| TD-OPEN-18 | **`mes_capture`'s lock (2026-12-18):** `mes.bundle._mes_lock` is a plain `SELECT … FOR UPDATE` (`addons/mes_capture/models/mes_bundle.py:254-259`). Under repeatable read, two syncs carrying the first scan of the same coupon at once may both find no credit, and the second may hit the unique index on active credits (`mes_credit_active_uniq`): its event would be stored as an error instead of retried. Touching the bundle row instead turns the second into a serialization failure, which `mes_capture` step 2.1 re-raises for a retry. A test first; then the change, as a small `mes_capture` step. The same touch would close the remaining gap of TD-77's approval lock. |
| TD-OPEN-16 | **Watch, first months (2026-12-18):** family shares of credits without bundle minutes. On a mixed day, credits set by hand, moved or late have earned minutes but no bundle minutes, so their family gets earned minutes without a share of NAM, which raises its efficiency. Measured in the first months; no spec change. A possible rule, not adopted: such credits count their standard minutes as bundle time for the shares. **Repairs added 2026-12-21:** a worker who sews part of the day and repairs in another family has the same effect, and it is larger for a regular repairer. **2026-12-22:** scanned repairs now have bundle minutes (TD-82); repairs set by hand remain in this watch. |
| TD-OPEN-19 | **Watch, first months (2026-12-22):** repair time against the SAM (spec OPEN-17). Repair credits' pace (earned ÷ bundle minutes) by operation, against production pace; a repair factor only if the data shows a consistent gap. |
| TD-OPEN-17 | **Watch, simulation (2026-12-18):** bundle groups ending at the cap. Calendar breaks are lunch lines only (`odoo/addons/hr_contract/models/hr_employee.py:225-245`), so a day's last bundle without a finish runs overnight into the cap (spec TC-CAP-08a) and gives its family up to 3 × its standard minutes. The simulation measures the share of groups at the cap. |
| TD-OPEN-15 | **Closed 2026-12-23** (Peter): adopted as the ramp allowance, on the worker-day's ramp lines (TD-84). Per run, the minutes the ramp gave away, Σ (θ − θ_day) × NAM over its ramp days. |
| TD-OPEN-14 | **Closed 2026-12-14.** Cancelling an MO cancels its bundles and keeps their credits; the reference set includes bundles of MOs done within the last 7 days (§3.9, §3.11). Was: for `mes_capture` step 2: what cancelling an MO does to bundles that already hold credits (spec §4.1 "a cancelled bundle earns nothing" against refusing to cancel a credited bundle), and whether the reference set includes bundles of done MOs, whose late scans are valid. |

### 17.2 Flags of the spec and the MES specification

| Flag | Where |
|------|-------|
| FLAG-TECH-15 Bundles, tickets, coupon identity | §3.2, §3.3, TD-57 |
| FLAG-TECH-16 Offline capture, ordering, review list | §3.5–3.8, §4, TD-55 |
| FLAG-TECH-17 Bundle time and shares | §6.3, §6.4 |
| FLAG-TECH-18 Attendance | §6.2, §6.4, TD-60 |
| FLAG-TECH-19 Parameters | §5.5, TD-61, TD-88 |
| FLAG-TECH-20 Close | §10 |
| FLAG-TECH-21 Defect limit | §7.1 |
| FLAG-TECH-22 Payroll read | §9.4 |
| FLAG-TECH-23 Grant approval | §6.1, TD-77 |
| FLAG-TECH-24 Ramps per operation | §9.1, §9.2, TD-86 |
| FLAG-TECH-25 Control | §5.2 (SAM), §5.5 (parameters), TD-87, TD-88 |
| FLAG-TECH-26 Family grades | §5.2, §8.3, TD-85 |
| FLAG-TECH-M1 MO split, merge, quantity change | §3.2: cancel, backorder (TD-63). Splitting and merging MOs that have open bundles are refused (`_pre_action_split_merge_hook`). A change of MO quantity is free: bundle quantities stand on their own |
| FLAG-TECH-M2 Code formats | §3.3, TD-57 |
| FLAG-TECH-M3 PWA | §4 |
| FLAG-TECH-M4 Endpoints | §3.10 |
| FLAG-TECH-M5 Judging order | §3.7 |
| FLAG-TECH-M6 Terminal tokens, allow-list, limits | §3.4, §3.10, §3.12, TD-56, TD-66, TD-67 |
| FLAG-TECH-M7 Modules | §1, TD-53 |

---

## Change log

| Version | Date | Change |
|---------|------|--------|
| 0.1–0.4 | 2026-10-21 to 2026-11-06 | See `Archive/IE_Technical_Design_v0.4.md`. |
| 1.0 | 2026-12-11 | Rewritten for spec v1.1 and the MES specification v0.1.<br>• **Modules:** seven, in one dependency chain, with a build order and readiness per step.<br>• **MES:** bundles under the MO, tickets with Code 128 coupons, terminals with persistent keys on bearer routes, the scan journal, credits, order-independent judging, the review list, the sync endpoint and reference set, company settings, and the PWA.<br>• **IE:** master data without machine classes; IE fields on credits with booking dates; runs with the class on the style; grants with limits by role; bundle minutes from start and finish scans; worker-days with paid minutes from `hr_attendance_day`; defects and repairs; skill evaluation, qualifications with IE confirmation, and grades; leeway, θ per day and excess; the monthly record; the payroll read.<br>• **Also:** close, reports, security, schedule, volumes, test strategy, setup, effects on payroll.<br>• **v0.4 reviewed** decision by decision (§0.2). TD-53 to TD-65 proposed. |
| 1.0 | 2026-12-11 (security) | **Security, with the MES specification §9.2.** TD-56 rewritten: per-terminal MES tokens instead of Odoo API keys, since a global API key also opens Odoo's general external API. New TD-66 (network allow-list in the module, behind the reverse proxy) and TD-67 (limits and refusal logging). Terminal group and users removed (§3.1). Token fields and actions on the register (§3.4); endpoint checks (§3.10); settings (§3.12); app shell, HTTPS and refusals (§4); security summary (§12); route tests (§14.3); setup (§15). |
| 1.0 | 2026-12-12 (security review) | **Decisions agreed by Peter:**<br>• TD-66 revised: the allow-list covers the sync endpoint only, as one server-wide setting, with nginx restoring the client address behind Cloudflare;<br>• TD-62 notes the allow-list is not a company setting;<br>• new TD-68: the *Shop Floor: Supervisor* group;<br>• MES-20 (two-factor login for all employees) agreed in the MES specification.<br>Decision rows only: §3.1, §3.10, §3.12, §4.1, §12 and §14.3 still have the earlier wording; the `mes_capture` module doc applies the decisions. |
| 1.0 | 2026-12-12 (master data, body) | **TD-69:** machine types, each family on one machine type, the skill-evaluated default, product types, sections from `mes_capture` (spec DEC-38). New §0.3 records fit-gap FG-16 to FG-20. **Body brought in line** with the decisions of 2026-12-12: groups (§3.1), bundle rules from the code reading (§3.2), sections and tickets per section with the symbology setting (§3.3, MES-22, MES-23), token fields (§3.4), the endpoint's refusals and its difference from Odoo's JSON-RPC (§3.10), settings (§3.12), the unrestricted shell and the service worker's route (§4.1), master data (§1, §5.1–5.3), security summary (§12), route tests (§14.3), setup (§15), open items TD-OPEN-13 and 14 (§17). |
| 1.0 | 2026-12-12 (agreements) | TD-53, TD-57, TD-62, TD-63 and TD-64 agreed by Peter, as recommended in the `mes_capture` module doc. TD-OPEN-13 updated. |
| 1.0 | 2026-12-14 | No terminal modes (MES-03, MES-04, MES-11 revised): `mes.terminal.mode` replaced by `identity_timeout_min` (§3.4); `mes_shared_identity_s` removed (§3.12); identity rule (§4.2); readiness and PWA checks reworded (§1, §14.3). |
| 1.0 | 2026-12-14 (capture, step 2) | TD-54, TD-55 and TD-58 agreed by Peter, TD-55 with two additions: a removed credit stays removed, and a refused change keeps the holder. TD-OPEN-14 closed: an MO's cancel keeps earned credits; the reference set includes bundles of MOs done in the last 7 days. Refusals as plain codes and `save_session=False` agreed. §3.5–3.11 updated: `error` results and items, `removed` and `note` on credits, the refusal hook, unscanned detection over touched bundles, reasons for every action, routings in the reference set. |
| 1.0 | 2026-12-14 (readiness) | §1 readiness corrected: each TC-CAP case is assigned to the module that owns its rule (capture parts to `mes_capture`, the device's behaviour to `mes_terminal`, booking dates to `ie_base`, bundle minutes to `ie_time`). `mes_capture` marked done. |
| 1.0 | 2026-12-14 (terminal) | §4.2 *Refusals* corrected: plain refusal codes, as agreed for §3.10. |
| 1.0 | 2026-12-14 (terminal decisions) | §4.2 scanner input (1D/2D HID, no camera, MES-24) and undo (button and command card, MES-12); TD-OPEN-10 closed by `mes_terminal`'s module doc. |
| 1.0 | 2026-12-14 (terminal code) | §4.1 storage corrected against `mes_terminal`'s code: the current worker is kept in memory, not in IndexedDB. |
| 1.0 | 2026-12-14 (order) | Build order agreed by Peter: the IE modules proceed without terminal hardware; device checks and a one-line pilot run in parallel when it arrives; the simulation (§14.3) is built with `ie_time` and carries V5. §1 readiness rows 2 and 4, §14.3. |
| 1.0 | 2026-12-15 (decisions) | **Decision rows only,** from the review before `ie_base` (Peter, 2026-12-15): TD-61 and TD-65 agreed with additions; TD-59 and TD-60 left to `ie_time`; new TD-70 (booking at creation, the refusal by booking period), TD-71 (enrichment flag, the close, `mes_capture`'s look-back), TD-72 (IE start date, periods ahead, read-only mode), TD-73 (fields and access corrected against the code), TD-74 (the archive's OB items by name), TD-75 (runs: difficulty and familiarity, late credits); TD-OPEN-13 updated, TD-OPEN-15 added. The body (§1, §5, §10, §13, §15) still has the earlier wording; it is brought in line after spec, rationale, function map and test cases, before the `ie_base` module doc. |
| 1.0 | 2026-12-15 (body) | **Body brought in line** with TD-70 to TD-75 and spec DEC-13 (amended), DEC-40, DEC-41: §5 rewritten (groups and access, family code, SAM versions frozen in closed periods and operation times, garment SAM per variant, the start date on the company, periods created ahead with closed dates and booking, the parameter catalogue with `ie.return_days` and the spec's read dates, the start action, booking and the change hook, the enrichment flag, runs with style class, familiarity and earlier runs, late credits); §0.2 (TD-12, TD-44), §1 (ie_base's scope and readiness), §3.8 (look-back follow-up), §9.1 (late credits' r), §10 (the button's lock, the enrichment pause, after close), §12, §13 (daily job, indexes) and §15 (start IE) updated. |
| 1.0 | 2026-12-16 (review) | Three refinements from a review, adopted: credits dated after today wait unbooked and the daily job books waiting credits (TD-70; §5.4, §5.6); SAM versions frozen across companies, checking the old and new date (TD-72; §5.2); runs rebuilt per line for all styles (TD-75; §5.6, §5.7). |
| 1.0 | 2026-12-16 (review 2) | TD-70: the retry a lost lock race relies on needs `mes_capture` step 2.1 (concurrency failures re-raised from `_mes_receive`), before `ie_base` step 2; §3.7 *Errors* and §3.8 follow-up updated. |
| 1.0 | 2026-12-17 | TD-75 amended (Peter): a run's style class is fixed when it is created; a style's ramp class change reaches new runs only and flags nothing; ramp class and product type tracked on the style (§5.3, §5.6, §5.7, TD-71 note). |
| 1.0 | 2026-12-17 (as built) | §5 aligned with `ie_base` as built (steps 1–3.1, 55 tests): TD-72 and TD-75 notes (the start action in IE's menu and the start date set once; the builder's closed-only rule, how far back a rebuild reaches, runs set aside, spanning runs reset); §5.1 checkboxes; §5.3 garment SAM with elevated rights on both variant forms, *IE Product Type*; §5.4 the builder's closed dates; §5.5 the start wizard; §5.6 *Waiting*, `ie_run_id`, `ie_late`, IE's credit lists; §5.7 rebuilds. |
| 1.0 | 2026-12-17 (`ie_time`) | TD-59 and TD-60 agreed (Peter) with `ie_time`'s module doc; new TD-76: bundle minutes and worker-days rebuilt for every open period on a timer instead of watermarks or a queue. §6.3 (the group ends at the first of finish and next start; no bundle minutes for credits by hand and late credits), §6.4 (the rebuild, days up to today), §13 and TD-OPEN-13 updated. |
| 1.0 | 2026-12-18 | Review before `ie_time` step 2 (Peter, 2026-12-18). TD-59: credits moved to another worker get no bundle minutes (spec §9.2). TD-76: worker-days stop at yesterday; each worker rebuilt in its own savepoint, the scheduled job committing after each, the close keeping one savepoint. §6.5: M6's numerator counts only credits with bundle minutes; the rebuild writes each grant's worker-day and line for the grant audit (step 3). TD-48's background close and TD-51 (spec DEC-21a) agreed. §14.3: the simulation creates attendance and measures groups at the cap. §15: *Attendance Complete Through* set when payroll closes attendance, the IE close after it. New watch items TD-OPEN-16 (shares of credits without bundle minutes) and TD-OPEN-17 (groups at the cap). |
| 1.0 | 2026-12-18 (step 1.1) | §6.1 concurrency: approval locks the worker-day's grants, not the worker's employee row, which would not stop a race under repeatable read. |
| 1.0 | 2026-12-18 (later) | New TD-77 (Peter): grants by request and approval, after spec DEC-31's revision. §6.1 rewritten (states, the *Grant Approver* group, approve, refuse and send back, the paid-minutes check and caps per code, locking, access); §6.4 counts approved grants and adds `os_over_paid`; §10 close check for waiting requests; §5.1, §5.5 (`ie.leader_grant_limit` removed), §11 (8.9), §12, §15 and §17.2 updated; TD-31 and TD-32 notes in §0.2. |
| 1.0 | 2026-12-18 (`ie_time` step 3 spec) | §6.4: a stored `em_net`, written as `em_gross` until `ie_quality` subtracts deductions, so M1's SQL never changes (a reviewer's point). §6.5: zero denominators on one row; M5 by code as minutes. |
| 1.0 | 2026-12-18 (roadmap) | §1: the 2026-12-14 order replaced by the roadmap to shadow mode (Peter). |
| 1.0 | 2026-12-18 (QC attributions) | New TD-78 (spec DEC-42): §7 rewritten around `ie.defect.attribution` on QC inspection lines (states, booking on `date_done`, derived fields written by the rebuild, limits with a touched lock, bundles offered, repairs on attributions, access); §1 (`ie_quality`'s dependencies and readiness), §0.2 (TD-24, TD-26), §12, §16. New TD-OPEN-18: `mes_capture`'s plain row lock. |
| 1.0 | 2026-12-21 | §7.1 aligned with `ie_quality` step 1 as built: attributions on the inspection naming their line, the line limit at confirmation, backorders' bundles offered, no attributions on re-inspections. |
| 1.0 | 2026-12-21 (repairs) | New TD-79 (Peter): the rules of repairs before `ie_quality` step 2. §7.2 rewritten (who decides and when, the stamped date, partly passed, corrections, the figures), §7.1 (`to_repair_qty` instead of `state`, the inspection held by repairs), §7.3, TD-25 and TD-26 notes. §6.4: repair credits enter the shares of a day without bundle minutes and the day's line (`ie_time` step 5). TD-OPEN-16 extended to repairs. |
| 1.0 | 2026-12-21 (outcomes) | After `ie_quality` step 2's UI check (Peter): new TD-80, every attributed defect ends repaired or closed with a usage decision; TD-79 amended, a repair's result may come before the inspection's approval and counts from it. §7.1, §7.2, §7.3. |
| 1.0 | 2026-12-22 | New TD-81 (Peter, spec DEC-44): quality analysis is QC's; IE keeps the worker and family defect rate in skill; the bridge `qms_quality_report_mes` gives QMS's report the bundles' line; defects by operation as a pivot on the follow-up. §11 (8.4), §16. |
| 1.0 | 2026-12-22 (skill and repairs) | Spec DEC-29 revised and DEC-45, MES-26 (Peter). New TD-82: repairs scanned as repair credits (`kind`, the unique index on production credits only, the `repair` event and judging, the clearance hook, `ie.repair` as the allocation to defects, worker-days counting kinds); TD-79's recording amended. New TD-83: §8 rewritten (evaluations with snapshots, current family results, the approved grade written not computed, proposals at every close, decisions with reasons, inactivity); §9.2 leeway on families not proven. §1, §3.5–3.8, §6.3, §6.4, §7.2, §10–12, §15, §16; TD-OPEN-16 updated, new TD-OPEN-19. |
| 1.0 | 2026-12-23 | Before `ie_skill` (Peter; `docs/modules/ie_skill.md`). TD-83, §5.5, §8, §9.2: `ie.inactive_days` 365, a grade by hand counts as activity; decisions made on the current period's record; no `skill_evaluated` snapshot; records stop after inactivity and archived employees get no proposals; the leeway reads the monthly record's proven families, since the close refreshes the current results before the pay step. |
| 1.0 | 2026-12-23 (before `ie_incentive`) | New TD-84 (Peter; spec DEC-46; `docs/modules/ie_incentive.md`). §5.7, §9.1, §9.3, §10, §11; TD-OPEN-15 closed. Capture monitoring (8.12) deferred, 8.13 and 8.14 added. |
| 1.0 | 2026-12-26 | §1: `ie_quality`, `ie_skill` and `ie_incentive` done; every v1 module is built. |
| 1.0 | 2026-12-26 (difficulty, ramps and control) | Spec DEC-11, DEC-13 and DEC-29 revised, DEC-07 and DEC-16 removed, DEC-47 (Peter). **New, proposed:** TD-85 (family scores and the derived grade), TD-86 (`ie.ramp` in `ie_incentive`, per line, style and method), TD-87 (SAM versions by approval), TD-88 (parameters under control), TD-89 (no leeway, no mode).<br>• **Rewritten:** §5.7 (runs as facts, without a class), §9 (ramps, θ per ramped operation, the monthly figures without the leeway); §5.5 *Editing*.<br>• **Changed:** §1 with the steps A to E, §5.1–5.4, §5.6, §8.1, §8.3, §10–13, §15–17; notes on TD-61, 65, 72, 75, 83, 84 and in §0.2. |
| 1.0 | 2026-12-26 (agreed) | TD-85 to TD-89 agreed (Peter), with one change: an approved ramp that breaks the 90-day rule gets a warning, `recent_style`, instead of a refusal (TD-86, §9.1). |

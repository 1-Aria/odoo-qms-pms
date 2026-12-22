# ie_time

Industrial engineering time, part 4 of the IE-MES suite:
- off-standard codes, each with an optional cap, and grants of minutes by request and approval;
- the completeness date of attendance on each period;
- bundle minutes on credits, from the worker's start and finish scans;
- worker-days: paid, granted and net available minutes, earned minutes, pieces, bundle and idle minutes, the
  minutes by code and the families' shares of the day;
- the metrics M1 to M8, as ratios of sums.

Design: `docs/IE-MES/IE_Technical_Design_v1.0.md` §6 (TD-59, TD-60, TD-31, TD-77); business rules:
`docs/IE-MES/IE_Business_Logic_Spec_v1.1.md` §5, §7, §9.2 (DEC-02, DEC-14, DEC-31, DEC-32, DEC-37); expected results:
`docs/IE-MES/IE_Acceptance_Test_Cases_v1.1.md` (TC-TA-01 to 09, TC-CAP-01, 07, 08 for bundle minutes, TC-MET-01, 02).

## Steps

| # | Scope | Status | Result |
|---|---|---|---|
| 1 | Off-standard codes (seeded) and grants: open periods only, the leader limit, several workers at once. The completeness date on periods and its close check. Access, menus. Tests | done; grants reworked in 1.1 | 2026-12-17, `-i ie_time` with tests: `exit=0`, 11 post-tests. Then `-u mes_capture` with tests: `exit=0`, 143 post-tests (`mes_capture` 77, `ie_base` 55, `ie_time` 11), no failures: `ie_base`'s suite passes with the new close check through its `_ready_to_close` helper. UI checked by Peter 2026-12-18, as designed, with one finding: a line leader changed a production manager's grant (120 → 35 → 45 minutes) while the worker-day held 85 minutes of grants, since the limit counted leaders' grants only and editing made the grant a leader's. It led to grants by request and approval (spec DEC-31 revised, TD-77): step 1.1 |
| 1.1 | Grants by request and approval (TD-77, D3): states, the *Grant Approver* group, approving within paid minutes and the code's cap, refusing with a reason, sending back; requests editable by their requester and approvers, decided grants locked; the codes' caps; the wizard's *Request and Approve*; the close refused while requests wait; `limited` and the leader limit removed, and `ie_base` step 3.2 drops `ie.leader_grant_limit` from its catalogue. Tests (17 in steps 1 and 1.1) | done | 2026-12-18, `-u mes_capture` with tests: `exit=0`, 149 post-tests (`mes_capture` 77, `ie_base` 55, `ie_time` 17), no failures. UI checked by Peter: requests by a line leader, approve, refuse with a reason, send back, the leader locked out of decided grants, *Request for Several Workers*, OS-03 capped at 120 refusing 150; a grant dated 15 December refused for 0 paid minutes (attendance complete through 16 December, none on test), grants after 16 December approved on the calendar's minutes |
| 2 | Bundle minutes on credits (TD-59). Worker-days with paid minutes from attendance (TD-60), grants, NAM, earned minutes, pieces, bundle and idle minutes, the minutes by code and the family lines; the line of the day; scope. The full rebuild of open periods on a timer (TD-76), one worker at a time, up to yesterday; *Recompute Period*, the trigger on the completeness date, the close step. Tests | done | 2026-12-18: 23 tests; the reviewer's two points adopted (D6, D8). First run: 172 post-tests, 3 failures, all in the tests (an instance code cap from the UI check, a 4-decimal field compared to 7 places, Odoo recomputing validated overtime awaiting approval when another attendance is created); fixed. Second run: `exit=0`, 172 post-tests (`mes_capture` 77, `ie_base` 55, `ie_time` 40), no failures. UI checked by Peter: *Recompute Period* on December, worker-days and their lines, bundle minutes on credits, IE user read-only |
| 3 | Metrics: `em_net` on worker-days; ratio fields on worker-days and credits, grouped as ratios of sums, M6 over credits with bundle minutes; each grant's worker-day and line (D12); the code lines' stored worker, date and line; the time screens under *Reporting* (lost time, idle time, grant audit by code, requester or approver and line, pace). Tests (7) | done | 2026-12-18, `-u mes_capture` with tests: `exit=0`, 179 post-tests (`mes_capture` 77, `ie_base` 55, `ie_time` 47), no failures. UI checked by Peter: ratios grouped by line as ratios of sums, the four *Reporting* screens, read-only for an IE user |
| 4 | Extension points for `ie_quality` in the worker-day rebuild, with no change of behaviour: `_ie_prepare`, `_ie_in_scope`, `_ie_day_extras`, `_ie_finish_day`, `_ie_day_float_fields`, `_ie_family_float_fields` (`docs/modules/ie_quality.md` D1). `18.0.4.0.0`. The 47 tests pass unchanged | done | 2026-12-21, `exit=0`, 179 post-tests (`mes_capture` 77, `ie_base` 55, `ie_time` 47) |
| 6 | **Credits by kind** (TD-82): worker-days split production and repair credits; repair credits in the bundle-time sequence by their credit date (D14). `em_repair` moves here from `ie_quality`. `18.0.6.0.0`. Tests (3) | done | 2026-12-22. First `-u mes_capture` with tests: 246 post-tests, 3 failures, all in `ie_quality`'s repair-credit refresh (fixed: it skips credits without lines, and the rebuild also refreshes the repair credits of its periods' defects). Then `-u ie_time`: `exit=0`, 101 post-tests; `-u qms_quality_control`: `exit=0`, 154 post-tests. The migration deleted the four test repairs |
| 5 | Further earned minutes in the rebuild, for `ie_quality`'s repair credits (D13): they enter the day's and the family's `em_gross`, the shares of a day without bundle minutes, and the day's line. No change without them: the 47 tests pass unchanged. `18.0.5.0.0`. Tests (3) | done | 2026-12-21, `-u mes_capture` with tests: `exit=0`, 200 post-tests (`mes_capture` 77, `ie_base` 55, `ie_time` 50, `ie_quality` 18), no failures |

## Technical design decisions this module settles

| TD | Subject | Settled |
|---|---|---|
| TD-59 | Bundle minutes are derived by IE from start and finish times, not stored by capture | **Agreed 2026-12-17 (Peter).** `mes_capture` keeps `date_start` and `date_finish` on each credit (`addons/mes_capture/models/mes_credit.py`); everything else is IE's rule (spec §9.2) and changes with IE's parameters. Two precisions (D6): credits set by hand and late credits get none. **2026-12-18 (Peter):** credits moved to another worker get none either (spec §9.2) |
| TD-60 | Paid minutes from `hr.employee._attendance_days()`; calendar breaks from the contract-aware `_employee_attendance_intervals(…, lunch=True)` | **Agreed 2026-12-17 (Peter),** checked against the code. `overtime_hours` is approved overtime only: `min(overtime, approved)` with the unapproved rest in `unapproved_hours` (`addons/hr_attendance_day/models/hr_employee.py:205-207`). `expected_hours` comes from the calendar's work intervals, which leaves remove (`:195`), so a day of leave reads 0. The lunch intervals follow the worker's contracts and fall back to the employee's calendar (`odoo/addons/hr_contract/models/hr_employee.py:225-245`, `odoo/addons/hr/models/hr_employee.py:644-650`) |
| TD-76 (new) | **Bundle minutes and worker-days are rebuilt for every open period on a timer,** not from watermarks or a queue of changes | **Agreed 2026-12-17 (Peter).** A watermark misses a source that commits after a run with an older `write_date`, and a deleted attendance leaves none. A queue needs hooks on every source (credits, grants, attendance, the completeness date) and misses any dependency outside them: a credit on D+1 changes D's bundle minutes, and leaves, holidays and calendars change paid minutes. A full rebuild needs no hooks and corrects itself on every run; figures can be up to one run old (D8, D9). **2026-12-18 (Peter):** worker-days stop at yesterday; each worker in its own savepoint, the scheduled job committing after each; the close keeps one savepoint (D8) |
| TD-77 (new) | **Grants by request and approval,** replacing limits by role (spec DEC-31 revised) | **Agreed 2026-12-18 (Peter).** D1, D2, D3, D4; step 1.1 |
| TD-79 (new) | Repairs (`ie_quality`); here, the further earned minutes a worker-day can carry | **Agreed 2026-12-21 (Peter).** D13; step 5 |

## Divergences from the design

Against technical design §6 before 2026-12-17; each is now recorded there (TD-59, TD-76, amended 2026-12-18):
- **A full rebuild of open periods on a timer, not watermarks** (TD-76): no hooks on credits, grants or attendance (D8, D9).
- **Worker-days stop at yesterday** (company-local). A provisional day reads the calendar's expected minutes, so today would show a full day of idle time until the next run. Each rebuild adds the day just ended.
- **Moved credits get no bundle minutes** (spec §9.2 amended 2026-12-18): their start and finish times are the first scanner's.
- **Late credits get no bundle minutes.** Bundle minutes count on the credit date (spec §9.2), which for a late credit lies in a closed period that never changes (D6).

## Decisions

| # | Decision |
|---|---|
| D1 | **Access** (technical design §6.1, TD-77).<br>• `ie.offstandard`: IE user read; line leader read, write, create, unlink, narrowed by D3 (requests only; the requester's own unless an approver); IE manager as line leader.<br>• **Grant approver:** `ie_time.group_ie_grant_approver`, *Grant Approver*, in the Industrial Engineering category, implying `ie_base.group_ie_line_leader`. Only it approves, refuses and sends back. Neither `mrp.group_mrp_manager` nor the IE manager implies it: production managers who approve get it by name.<br>• `ie.offstandard.code`: IE user and line leader read; IE manager all.<br>• `ie.worker.day` and its lines: IE user read. Written only by the builder, with elevated rights.<br>• Wizards: `ie.offstandard.grant`, line leader; `ie.offstandard.refuse`, grant approver. |
| D2 | **Off-standard codes.** `ie.offstandard.code` (code, name, `max_minutes`, active), shared by companies. Seeded `noupdate` with spec §5.2's list: OS-01 to OS-04 and OS-06 to OS-10 with their names, without caps. OS-05 is retired (repairs earn credit). The IE edits and adds freely.<br>• **The cap** (step 1.1, spec §5.2): `max_minutes`, *Cap per Worker-Day*; 0 means no cap (a code nobody may use is archived instead). |
| D3 | **Grants** (`ie.offstandard`, spec §5.2, DEC-31 revised 2026-12-18, TD-77; step 1.1).<br>• **Fields:** worker, date (default today, local), code, minutes > 0, note; `state` (`requested`, `approved`, `refused`), `decided_by_id`, `decided_at`, `refusal_reason`; period and company. The requester is `create_uid`.<br>• **Open periods only:** create, write, unlink and every action are refused unless the grant's date lies in an open period of the worker's company on or after the company's IE start date: *Grants can only be dated in an open IE period (%(date)s).*<br>• **Requests:** created `requested`, whatever the values say. While `requested`, the requester and approvers may write or delete it; anyone else: *Only the requester or a grant approver can change this request.*<br>• **Locked:** an `approved` or `refused` grant cannot be written, except `day_id` (step 3, D12) and the actions' own writes (with elevated rights under the context key, which a client cannot supply), nor deleted; the decision fields are written only by the actions (*A grant's decision changes only through Approve, Refuse and Send Back.*): *Approved and refused grants cannot be changed or deleted; a grant approver can send one back.*<br>• **Approve** (`action_ie_approve`, approvers, one or many `requested` grants): by worker and date, in id order, the worker-day's grants locked `FOR UPDATE` (a grant another approval changed fails the transaction, which Odoo retries), the day's approved grants counted first:<br>&nbsp;&nbsp;– **paid minutes:** from one `employee._attendance_days(date, date)` call, (`normal_hours` + `overtime_hours`) × 60 when `date ≤ period.attendance_through`, else `expected_hours` × 60, 0 for a date not returned. Approved + this grant > paid: *Approving %(minutes)s min would give %(name)s %(total)s min of approved grants on %(date)s, above the %(paid)s paid minutes.*<br>&nbsp;&nbsp;– **the code's cap:** when `max_minutes` > 0, the day's approved minutes of the code + this grant > cap: *%(code)s is capped at %(cap)s min per worker-day; %(name)s would have %(total)s min on %(date)s.*<br>&nbsp;&nbsp;– One refusal raises and approves none. Otherwise `state = approved`, `decided_by_id` = the user, `decided_at` = now.<br>• **Refuse** (wizard `ie.offstandard.refuse`, approvers, `requested` grants): a reason is required; `state = refused`, `refusal_reason`, `decided_by_id`, `decided_at`.<br>• **Send back** (`action_ie_reset`, approvers, `approved` or `refused` grants): `state = requested`; `decided_by_id`, `decided_at`, `refusal_reason` cleared; tracking records it.<br>• **Several workers at once:** the wizard creates one request per worker in one call (*Request*); approvers may use *Request and Approve*, which then approves them under the same checks. A refused grant refuses them all. |
| D4 | **The completeness date** (technical design §6.2). `ie.period.attendance_through` (Date): the last date with complete attendance, set by IE managers while the period is open. The close also checks that it has reached `date_to` (`_ie_close_checks`): *Attendance is not complete through the period's last day.* A change triggers the rebuild (D9).<br>• **Waiting requests** (step 1.1, spec §11.2): the close is also refused while a grant dated in the period is `requested`: *Grant requests dated in the period are waiting for approval: %(count)s.* |
| D5 | **Worker-days** (`ie.worker.day`, spec §7.1). One per worker and date, unique.<br>• **Paid minutes** (TD-60): one `_attendance_days(first, last)` call per worker and build. Final days (`date ≤ attendance_through`): (`normal_hours` + `overtime_hours`) × 60. Provisional days: `expected_hours` × 60. A date the method does not return: 0.<br>• **Grants:** `os_minutes` = Σ the day's approved grants; `os_line_ids` one line per code; `os_over_paid` = `os_minutes > paid_minutes`, the filter *Grants above paid minutes* (TC-TA-04).<br>• **NAM** = max(0, paid − OS).<br>• **Earned minutes:** `em_production` = Σ `ie_em_gross` of the worker's active credits with a method and `ie_date` = date; `em_gross` = `em_production` (`ie_quality` adds repairs); `qty` = Σ their `qty`; step 3: `em_net` = `em_gross` (`ie_quality` subtracts the day's deductions).<br>• **Bundle minutes** = Σ `ie_bundle_minutes` of the worker's active credits with `credit_date` = date (spec §7.3: they count on the credit date).<br>• **Idle minutes** = max(0, paid − OS − bundle minutes).<br>• **The line** (spec §7.2): the line with the most `em_gross` that day; on a day without credits, the line of the worker's credit nearest in date within the period, the earlier one on a tie.<br>• **Provisional** when `date > attendance_through`, or no completeness date is set. |
| D6 | **Bundle minutes** (TD-59, spec §9.2), on `mes.credit`: `ie_bundle_minutes`, `ie_group_key` (the ids of the credit's combined group), `ie_open` (no end yet).<br>• **Which credits:** the worker's active credits with `source = scan` whose start scan is the worker's own (`start_scan_id.employee_id = employee_id`), booked on their own date (`ie_date = credit_date`), in a period being rebuilt: an open period, or the period the close passes. Credits set by hand, credits moved to another worker (a move keeps the first scanner's times, `mes_capture/wizards/mes_credit_change.py`) and late credits get 0 and no group, and do not end another group. Credits without a method stay in the sequence: they end the group before them, and get 0.<br>• **Groups:** sorted by `date_start`, a credit joins the previous one's group when it is of the same bundle and starts within `ie.combined_gap_min` of the previous credit's start.<br>• **The end** of a group: the first of the earliest member `date_finish` and the next group's first `date_start` (spec §9.2, "to the first of"), so a finish scanned after the worker's next start never counts the overlap twice. Neither: `ie_open`, 0 minutes.<br>• **Minutes** = end − start, less the worker's calendar breaks inside: `employee._employee_attendance_intervals(start, end, lunch=True)` (TD-60), read once per worker and build for the whole window and intersected per group.<br>• **The cap:** `ie.bundle_cap` (read on the first day of the group's first credit's period) × Σ `ie_em_gross` of the group.<br>• **The split:** the capped minutes go to the members in proportion to `ie_em_gross`; a member without a SAM gets 0, and a group whose members have none gets 0.<br>• **Window:** recomputed by the rebuild for each worker over the credits booked in the periods being rebuilt, with the worker's first own scanned credit after them as the last group's next start. Every credit of the worker booked in those periods is written: 0, no group and not open when it is not in the sequence. |
| D7 | **Family lines** (`ie.worker.day.family`, spec §9.2): one per family with the day's earned minutes or bundle minutes: `em_gross`, `qty`, `bundle_minutes` and `nam_share` = the day's NAM × the family's share of the day's bundle minutes; when the day has no bundle minutes, × its share of the day's `em_gross`; when it has neither, 0. All families count in the total, skill-evaluated or not. |
| D8 | **The rebuild** (TD-76). `ie.worker.day._ie_rebuild(periods=None, isolate=False, commit=False)`, with elevated rights: the given periods, else every open period of the companies with a start date.<br>• **Workers:** those with active credits booked in the periods, or with worker-days in them.<br>• **One worker at a time** (2026-12-18): with `isolate=True`, each worker is rebuilt in its own savepoint; a failure (a serialization conflict with a sync or the enrichment job, which write the same credits) rolls back that worker only, is logged as a warning, and the next run redoes it. With `commit=True` the rebuild also commits after each worker and reports `ir.cron._notify_progress(done=…, remaining=…)` (`odoo/odoo/addons/base/models/ir_cron.py:734`); Odoo commits only between calls of a job (`:390-445`). Only the scheduled job passes both.<br>• **The close isolates nothing** (reviewer, 2026-12-18): a closed period has no next run, so a worker who fails during the close raises; the close rolls back and the period returns to open with the message (`ie_base`'s `_ie_run_close`). Tests never commit.<br>• **Per period and worker in scope:** bundle minutes first (D6), then every date of the period up to yesterday (company-local, `company._ie_today()` − 1): a date with paid minutes, a grant or a credit gets a day; its figures and lines are computed and written only where they differ from what is stored; a date with none has its day deleted.<br>• **Scope** (spec DEC-14): a worker is in scope for a period when they have an active credit with a method booked in it (`ie_quality` adds defects and repairs). Workers out of scope have their days in the period deleted.<br>• **Closed periods** are never rebuilt; a `closing` period only by its close. |
| D9 | **When it runs.**<br>• `ir_cron_ie_worker_days`: every day, at night, to start with; code `model._ie_rebuild(isolate=True, commit=True)`. It moves to every hour by editing the scheduled action, once the simulation shows the rebuild is quick enough.<br>• **Triggered at once** (`ir.cron._trigger`): when `attendance_through` changes, and by *Recompute Period* (`ie.period.action_ie_recompute`, IE managers, open periods).<br>• **The close** (`_ie_close_steps`, extended after `super()`): `_ie_rebuild(periods=self)` for the closing period, without isolation (D8).<br>• **Concurrency:** the rebuild and the enrichment job may write the same credit at once; one of them fails on the serialization error and its next run redoes the work. |
| D11 | **Metrics** (step 3; technical design §6.5, spec §7.3). **`em_net`** (reviewer, 2026-12-18): a stored Float on `ie.worker.day`, written by the rebuild as `em_gross`; `ie_quality` writes `em_gross` − the day's deductions, so M1's SQL never changes. Until then M1 equals `gross_on_nam` (TC-MET-01's 76.4% includes deductions and is checked in `ie_quality`). Ratio fields on `ie.worker.day` (M1, M3, M5, M7, M8, and `gross_on_nam`) and `ie_pace` on `mes.credit` (M6), stored per row with `aggregator="avg"`, so the pivot and grouped lists offer them (the web client lists only fields with an aggregator as measures, `odoo/addons/web/static/src/views/utils.js:94-99`; `pivot_model.js:1127-1130`). `_read_group_select` is overridden, as core does for an average price (`odoo/addons/purchase/report/purchase_report.py:157-165`), so a ratio's aggregate is `SUM(numerator) / NULLIF(SUM(denominator), 0) × 100`: a group's ratio is a ratio of sums, never an average of ratios, and a zero denominator leaves it empty. **On one row** a ratio with a zero denominator is stored as 0: a Float column holds no empty value (Odoo writes `0.0` for `False`). **M5 by code** is not a ratio field: its denominator, paid minutes, belongs to the whole day, so the lost-time screen shows minutes by code, and M5 stays a ratio of the day. **M4** (line efficiency) is `gross_on_nam` grouped by line. **M6's numerator** counts only credits with bundle minutes (2026-12-18): `SUM(CASE WHEN ie_bundle_minutes > 0 THEN ie_em_gross END) / NULLIF(SUM(ie_bundle_minutes), 0) × 100`, since credits set by hand, moved, late or not yet ended carry earned minutes without bundle minutes. `ie.worker.day._ie_metrics(domain)` reads the same aggregates through `_read_group`. |
| D12 | **The grant's worker-day and line** (step 3, 2026-12-18; spec §5.2 audit, function map 8.9). Grants carry the requester and approver but no line; the worker-day's code lines carry the line but not the people. `ie.offstandard.day_id` (written by the rebuild: the worker-day of the grant's worker and date) and `line_id` (stored related `day_id.line_id`), so the grant pivot shows code × requester or approver × line. The rebuild writes `day_id` with elevated rights under the context key (D3), which skips the open-period check and the lock, so the close can write it while its period is `closing`. |
| D13 | **Further earned minutes** (step 5, 2026-12-21; spec §7.1, §7.2, §9.2). Step 4's `_ie_day_extras` can add fields to a day and its family lines, but not earned minutes: a family's `em_gross` given there would replace the production figure, and the shares and the day's line are worked out from credits alone. A worker who only repairs would have families without a share of NAM, and days without a line.<br>• **A third key per date,** beside `vals` and `families`: `"earned": {(family id, line id): minutes}`.<br>• **What `_ie_rebuild_period` does with it,** before the shares and the lines:<br>&nbsp;&nbsp;– `em_gross` of the day = `em_production` + Σ earned; `em_production` stays the credits' alone;<br>&nbsp;&nbsp;– the family's `em_gross` = its credits' + its earned, so a day without bundle minutes shares its NAM by all earned minutes (D7);<br>&nbsp;&nbsp;– the line's earned minutes include them, so they count in the choice of the day's line, and a day with only such minutes has a line (D5).<br>• **What does not change:** `qty`, bundle minutes and idle minutes. On a day with bundle minutes the shares still follow bundle minutes, so a family with only further earned minutes gets a share of 0 (technical design TD-OPEN-16).<br>• **The order:** the extras are read before the day's line is chosen; `_ie_finish_day` still runs last, on the complete `em_gross`. |

## Folder structure

```
ie_time/
├── __init__.py, __manifest__.py
├── data/
│   ├── ie_offstandard_code_data.xml
│   └── ie_time_cron.xml                 (step 2)
├── models/
│   ├── __init__.py
│   ├── ie_offstandard.py
│   ├── ie_offstandard_code.py
│   ├── ie_period.py
│   ├── ie_worker_day.py                 (step 2)
│   └── mes_credit.py                    (step 2)
├── wizards/
│   ├── __init__.py
│   ├── ie_offstandard_grant.py
│   ├── ie_offstandard_grant_views.xml
│   ├── ie_offstandard_refuse.py         (step 1.1)
│   └── ie_offstandard_refuse_views.xml  (step 1.1)
├── security/
│   ├── ie_time_groups.xml               (step 1.1)
│   ├── ir.model.access.csv
│   └── ie_time_security.xml
├── views/
│   ├── ie_offstandard_views.xml
│   ├── ie_period_views.xml
│   ├── ie_worker_day_views.xml          (step 2)
│   ├── mes_credit_views.xml             (step 2)
│   ├── ie_report_views.xml              (step 3)
│   └── ie_time_menus.xml
├── tests/
│   ├── __init__.py
│   ├── common.py
│   ├── test_grants.py
│   ├── test_completeness.py
│   ├── test_bundle_minutes.py           (step 2)
│   ├── test_worker_days.py              (step 2)
│   └── test_metrics.py                  (step 3)
└── readme/
    ├── DESCRIPTION.md
    └── USAGE.md
```

## Manifest

| Key | Value |
|---|---|
| `name` | `IE Time` |
| `summary` | `Industrial engineering time: off-standard grants, bundle minutes, worker-days and metrics` |
| `version` | `18.0.1.0.0`; step 1.1 `18.0.1.1.0`; step 2 `18.0.2.0.0`; step 3 `18.0.3.0.0`; step 4 `18.0.4.0.0`; step 5 `18.0.5.0.0`; step 6 `18.0.6.0.0` |
| `author`, `website`, `license`, `category` | as `ie_base` |
| `depends` | `ie_base`, `hr_attendance_day` |
| `data` | `security/ie_time_groups.xml` (step 1.1: before the access file, which names the group), `security/ir.model.access.csv`, `security/ie_time_security.xml`, `data/ie_offstandard_code_data.xml`, `wizards/ie_offstandard_grant_views.xml`, `wizards/ie_offstandard_refuse_views.xml` (step 1.1), `views/ie_offstandard_views.xml`, `views/ie_period_views.xml`, `views/ie_time_menus.xml`. Step 2 adds `data/ie_time_cron.xml` after the code data, `views/ie_worker_day_views.xml` and `views/mes_credit_views.xml` before the menus; step 3 adds `views/ie_report_views.xml` before the menus |
| `installable` | `True` |

## Access

`security/ir.model.access.csv`:

| id | model | group | r | w | c | d |
|---|---|---|---|---|---|---|
| `access_ie_offstandard_code_user` | `model_ie_offstandard_code` | `ie_base.group_ie_user` | 1 | 0 | 0 | 0 |
| `access_ie_offstandard_code_manager` | `model_ie_offstandard_code` | `ie_base.group_ie_manager` | 1 | 1 | 1 | 1 |
| `access_ie_offstandard_user` | `model_ie_offstandard` | `ie_base.group_ie_user` | 1 | 0 | 0 | 0 |
| `access_ie_offstandard_leader` | `model_ie_offstandard` | `ie_base.group_ie_line_leader` | 1 | 1 | 1 | 1 |
| `access_ie_offstandard_grant_leader` | `model_ie_offstandard_grant` | `ie_base.group_ie_line_leader` | 1 | 1 | 1 | 1 |
| `access_ie_offstandard_refuse_approver` (step 1.1) | `model_ie_offstandard_refuse` | `group_ie_grant_approver` | 1 | 1 | 1 | 1 |
| `access_ie_worker_day_user` (step 2) | `model_ie_worker_day` | `ie_base.group_ie_user` | 1 | 0 | 0 | 0 |
| `access_ie_worker_day_os_user` (step 2) | `model_ie_worker_day_os` | `ie_base.group_ie_user` | 1 | 0 | 0 | 0 |
| `access_ie_worker_day_family_user` (step 2) | `model_ie_worker_day_family` | `ie_base.group_ie_user` | 1 | 0 | 0 | 0 |

`security/ie_time_groups.xml` (step 1.1): `group_ie_grant_approver`, *Grant Approver*, `category_id` `ie_base.module_category_industrial_engineering`, `implied_ids` `ie_base.group_ie_line_leader` (D1).

`security/ie_time_security.xml`: global company rules on `ie.offstandard` and (step 2) `ie.worker.day`.

## Models

### `ie.offstandard.code` — `models/ie_offstandard_code.py`

`_name = "ie.offstandard.code"`, `_description = "Off-Standard Code"`, `_order = "code"`, `_rec_names_search = ["code", "name"]`: `code` (Char, required, unique), `name` (Char, required, translate), `max_minutes` (Float, string *Cap per Worker-Day*, `digits=(16, 4)`, help *Most approved minutes of this code per worker and day. 0: no cap.*; step 1.1; SQL CHECK `max_minutes >= 0`), `active`. `_compute_display_name`: `"<code> <name>"`.

`data/ie_offstandard_code_data.xml` (`noupdate="1"`): `os_01` *Machine breakdown / mechanic wait*, `os_02` *Material wait*, `os_03` *Waiting for work*, `os_04` *Power or utility outage*, `os_06` *Company meeting / organised training*, `os_07` *Non-standard assignment*, `os_08` *Other approved*, `os_09` *Style changeover setup*, `os_10` *Off-site work*; codes `OS-01` … `OS-10`.

### `ie.offstandard` — `models/ie_offstandard.py`

`_name = "ie.offstandard"`, `_description = "Off-Standard Grant"`, `_inherit = ["mail.thread"]`, `_order = "date desc, id desc"`

| Field | Type | Attributes |
|---|---|---|
| `employee_id` | Many2one `hr.employee` | string *Worker*; required; `index=True`; `tracking=True` |
| `date` | Date | required; default the company's `_ie_today()`; `tracking=True` |
| `code_id` | Many2one `ie.offstandard.code` | required; `tracking=True` |
| `minutes` | Float | required; `digits=(16, 4)`; `tracking=True` |
| `note` | Text | |
| `state` | Selection | step 1.1: `[("requested", "Requested"), ("approved", "Approved"), ("refused", "Refused")]`; required; default `requested`; `readonly=True`; `index=True`; `tracking=True` |
| `decided_by_id` | Many2one `res.users` | step 1.1: string *Decided By*; `readonly=True`; `tracking=True` |
| `decided_at` | Datetime | step 1.1: string *Decided On*; `readonly=True` |
| `refusal_reason` | Text | step 1.1: `readonly=True`; `tracking=True` |
| `period_id` | Many2one `ie.period` | stored compute (depends `employee_id.company_id`, `date`): the worker's company's period of the date; `index=True` |
| `company_id` | Many2one `res.company` | `related="employee_id.company_id"`; `store=True`; `index=True` |

SQL constraint `minutes_positive`: `CHECK (minutes > 0)`. Step 1 had `limited` (*Leader Grant*); step 1.1 removes it.

Module constant `IE_GRANT_ACTION = "ie_grant_action"`: the context key the actions write under.

**`_ie_is_approver()`** — `@api.model`: `self.env.su` or the user has `ie_time.group_ie_grant_approver`.

**`create(vals_list)`**: with `mail_create_nolog`; `state` forced to `requested`; `super()`; then `_ie_check_open()`.

**`create(vals_list)`** drops the decision fields from the values. **`write(vals)`**: with elevated rights and the context key (`_ie_is_action_write()`), straight to `super()`; step 3 writes `day_id` that way. Otherwise: decision fields in `vals` raise *A grant's decision changes only through Approve, Refuse and Send Back.*; `_ie_check_open()` and `_ie_check_editable()` before; `super()`; then `_ie_check_open()` again when `employee_id` or `date` changed.

**`unlink()`**: `_ie_check_open()` and `_ie_check_editable()` first.

**`_ie_check_open()`**: for each grant, `ie.period` of the worker's company containing `date` must be `open`, and `date ≥ ie_start_date`: *Grants can only be dated in an open IE period (%(date)s).*

**`_ie_check_editable()`**: each grant must be `requested` (*Approved and refused grants cannot be changed or deleted; a grant approver can send one back.*) and, unless `_ie_is_approver()`, created by the user (*Only the requester or a grant approver can change this request.*).

**`_ie_paid_minutes(employee, date)`**: D3's paid minutes, from `employee._attendance_days(date, date)` and the period's `attendance_through`.

**`action_ie_approve()`**: refuses non-approvers (`AccessError`) and grants not `requested` (`UserError`); `_ie_check_open()`; for each (worker, date) of the batch, in id order, with elevated rights for the reads: `SELECT id FROM ie_offstandard WHERE employee_id = %s AND date = %s FOR UPDATE`, the day's `approved` grants' minutes in total and per code, `_ie_paid_minutes()`, then each grant of the batch checked and added as in D3; finally `_ie_write_decision()` writes `state`, `decided_by_id`, `decided_at`.

**`action_ie_reset()`**: approvers only; grants `approved` or `refused`; `_ie_check_open()`; writes `state = requested` and clears `decided_by_id`, `decided_at`, `refusal_reason` under the context key.

**`action_ie_refuse()`**: approvers only, `requested` grants; opens `ie.offstandard.refuse` with `default_grant_ids` = the grants. **`_ie_refuse(reason)`**: approvers only; `requested` grants; `_ie_check_open()`; writes `state = refused`, `refusal_reason` and the decision fields. **`_ie_write_decision(vals)`**: `self.sudo().with_context(ie_grant_action=True).write(vals)`.

### `ie.period` — `models/ie_period.py`

`_inherit = "ie.period"`

| Field | Type | Attributes |
|---|---|---|
| `attendance_through` | Date | string *Attendance Complete Through*; help *The last date whose attendance is complete. Days after it read the calendar's expected minutes.* |

**`write(vals)`**: refuses `attendance_through` on a period that is not open; step 2: a change triggers `ir_cron_ie_worker_days` (D9).

**`_ie_close_checks()`**: `super()`, plus *Attendance is not complete through the period's last day.* when `attendance_through` is empty or before `date_to`; step 1.1: plus *%(count)s grant requests dated in the period are waiting for approval.* when `ie.offstandard` (elevated rights) has `requested` grants with this `period_id`.

Step 2: **`write(vals)`** triggers the rebuild (`_ie_trigger_rebuild()`, `ir_cron_ie_worker_days._trigger()`) when `attendance_through` changes; **`action_ie_recompute()`**: `check_access("write")`, open periods only, the trigger, and a notification; **`_ie_close_steps()`**: `super()`, then `ie.worker.day._ie_rebuild(periods=self)` (D9).

## Wizards

### `ie.offstandard.grant` — `wizards/ie_offstandard_grant.py`

`_name = "ie.offstandard.grant"`, `_description = "Request Off-Standard Time"` (TransientModel): `employee_ids` (Many2many `hr.employee`, required), `date` (Date, required, default today local), `code_id` (required), `minutes` (Float, required), `note` (Text), `is_approver` (Boolean, non-stored compute: shows *Request and Approve*).

**`action_confirm()`** (*Request*): creates one `ie.offstandard` per worker with the same values, in one call; returns the grants' list action filtered on them. A refused grant raises and none is kept.

**`action_confirm_approve()`** (*Request and Approve*, step 1.1, approvers): `action_confirm()`'s grants, then `action_ie_approve()` on them; a refusal raises and none is kept.

### `ie.offstandard.refuse` — `wizards/ie_offstandard_refuse.py` (step 1.1)

`_name = "ie.offstandard.refuse"`, `_description = "Refuse Off-Standard Grants"` (TransientModel): `grant_ids` (Many2many `ie.offstandard`, required; set by `action_ie_refuse`), `reason` (Text, required).

**`action_confirm()`**: `grant_ids._ie_refuse(reason)`; closes the window.

## Step 2

### `mes.credit` — `models/mes_credit.py`

`_inherit = "mes.credit"`

| Field | Type | Attributes |
|---|---|---|
| `ie_bundle_minutes` | Float | string *Bundle Minutes*; `digits=(16, 4)`; `readonly=True` |
| `ie_group_key` | Char | `readonly=True`: the ids of the credit's combined group, comma-separated |
| `ie_open` | Boolean | string *No End Yet*; `readonly=True` |

**`_ie_bundle_minutes(employee, periods)`** — `@api.model`, D6; writes each of the worker's credits booked in the periods only where a value differs. **`_ie_timeline_domain(employee)`**: the worker's active credits with `source = scan` and their own start scan.

### `ie.worker.day` — `models/ie_worker_day.py`

`_name = "ie.worker.day"`, `_description = "Worker-Day"`, `_order = "date desc, employee_id"`, `_check_company_auto = True`

| Field | Type | Attributes |
|---|---|---|
| `employee_id` | Many2one `hr.employee` | string *Worker*; required; `index=True` |
| `date` | Date | required; `index=True` |
| `period_id` | Many2one `ie.period` | required; `index=True` |
| `company_id` | Many2one `res.company` | required; `index=True` |
| `line_id` | Many2one `mrp.workcenter` | D5 |
| `provisional` | Boolean | |
| `paid_minutes`, `os_minutes`, `nam`, `em_production`, `em_gross`, `qty`, `bundle_minutes`, `idle_minutes` | Float | `digits=(16, 4)`; D5 |
| `os_over_paid` | Boolean | string *Grants above Paid Minutes*; D5 |
| `os_line_ids` | One2many `ie.worker.day.os` | |
| `family_line_ids` | One2many `ie.worker.day.family` | |

SQL constraint `employee_date_unique`: `UNIQUE (employee_id, date)`.

**`ie.worker.day.os`**: `day_id` (required, `ondelete="cascade"`), `code_id`, `minutes`. **`ie.worker.day.family`**: `day_id` (required, cascade), `family_id`, `em_gross`, `qty`, `bundle_minutes`, `nam_share` (D7).

**`_ie_rebuild(periods=None, isolate=False, commit=False)`** — `@api.model`, D8. **`_ie_workers(periods)`**: D8's workers. **`_ie_rebuild_worker(employee, periods)`**: bundle minutes (D6), one `_attendance_days` call from the first period's start to yesterday, then `_ie_rebuild_period` per period. **`_ie_rebuild_period(employee, period, attendance, yesterday)`**: scope, then each date's figures (D5, D7); days without paid minutes, grants or credits deleted. **`_ie_write_day(day, vals, os_values, family_values)`**: creates the day, or writes only the fields that differ (floats compared to 4 decimals) and replaces its code or family lines only when they differ.

`data/ie_time_cron.xml` (`noupdate="1"`): `ir_cron_ie_worker_days`, *IE: rebuild worker-days*, `model_ie_worker_day`, `model._ie_rebuild(isolate=True, commit=True)`, every 1 day, `nextcall` 19:00 UTC (02:00 local), `base.user_root`.

## Step 3

**The grant's worker-day** (D12). On `ie.offstandard`: `day_id` (Many2one `ie.worker.day`, `readonly=True`, `ondelete="set null"`, `index=True`), `line_id` (Many2one `mrp.workcenter`, *Line*, `related="day_id.line_id"`, `store=True`). The rebuild writes `day_id` on the grants of each worker it rebuilds, where it differs. It writes it with elevated rights under the context key `ie_grant_action`, which skips the checks (D3).

**`em_net`** on `ie.worker.day`: Float, string *Earned (Net)*, `digits=(16, 4)`, `readonly=True`; written by `_ie_rebuild_period` as `em_gross` and compared like the other figures (`DAY_FLOATS`).

**The code lines' context** (the lost-time screen): on `ie.worker.day.os`, stored related fields `employee_id` (`day_id.employee_id`), `date` (`day_id.date`), `line_id` (`day_id.line_id`), `period_id` (`day_id.period_id`) and `company_id` (`day_id.company_id`), `index=True` on `date`; a global company rule like the worker-day's.

**Metrics** (D11). On `ie.worker.day`, stored Float fields (`digits=(16, 4)`, `aggregator="avg"`, computed from the row's figures), each the row's ratio of two figures as a percentage, 0 when the denominator is 0: `m1` (`em_net ÷ nam`), `gross_on_nam` (`em_gross ÷ nam`), `m3` (`em_gross ÷ paid_minutes`), `m5` (`os_minutes ÷ paid_minutes`), `m7` (`bundle_minutes ÷ nam`), `m8` (`idle_minutes ÷ paid_minutes`). On `mes.credit`, `ie_pace` (stored compute, `ie_em_gross ÷ ie_bundle_minutes` × 100, 0 without bundle minutes, `aggregator="avg"`). Its group aggregate counts `ie_em_gross` only where `ie_bundle_minutes > 0`; `mes.credit._read_group_select` is overridden for `ie_pace:avg` only. Module constant `IE_RATIOS = {field: (numerator, denominator)}`. **`_read_group_select(aggregate_spec, query)`**: for `<ratio>:avg` of a field in `IE_RATIOS`, `SQL("SUM(%s) / NULLIF(SUM(%s), 0) * 100")` over the two columns; else `super()`. **`_ie_metrics(domain)`**: `_read_group(domain, aggregates=["<ratio>:avg" …])` returned as a dict.

## Step 5

**`ie.worker.day._ie_day_extras(employee, period, first, last)`** returns, by date, up to three keys (D13):

| Key | Content |
|---|---|
| `vals` | `{field: value}`: further fields of the day (step 4) |
| `families` | `{family id: {field: value}}`: further fields of its family lines (step 4); never `em_gross` |
| `earned` | `{(family id, line id): minutes}`: earned minutes besides the credits'; both ids set |

**`_ie_rebuild_period`** reads the extras before the shares and the day's line, and adds `earned` to the day's, the family's and the line's earned minutes. A family or a date named only in `earned` gets its line or its day.

## Step 6: credits by kind (TD-82)

| # | Decision |
|---|---|
| D14 | **Worker-days by kind.** In `_ie_rebuild_period`, over the earned credits (`ie_date` in the range, a method):<br>• `em_production` and `qty`, the day's and the family's, count `kind = production` only;<br>• `em_repair` counts `kind = repair`;<br>• `em_gross` = both, so a repair credit enters the family's earned minutes, the shares of a day without bundle minutes and the day's line like any credit.<br>**Bundle time:** a repair credit with `source = scan` is in the worker's sequence (D6) like a production credit, by its `credit_date`, when that date lies in a period being rebuilt, whatever its booking date: a repair counts on the day QC passes it, but its time is spent on the day it was scanned.<br>**Standard minutes** (as built): a bundle group's cap and its split between credits use each credit's `qty × ie_sam`, not `ie_em_gross`. They are equal for production credits; a repair credit has its SAM from creation but earns only once passed, and a failed one never, so its time would otherwise vanish.<br>**`em_repair`** (`ie.worker.day` and `ie.worker.day.family`, *Repair EM*, `digits=(16, 4)`, read-only) moves here from `ie_quality`, in the float fields of both. Step 5's `earned` extras stay as an extension point. |

**Tests** (`tests/test_worker_days.py`), with repair credits made directly (`kind = repair`, a start and a finish scan time, `ie_em_gross` and `ie_date` set):

| Test | Asserts |
|---|---|
| `test_repair_credit_figures` | a production credit of 20 side seams (24.0) and a repair credit of 2 sleeve hems (1.8): `em_production` 24.0, `em_repair` 1.8, `em_gross` 25.8, `qty` 20; the hemming line's `em_gross` 1.8 and `qty` 0 |
| `test_repair_bundle_minutes` | a repair credit scanned 10:00–10:09 between two production bundles: 9 bundle minutes on it, in its family, and it ends the earlier bundle's group at 10:00 |
| `test_repair_booked_later` | a repair credit scanned on 5 November and booked on 6 November: its bundle minutes on the 5th, its earned minutes on the 6th |

## Views and menus

| File | Content |
|---|---|
| `views/ie_offstandard_views.xml` | Grants (step 1.1): list with header buttons *Approve*, *Refuse*, *Send Back* for approvers on the selected grants (date, worker, code, minutes, note, `state` as a badge, `create_uid` *Requested By*, `decided_by_id`, `decided_at` optional, `refusal_reason` optional); form with a header (the three buttons for approvers by state, statusbar `requested,approved`), fields read-only unless `requested`, `refusal_reason` shown when refused, chatter; search (worker, code, requested by, decided by, date; filters *Requested*, *Approved*, *Refused*; group by state, code, requested by, decided by, worker, date); pivot *Grant Audit* (minutes by code and requested by, with the *Approved* filter by default from the audit action; step 3 adds `line_id` to the list, search and pivot). Actions: `action_ie_offstandard` (all grants) and `action_ie_offstandard_requests` (domain `state = requested`). Codes: editable list for IE managers, with `max_minutes` |
| `wizards/ie_offstandard_grant_views.xml` | the wizard's form with *Request* and, for approvers, *Request and Approve*; action *Request for Several Workers* |
| `wizards/ie_offstandard_refuse_views.xml` (step 1.1) | the refusal form (reason); action bound to `ie.offstandard` for approvers |
| `views/ie_period_views.xml` | `attendance_through` on the period form and list; step 2: header button *Recompute Period* (`action_ie_recompute`, IE managers, open periods) |
| `views/ie_worker_day_views.xml` (step 2) | list (date, worker, line, provisional, paid, OS, NAM, EM_g, pieces, bundle, idle; step 3: M1, M3, M5, M7, M8), form with the code and family lines, search (worker, line, period, provisional, *Grants above paid minutes*; group by worker, line, date, period), pivot over the sums (step 3: and the ratios, `em_net` in the list and form) |
| `views/mes_credit_views.xml` (step 2) | `ie_bundle_minutes`, `ie_open` added to `ie_base`'s credit list and form; step 3: `ie_pace` |
| `views/ie_report_views.xml` (step 3) | **Lost time** (function map 8.3): `ie.worker.day.os` list and pivot (rows code, columns line, measure minutes; search by worker, line, code, period, date; group by code, line, worker, date), action *Lost Time*. **Idle time** (8.10): an action on `ie.worker.day` opening its pivot with rows line, columns date by week, measures idle minutes and M8. **Grant audit** (8.9): an action on `ie.offstandard` opening its pivot with the *Approved* filter, rows code, columns line. **Pace** (8.1): an IE pivot of `mes.credit` (rows family, measures `ie_pace`, `ie_em_gross`, `ie_bundle_minutes`), with a filter *With Bundle Minutes* (`ie_bundle_minutes > 0`) on by default, action *Pace* |
| `views/ie_time_menus.xml` | *Industrial Engineering → Time*: *Grant Requests* (approvers, step 1.1), *Off-Standard Grants*, *Request for Several Workers* (line leaders); step 2: *Worker-Days*. Step 3: *Industrial Engineering → Reporting* (`menu_ie_reporting`, IE users; later modules add theirs): *Lost Time*, *Idle Time*, *Grant Audit*, *Pace*. *Configuration → Off-Standard Codes* (IE managers) |

## Tests

All classes are `@tagged("post_install", "-at_install")`.

### `tests/common.py` — `IeTimeCommon(IeBaseCommon)`

On `ie_base`'s fixtures: a calendar *IE Time Calendar* in `Asia/Ho_Chi_Minh`, Monday to Saturday 08:00–12:00 and 13:00–17:00 with lunch 12:00–13:00 (480 paid minutes a day); contracts on it for workers A, B, X, Y and Z, from 2026-01-01, as `hr_attendance_day`'s tests build them (`addons/hr_attendance_day/tests/common.py:96-122`); users `ie_leader` and `ie_leader_2` (`group_ie_line_leader`), `approver` (`group_ie_grant_approver`) and `mrp_manager` (`group_ie_line_leader`, `mrp.group_mrp_manager`, not an approver) (step 1.1; step 1 had `prod_manager`). Helpers: `_grant(worker, date, minutes, code="OS-01", user=None, approve=True)` (requested as `user`, default `ie_leader`, then approved as `approver` unless `approve=False`); `_request(…)` (`_grant` with `approve=False`); `_attend(worker, day, start, end, approved=0)` (an attendance created as the import creates it, with `validated_overtime_hours`); `_rebuild(periods=None, isolate=False)` (enrichment, then `_ie_rebuild` of the given periods, else the test company's open periods, never the instance's own companies); `_day(worker, date)`. Step 2: methods *Side seam* 1.20, *Sleeve hem* 0.90 and *Bottom hem* 0.80 (the last two in a family *Hemming*) on new operations `op_side`, `op_hem_s`, `op_hem_b` of the style's BoM, beside `ie_base`'s placket (1.40) and shoulder join (0.60); helpers `_local(day, hour, minute, second)`, `_bundle(line=None)` (an MO and a bundle of 20), `_begin` (a start scan, returning the credit), `_finish`, `_full_day` (08:00–12:00 and 13:00–17:00), `_complete_through(day)`.

### Steps 1 and 1.1: `tests/test_grants.py`, `tests/test_completeness.py`

Step 1's `test_leader_limit`, `test_limit_on_write` and `test_leader_edits_manager_grant` are removed in step 1.1.

| Test | Asserts |
|---|---|
| `test_codes_seeded` | OS-01 to OS-04 and OS-06 to OS-10 exist; OS-05 does not. Caps are not asserted: the instance's codes may carry the IE's caps (step 2's first run met OS-03 at 120 from the UI check); the fixtures set every code's cap to 0 |
| `test_grant_records` | as `ie_leader`, requests of 25 (OS-01) and 20 (OS-03): code, minutes, note and `create_uid` stored; `state` `requested`, also when the values ask for `approved` |
| `test_approve` | TC-TA-01: `approver` approves both (provisional day, 480): `state` `approved`, `decided_by_id`, `decided_at` set |
| `test_requester_edits_request` | `ie_leader` changes the minutes of their request and deletes another; `ie_leader_2` changing or deleting `ie_leader`'s request raises `UserError`; `approver` changes it (positive control) |
| `test_approved_locked` | TC-TA-03: an approved grant: `ie_leader` writing its minutes or deleting it raises `UserError`, and so does `approver`; `action_ie_reset` as `approver` returns it to `requested` with the decision fields cleared; `ie_leader` then changes it |
| `test_refuse` | TC-TA-03: the refusal wizard as `approver` with a reason: `state` `refused`, `refusal_reason`, `decided_by_id`; deleting the refused grant raises `UserError` |
| `test_paid_minutes` | TC-TA-04: attendance 08:00–12:00 and 13:00–14:00 (300) with `attendance_through` on the date: approving 360 raises `UserError` naming 360 and 300; approving 300 works. With `attendance_through` before the date: 360 approved against the calendar's 480 |
| `test_code_cap` | TC-TA-08: OS-03 `max_minutes` 120: approving 150 raises; 120 approved; a second 30 of OS-03 raises; 60 of OS-01 approved |
| `test_batch_all_or_none` | three requests approved together, the third above OS-03's cap: `UserError`, and none is approved |
| `test_mrp_manager_not_approver` | `mrp_manager` approving raises `AccessError`; `approver` approving the same request works (positive control) |
| `test_closed_period` | TC-TA-07: September and October closed: a request dated 2026-10-30 raises `UserError`; moving a November request to October raises; sending back or deleting an October grant approved before the close raises |
| `test_before_start` | a request dated before the IE start date raises `UserError` |
| `test_several_workers` | the wizard's *Request* for A, B and X creates three `requested` grants; *Request and Approve* as `approver` approves them; with B's day already at 470 approved minutes and 20 asked, none is created |
| `test_access` | as `ie_user`, creating a grant raises `AccessError`; reading one works |
| `test_close_needs_attendance` (`test_completeness.py`) | closing September with `attendance_through` empty, then 2026-09-29, raises *not complete*; at 2026-09-30 it closes |
| `test_close_waits_for_requests` (`test_completeness.py`) | TC-TA-09: September with attendance complete and a request dated in it: the close raises naming 1 waiting request; after the refusal wizard it closes |
| `test_attendance_through_open_only` | setting `attendance_through` on a closed period raises `UserError` |

### Step 2: `tests/test_bundle_minutes.py`, `tests/test_worker_days.py`

| Test | Asserts |
|---|---|
| `test_start_and_finish` | TC-CAP-01 (bundles of 20 on a method of SAM 1.20): 101 = 25, 102 without its finish = 43, with a finish at 08:51 = 23; 103 `ie_open` with 0 |
| `test_combined` | TC-CAP-07: two operations of one bundle (SAM 0.90 and 0.80, 20 pieces) started within 2 minutes, next start 38 minutes after the first: one `ie_group_key`, 20.1 and 17.9 |
| `test_cap_and_lunch` | TC-CAP-08: (a) 16:50 with the next start 07:35 the next day: 72.0, on the start day; (b) 11:50 to 13:10 finished: 20 |
| `test_finish_after_next_start` | a bundle started 08:00, the next started 08:30, the first's finish scanned at 08:40: the first counts 30 minutes, not 40 |
| `test_by_hand_and_late` | a credit by hand, and a late credit, get no bundle minutes |
| `test_normal_day` | TC-TA-01: attendance 08:00–17:00 (480), grants 25 + 20: OS 45, NAM 435, `os_line_ids` by code |
| `test_downtime` | TC-TA-02: 480 on OS-04 requested and approved: NAM 0 |
| `test_grants_above_paid` | TC-TA-04: 360 approved on a provisional day, then attendance of 300 and `attendance_through` on the date: NAM 0, `os_over_paid` True |
| `test_requests_not_counted` | TC-TA-03: a `requested` and a `refused` grant leave `os_minutes` 0 and NAM 480; once approved, the grant counts |
| `test_paid_from_attendance` | TC-TA-05, with overtime approved by a manager (`attendance_overtime_validation = by_manager`): in 07:10, out 18:20, 60 minutes approved after both days' attendances exist (a new attendance makes Odoo recompute the worker's validated overtime awaiting approval, `odoo/addons/hr_attendance/models/hr_attendance.py:498-510`): 540; the same date with `attendance_through` before it: provisional, 480 |
| `test_idle` | TC-TA-06: 480 paid, 45 granted; nine groups from 08:00 to 16:15 on two bundles, three of them finished 15 minutes early: 390 bundle minutes, idle 45; the same scans without finishes (another worker): 435, idle 0 |
| `test_family_shares` | NAM 435 with placket 60 and hemming 40 bundle minutes: 261.0 and 174.0; a day whose only credits are started together and never ended (no bundle minutes) shares its NAM 480 by earned minutes, 28.0 and 18.0. A credit set by hand is dated today, after the last worker-day, so it cannot make that day |
| `test_scope` | a worker with attendance and no credit has no days; their first credit builds every date of the period up to yesterday with paid minutes |
| `test_line_of_day` | the line with most EM_g; a day of grants only takes the nearest credit's line, earlier on a tie |
| `test_rebuild_corrects` | after a rebuild: a credit moved to another worker, an attendance deleted, a credit on the next day (which ends the previous day's open bundle), and a later `attendance_through` are all reflected by the next rebuild: both workers' days, 0 paid minutes, the previous day's bundle and idle minutes, final paid minutes |
| `test_unchanged_not_written` | after a rebuild, `write_date` of the days and their lines is set to 2000-01-01 through SQL; a second rebuild with nothing changed leaves it, and the ids of days and lines are unchanged. (`write_date` alone cannot show a write in the same test transaction, since it is the transaction's time) |
| `test_closed_skipped` | a rebuild leaves the days of a closed period unchanged |
| `test_moved_credit` | a credit started by worker A and moved to worker B: B's credit gets 0 bundle minutes and no group, and does not end B's earlier group; A's earlier group now ends at A's next start |
| `test_stops_yesterday` | with credits and attendance today, the rebuild builds days up to yesterday and none for today |
| `test_worker_failure_isolated` | the rebuild of one worker raising (patched): with `isolate=True` the other worker's days are built and the failing worker has none; without it the error is raised |
| `test_completeness_triggers` | changing `attendance_through` adds a trigger for `ir_cron_ie_worker_days` |
| `test_close_builds` | September rebuilt while open (a bundle of 30 minutes), then attendance added and the period closed: the bundle minutes are unchanged by the close, and the day is final with 480 paid minutes |
| `test_close_failure_reopens` | a worker's rebuild patched to fail during the close: the period is open again with the error in `close_message` (D8) |

### Step 3: `tests/test_metrics.py`

The ratio tests build worker-days with the cases' figures directly (elevated rights) and set the credits' earned and bundle minutes directly: step 2's tests cover how the figures arise; these cover the formulas and their grouping.

| Test | Asserts |
|---|---|
| `test_day_metrics` | TC-MET-01's day (A 480, OS 45, NAM 435, EM_g 336, `em_net` 336, bundle minutes 390, idle 45): M1 77.2% (= gross until `ie_quality`; the case's 76.4% includes deductions), M3 70.0%, gross 77.2%, M5 9.4%, M7 89.7%, M8 9.4%; M3 = gross × (1 − M5); credits of 200 / 230 and 136 / 160 earned / bundle minutes: `ie_pace:avg` 86.2% |
| `test_no_finishes` | TC-MET-02's day (bundle minutes 435, idle 0): M7 100.0%, M8 0.0%, M1 77.2%; credits 336 / 435: pace 77.2% |
| `test_ratio_of_sums` | two days of one worker (EM 250 on NAM 480 and EM 450 on NAM 240): `_read_group` by worker with `m1:avg` gives 700 ÷ 720 = 97.2%, not the average of the two rows (119.8%); `_ie_metrics` returns the same |
| `test_zero_denominator` | a day of NAM 0: its own `m1` is 0; `_read_group` over that day alone gives an empty `m1:avg` |
| `test_pace_timed_only` | a worker's credits of 24 / 30 (timed) and 28 / 0 (no bundle minutes): `ie_pace:avg` is 80.0%, not 173.3% |
| `test_grant_line` | after a rebuild a grant of a worker whose credits are on `line_2` carries its worker-day and `line_2`, and the day's `em_net` equals its `em_gross`; a September grant gets its day through the close |
| `test_lost_time_lines` | after a rebuild the day's code lines carry the day's worker, date and line |

### Step 5: `tests/test_worker_days.py`

`ie_time` itself returns no extras: the tests patch `_ie_day_extras` on the registry class to give a worker's day further earned minutes.

| Test | Asserts |
|---|---|
| `test_earned_extras_shares` | the day of `test_family_shares` without bundle minutes (28.0 and 18.0 on `line_1`, NAM 480) with 54.0 more in a third family on `line_2`: `em_production` 46.0, `em_gross` 100.0; shares 134.4, 86.4 and 259.2; the day's line is `line_2`; `qty` unchanged |
| `test_earned_extras_bundle_minutes` | a day with bundle minutes in one family and further earned minutes in another: the first keeps the whole NAM, the second has its `em_gross` and a share of 0; further minutes in the first family add to its credits' (28.0 + 2.0); bundle and idle minutes unchanged |
| `test_earned_extras_only` | a day with no credit and only further earned minutes: its line is theirs, its family has the whole NAM, `em_production` 0 |

## Readme

| File | Content |
|---|---|
| `readme/DESCRIPTION.md` | Off-standard time as grants of minutes, requested by line leaders and approved by grant approvers within the worker's paid minutes and each code's cap; bundle minutes from start and finish scans; worker-days with paid minutes from attendance, grants, available and earned minutes, idle time and each family's share of the day; metrics as ratios of sums |
| `readme/USAGE.md` | Give line leaders *Industrial Engineering: Line Leader*, and the production managers who decide grants *Industrial Engineering: Grant Approver*. Leaders request grants under *Industrial Engineering → Time*; approvers approve or refuse them under *Grant Requests*. Set caps on the codes that need one. A period closes only once no request in it is waiting. After each attendance import, set the period's *Attendance Complete Through*. Set it to the period's last day when payroll closes attendance, and close the IE period only after that: attendance corrected after the IE close never reaches the closed period. A period closes only when attendance is complete through its last day |

# ie_quality

Industrial engineering quality, part 5 of the IE-MES suite:
- attributions: QC attributes the pieces of a failed inspection line to bundle operations, by coupon;
- the deduction, against the worker who currently holds the credit, on the day the inspection's result became final;
- repairs: a passed repair credits the repairer, a failed one counts against them;
- the outcome of every attributed defect: repaired, or closed with a usage decision;
- the deductions and repair credits on worker-days, so net earned minutes and M1 include them;
- defects by operation for QC, without workers.

Design: `docs/IE-MES/IE_Technical_Design_v1.0.md` §7 (TD-78, TD-79, TD-80, TD-81, TD-24, TD-25, TD-26); business rules:
`docs/IE-MES/IE_Business_Logic_Spec_v1.1.md` §6, §7.1 (DEC-42, DEC-43, DEC-44, DEC-05, DEC-14); expected results:
`docs/IE-MES/IE_Acceptance_Test_Cases_v1.1.md` (TC-EM-01 to 06, 09, 10, TC-MET-01's M1).

## Steps

| # | Scope | Status | Result |
|---|---|---|---|
| 0 | **In `ie_time`, its step 4:** extension points in the worker-day rebuild, with no change of behaviour (D1). `ie_time`'s 47 tests pass unchanged | done | 2026-12-21, `-u mes_capture` with tests: `exit=0`, 179 post-tests, as before |
| 1 | Attributions on inspections: entry by coupon, the bundles offered, the inspection's lock, the checks at confirmation, booking, the bundle limit, reset and cancel refused in a closed period, the detection point, access, the central list. The refresh of the derived fields. Worker-days: `dd`, `defective_qty`, `em_net`, family lines, scope and workers. Tests (18) | done | 2026-12-21. First run: 17 of 18; `test_bundle_limit` failed on `assertRaisesRegex`, which does not roll back (`assertRefused` since). Then `exit=0`, 18 post-tests; `-u mes_capture,qms_quality_control`: `exit=0`, 300 post-tests. UI checked by Peter as administrator (QC-000598 on WH/MO/01784): 2 Back Pocket pieces deducted 2.60 from the credit's holder; an uncredited operation and a *material* defect: no worker, 0. Entry as a QC user and the correction after a cancel are covered by the tests only |
| 2 | Repairs, on `ie_time` step 5 (`docs/modules/ie_time.md` D13): recorded by line leaders or QC, decided by QC (pass, fail, partly passed), returned to pending while the period is open; the repair credit; the inspection held while it has repairs; the pieces still to repair, with the screens for them. Worker-days: `em_repair`, in `em_gross`, the family lines and the day's line. Tests (18) | done | 2026-12-21, `-u ie_quality` with tests: 36 post-tests; `-u mes_capture,qms_quality_control`: 321 post-tests; both `exit=0`, no failures. UI checked by Peter (QC-000598): a repair of 2 pieces partly passed, 1 credited 1.30 and 1 failed and open again, the result returned to pending and set again, the inspection's cancel refused. Two findings, step 2.1: defects that nobody will repair never leave *To Repair*, and QC has to leave the inspection to record repairs |
| 2.1 | The outcome of every defect: a status, *Close Without Repair* with a usage decision, one list *Defect Follow-up* in place of *To Repair* (D14). QC works in the inspection: status and buttons on each defect, a *Repairs* page, *Record and Pass* (D15). Repair results before the inspection's approval, counted from the approval day (D10). The coupon fix (D3). Tests (8 new, 3 changed) | done | 2026-12-22, `-u ie_quality` with tests: 44 post-tests; `-u mes_capture,qms_quality_control`: 329 post-tests; both `exit=0`, no failures. UI checked by Peter: statuses, *Record and Pass*, *Close Without Repair* and *Reopen*, the coupon corrected by hand, a result before the approval left uncounted, *Defect Follow-up*, a line leader's buttons. The nightly rebuild of 2026-12-22 02:00 ran before the upgrade and failed on the missing columns; the next run redoes it |
| 4 | **Repairs as repair credits** (TD-82, D16): the clearance and decision hooks answered; `ie.repair` becomes the allocation of a repair credit to defects; *Record Repair* credits by hand; the credit's earned minutes and booking from its lines; the worker-day repair figures move to `ie_time` step 6; existing repairs removed by a migration. `18.0.4.0.0`, on `mes_capture` step 2.2 and `ie_time` step 6. Tests (`test_repairs.py` rewritten, 21; `test_outcomes.py` adapted) | done | 2026-12-22. First `-u mes_capture` with tests: 246 post-tests, 3 failures, all in `ie_quality`'s repair-credit refresh (fixed: it skips credits without lines, and the rebuild also refreshes the repair credits of its periods' defects). Then `-u ie_time`: `exit=0`, 101 post-tests; `-u qms_quality_control`: `exit=0`, 154 post-tests. The migration deleted the four test repairs |
| 3 | Defects by operation for QC (D13): pivot and graph on *Defect Follow-up*. Replaces the quality figures first planned here (spec DEC-44, TD-81): QC's analysis is QMS's, the line comes through `qms_quality_report_mes`, the worker and family defect rate goes to `ie_skill`. `18.0.3.0.0`. Tests (1) | done | 2026-12-22, `-u ie_quality` with tests: `exit=0`, 45 post-tests. UI checked by Peter: the follow-up's pivot and graph by code and operation as a QC user, without workers or deductions. **`ie_quality` complete** |
| 5 | **Passed pieces and kind on credits** (Peter, 2026-12-23, from the check of QC-001020: a repair credit of 2 pieces with 1 passed read as 2 credited): D24. `18.0.5.0.0`. Tests (1) | done | 2026-12-23, `-u ie_quality` with tests: `exit=0`, 49 post-tests. UI checked by Peter |

## Points decided (Peter, 2026-12-21)

| # | Point | Decision |
|---|---|---|
| P1 | **Re-inspections.** `qms_quality_control` marks an inspection of reworked pieces *Re-inspection* (`qms_reinspection`). Its pieces were deducted when first found, and a failed repair is counted on the repair (spec §6.5) | No attributions on a re-inspection (D4). Its outcome belongs on the repair (step 2) |
| P2 | **One piece, two defects.** QMS counts a garment with two defects as two lines of quantity 1 (`addons/qms_quality_control/models/qc_inspection_line.py:32-45`). If both come from one operation and both are attributed, the worker is deducted twice for one piece | A QC instruction, not a check: attribute each defective piece once per operation. The system cannot tell the pieces apart |
| P3 | **Who repairs.** The worker who made the defect, or someone else | Either. The repairer is always entered, by badge or by name, and never filled in with the credit's holder: a wrong name would go unnoticed (D9) |
| P4 | **The result.** No re-inspection record is needed in QMS | QC sets it on the repair itself (D10) |
| P5 | **Some pieces pass, some do not** | QC enters the passed pieces; the rest become a failed repair and can be repaired again (D10) |
| P6 | **Defects without an operation** | No repair can be recorded: there is no SAM to credit. With an operation named, a repair can be recorded whatever the cause. QC names the operation when the repair means redoing it (D9) |
| P7 | **A repaired piece found defective again** | A QC instruction, not a check. The same defect: the repair failed, so QC returns it to pending and fails it, with no second attribution; once its month is closed, its result stands. A defect overlooked before: a new finding, attributed as any other |
| P8 | **Pieces nobody will repair** (scrapped, downgraded, accepted as they are) | QC closes the defect with a usage decision from the nonconformity's dispositions. Offered: *Accept*, *Scrap*, *Return to Supplier*, and *Downgrade to Seconds*, which is added; not *Accept after Rework* or *Re-inspect*, which the repair covers (D14) |
| P9 | **What a decision changes** | No IE figure and no stock. The deduction stays, also when the piece is accepted; a defect recorded by mistake is corrected on the inspection. A nonconformity stays for serious or repeated problems |
| P10 | **A repair's result before the supervisor's approval** | Allowed once the inspection is confirmed; it counts from the approval day (D10, amends TD-79) |

## Technical design decisions this module rests on

| TD | Subject | State |
|---|---|---|
| TD-78 | Attributions on QC's inspection lines, derived worker, touched lock | Agreed 2026-12-18. D2 to D7 |
| TD-24 | The deduction at the credited SAM | Kept, against the credit's current holder. D7 |
| TD-25 | Repair credit on pass | Kept. D12 |
| TD-26 | QC users record defects and repairs | Kept. D2, D9, D10 |
| TD-79 | Repairs: when, by whom, their date, corrections, the inspection held, the figures | Agreed 2026-12-21; results before the approval the same day. D9 to D12 |
| TD-80 | The outcome of every defect, with a usage decision | Agreed 2026-12-21. D14 |

## Divergences from the design

Found in the code on 2026-12-21; technical design §7 was brought in line the same day:
- **Attributions sit on the inspection, each naming its line** (D3). The inspection's lines are an editable list inside its form (`oca/manufacture/quality_control_oca/views/qc_inspection_view.xml`), and a list row cannot hold a second list. `inspection_id` is therefore a real field, not a related one.
- **The line limit is checked at confirmation,** not on each save (D4). QC enters the failed quantity and its attributions in one form save, and the order in which the two lists are written is not fixed, so a check on save could refuse correct entries. Nothing is booked before confirmation either way. The bundle limit is checked on save and again at confirmation.
- **Backorders** (D3). A bundle moves to the backorder MO when its MO is done (TD-63), so an MO's inspection offers the bundles of the MO and of its backorders.
- **Resetting starts with a cancel.** On screen, *Draft* shows only on a cancelled inspection, so a correction runs *Cancel*, *Draft*, *Mark todo*, *Confirm*, *Approve*. The refusal in a closed period guards every change of state (D5).
- **The result date is stamped, not typed** (step 2, D10). The design had QC enter it, in an open period. Like an inspection's `date_done`, it is the day QC sets the result, so it never falls in a closed period.
- **The attribution's state** (steps 2 and 2.1, D14). The design had `open` / `closed`; step 2 dropped it, since scrapped or downgraded pieces would have stayed open for ever. With a usage decision to close them, step 2.1 brings a status back, with four values.
- **QC users read bundles, operations and lines** (D2). The Quality Control group implies no other group and reads none of them today.

## Decisions

| # | Decision |
|---|---|
| D1 | **Extension points in `ie_time`** (its step 4, `18.0.4.0.0`), no change of behaviour:<br>• `_ie_prepare(periods)`: called by `_ie_rebuild` once per company, before its workers are listed; empty in `ie_time`. With `isolate`, it runs in its own savepoint and a failure is logged; without, it raises. With `commit`, it is committed before the workers.<br>• `_ie_workers(periods)`: stays the place to add workers.<br>• `_ie_in_scope(employee, period)`: today's rule, a credit with a method booked in the period.<br>• `_ie_day_extras(employee, period, first, last)`: `{date: {"vals": {field: value}, "families": {family id: {field: value}}}}`; empty in `ie_time`. Its dates join the day's dates, its families the day's families.<br>• Step 2 needs `ie_time`'s step 5: further earned minutes in the same extras (`ie_time` D13).<br>• `_ie_finish_day(vals)`: adjusts each day's complete values, extras included, before they are written; no-op in `ie_time`.<br>• `_ie_day_float_fields()` and `_ie_family_float_fields()`: the figures of a day (`DAY_FLOATS`) and of a family line (`FAMILY_FLOATS`), 0 when a rebuild gives none, so a figure that disappears is reset, and compared to 4 decimals before writing. |
| D2 | **Access** (TD-26, TD-78).<br>• `ie.defect.attribution`: QC user (`quality_control_oca.group_quality_control_user`) read, write, create, unlink, within the inspection's lock (D5); IE user read, and through it line leaders, engineers and IE managers.<br>• Read for QC users on `mes.bundle`, `mrp.routing.workcenter` and `mrp.workcenter`; read for IE users on `qc.inspection` and `qc.inspection.line`, for the central list.<br>• A global company rule on the attributions.<br>• `qms.disposition` (step 2.1): read for QC users and IE users; today only the management-system groups read it (`addons/qms_nonconformity/security/ir.model.access.csv:4-6`). `ie.defect.close`: QC user.<br>• `ie.repair` (step 2): QC user and line leader read, write, create, unlink, narrowed by D9 and D10; IE user read. `ie.repair.partial`: QC user. A global company rule on the repairs.<br>• QC sees what it enters. On repairs, the SAM and the earned minutes are shown to IE only. The derived fields, the credit and the period are shown to IE only. |
| D3 | **Entry.** On the inspection form, a page *Defect Attributions*: an editable list of `ie_attribution_ids`.<br>• **The defect:** `inspection_line_id`, one of the inspection's lines.<br>• **The coupon:** `coupon` is not stored. A scan or typing fills `bundle_id` and `operation_id` through `mes.bundle._mes_parse_coupon`; `create` and `write` parse it too, so entry does not depend on the form. **Step 2.1:** the form empties the coupon once it is read, and in `create` and `write` a bundle or an operation given together with a coupon stands: a coupon used to overwrite what QC corrected by hand after the scan. Unknown coupon: *Unknown coupon %(code)s.*<br>• **Bundles offered** (`_ie_bundle_domain()` on the inspection): with a `production_id`, the bundles of that MO and its backorders (`procurement_group_id.mrp_production_ids`); else with a `product_id`, the bundles of that variant; else the bundles of the inspection's company. Always the inspection's company, and cancelled bundles included, since their credits stay (TD-OPEN-14). The form reads it from `bundle_domain`, and the operations from `operation_domain`, each a computed `Binary`, as core does for tax tags (`odoo/addons/account/models/account_tax.py:4621`). `create` and `write` refuse a bundle outside it: *Bundle %(bundle)s does not belong to what this inspection checks.*<br>• **The operation:** one of the bundle's operations; required when the responsibility is *operator*. |
| D4 | **Checks at confirmation** (`_ie_check_attributions()`, called by `action_confirm` before `super()`):<br>• each attribution's line failed: *%(line)s passed: only failed lines carry attributions.*;<br>• a line's attributions total at most its `qms_qty_failed` (spec §6.4): *%(line)s: %(total)s pieces attributed, %(failed)s failed.*;<br>• the bundle limit again (D6), since a cancelled inspection returned to draft counts anew;<br>• `ie_detection_point` is set when there are attributions;<br>• no attributions on a re-inspection (P1).<br>An inspection with attributions therefore always ends as *failed*. |
| D5 | **The inspection's lock.**<br>• **Attributions** can be created, changed and deleted while the inspection is `plan`, `draft` or `ready`: *The inspection is confirmed: cancel it and return it to draft to correct its attributions.* The rebuild writes the derived fields with elevated rights under the context key `ie_attribution_refresh`, which a client cannot use on its own, as for grants (`ie_time` D3).<br>• **Any write of `state`** on an inspection with attributions booked in a `closing` or `closed` period is refused: *This inspection's defects are booked in closed IE period %(period)s.* It covers `action_cancel`, `action_draft` and a repeated `action_approve`, which would set a new `date_done`.<br>• **Deleting an inspection line** that has attributions follows the same lock: the database cascade would otherwise bypass it. *Set test* replaces the lines in `draft` and takes their attributions with them. |
| D6 | **The bundle limit** (spec §6.4). For each bundle and operation, an empty operation counting as one, Σ `qty` over the inspections that are not cancelled ≤ the bundle's quantity: *%(operation)s of bundle %(bundle)s would have %(total)s defective pieces; the bundle has %(qty)s.* Checked on create, on a write of `qty`, `bundle_id` or `operation_id`, and at confirmation. Before the check, the bundles' rows are touched, in id order: `UPDATE mes_bundle SET id = id WHERE id IN …` (TD-78). |
| D7 | **Booking and derived fields.**<br>• **Booking,** in `qc.inspection.write` after `super()`: when `state` becomes `success` or `failed`, `ie_date` and `ie_period_id` = `ie.period._ie_booking` of the local date of `date_done`; in any other state both are cleared, and the derived fields with them. `qc.inspection.date` is the plan date and is not used.<br>• **Derived,** by `_ie_refresh(periods)` for the attributions booked in the periods, written only where they differ: `credit_id` = the active credit of the bundle operation; `employee_id` = its worker when the responsibility is *operator*; `family_id` = the credit's, else the operation's method's; `sam` = the credit's `ie_sam` when it has a method, else the method's SAM on `ie_date`, else 0; `k_def` = `ie.k_def` on `ie_date`; `dd` = `qty × sam × k_def` when `employee_id` is set, else 0.<br>• `_ie_prepare` calls it (D1), so a moved credit moves its deduction in the same run, and the close freezes both. |
| D8 | **Worker-days, step 1** (spec §7.1). `dd` and `defective_qty`: the worker's attributions by `ie_date`. `em_net` = `em_gross` − `dd`, which can be negative. Family lines: `dd`, `defective_qty`. Workers with an attribution in the period are in its workers and in scope (DEC-14). Worker-days stop at yesterday (`ie_time` D8), so a deduction approved today shows tomorrow. |
| D9 | **Recording a repair** (step 2; spec §6.5, TD-79). `ie.repair` on an attribution: repairer, pieces, note; always created *pending*, whatever the values say.<br>• **By** line leaders and QC users. While pending, its recorder and QC users may change or delete it; anyone else: *Only the person who recorded this repair or a QC user can change it.*<br>• **Not on a closed defect** (step 2.1, D14).<br>• **When:** once the inspection is confirmed (`waiting`, `success`, `failed`), since its attributions are fixed from then on: *Confirm the inspection before recording repairs.*<br>• **Operation needed** (P6): the button is not offered without one; the server refuses it too: *This defect names no operation, so there is no repair to credit.* The responsibility does not matter.<br>• **Quantity:** an attribution's pending and passed repairs ≤ its `qty`: *%(repaired)s pieces would be under repair or repaired; the defect has %(qty)s.* Checked on create, on a write of `qty` or `attribution_id`, and when a failed repair returns to pending.<br>• **The repairer** (P3): required, of the attribution's company, no default. `badge` is not stored: a scan fills `employee_id`, in the form (which then empties the badge) and in `create` and `write`. A worker given together with a badge stands. The badge is `hr.employee.barcode`, which only HR users read (`odoo/addons/hr/models/hr_employee.py:145`), so it is looked up with elevated rights, by badge and company, as a scan's is (`addons/mes_capture/models/mes_scan.py:232`): *Unknown badge %(badge)s.*<br>• **Concurrency:** the attributions' rows are touched before each check, as the bundles' are in D6. |
| D10 | **The result** (step 2; P4, P5). Set by QC users only (`AccessError` otherwise), on pending repairs. Until step 2.1 only once the inspection's result was final; since then also while it waits for approval (P10).<br>• **Pass** and **Fail** (`action_ie_pass`, `action_ie_fail`): all the pieces of one or many repairs; one refusal refuses all.<br>• **Partly passed** (wizard `ie.repair.partial`, one repair): QC enters the passed pieces, more than 0 and fewer than the repair's. The repair keeps them and passes; the rest become a new repair of the same worker, failed.<br>• **Stamped:** `decided_by_id`, `decided_at` = now; `ie_date`, `ie_period_id` = `ie.period._ie_booking`, for a pass and for a fail, of the later of two local dates: `decided_at` and the inspection's `date_done`. While the inspection waits for approval, a decided repair is not booked and counts nothing; `_ie_book_attributions` books it with its defect when the result becomes final (step 2.1). So a repair is never booked before its defect. The current month is never closing or closed, so the booking is the later day itself.<br>• **Locked** once decided: *A repair with a result cannot be changed or deleted; QC can return it to pending.* The decision fields are written only by the actions, with elevated rights under the context key `ie_repair_action`, as for grants (`ie_time` D3): *A repair's result changes only through Pass, Fail and Return to Pending.*<br>• **Return to pending** (`action_ie_reset`, QC users): clears the result, the decision and the booking. Refused when it is booked in a `closing` or `closed` period: *This repair is booked in closed IE period %(period)s.* |
| D11 | **The attribution and its inspection** (step 2).<br>• `repaired_qty` = Σ passed pieces; `failures` = the number of failed repairs; `to_repair_qty` = `qty` − pending − passed pieces, 0 without an operation (step 2.1: `open_qty`, `closed_qty` and `status`, D14). Stored computes: they write past the attribution's lock, which guards `write` only.<br>• **The inspection is held** while one of its attributions has a repair, whatever its result: its state changes only from `waiting` to a final one. Any other change, a repeated approval included, is refused: *This inspection has repairs: delete them before correcting it.* A decided repair first returns to pending. The attributions' rows are touched before the check, so a repair recorded at the same time is not missed.<br>• `ie.repair.attribution_id` is `ondelete="restrict"`. |
| D12 | **The repair credit and worker-days** (step 2; spec §6.5, §7.1).<br>• `sam` and `family_id` are the attribution's, stored related; `em` = `qty × sam` when passed, else 0, a stored compute. They follow the attribution's own refresh (D7), so repairs need none. An attribution's period never comes after its repair's, and periods close in order, so a closed period's repairs never change.<br>• **No factor:** `k_def` does not enter `em`. At `ie.k_def` = 1.0 a worker who repairs their own defect nets to zero.<br>• **An operation without a method** has SAM 0: the repair earns 0 until the IE sets one, while the period is open.<br>• **Worker-days:** `em_repair` on the day and on its family line, by `ie_date`. The same minutes go to `ie_time` as further earned minutes, with the attribution's family and its bundle's line (`ie_time` D13), so they count in `em_gross`, in the shares of a day without bundle minutes and in the day's line. `em_net` = `em_gross` − `dd`, as before.<br>• **Workers and scope:** a passed repair with a family, booked in the period, puts its repairer in the period's workers and in scope, as a credit with a method does (DEC-14). A failed one does not.<br>• **Pieces:** repaired pieces are not in `qty`, so repairing does not lower a defect rate (D13).<br>• **Bundle minutes:** none (spec §9.2). On a day with bundle minutes in other families, the repaired family has earned minutes and no share of NAM (technical design TD-OPEN-16).<br>• **The close** does not wait for pending repairs (DEC-33): they are booked when QC sets their result. |
| D13 | **Defects by operation for QC** (step 3; spec §6.6, DEC-44, TD-81). On the *Defect Follow-up* action: a pivot (rows defect code, columns operation; measures pieces, open pieces) and a graph (bar, pieces by operation, descending), beside the list. No worker and no deduction in either: QC does not see them (D2). The action binds its three views through `view_ids` (list, pivot, graph, each at priority 20), so the central list's pivot, which shows deductions, is not used. The action's domain and its *Not Finished* default stay; the analysis is read with that filter removed. Nothing is stored or computed for it. **Not in this module** (TD-81): no defect rate field and no line rate; the worker and family defect rate is `ie_skill`'s, from the family lines' `defective_qty` and `qty`; QC's analysis by line takes the bundles' line through `qms_quality_report_mes`. |
| D14 | **The outcome of a defect** (step 2.1; P8, P9; spec §6.7, TD-80).<br>• **The usage decision:** `disposition_id`, a `qms.disposition` (`addons/qms_nonconformity/models/qms_disposition.py`), with who set it and when. It covers all the pieces that were not repaired; one decision per defect.<br>• **Close Without Repair** (`action_ie_close`, wizard `ie.defect.close`; QC users, one or many defects, all or none): the inspection confirmed: *Confirm the inspection before closing its defects.*; pieces open; no repair pending: *Set the result of the pending repairs first.* Nothing open: *These defects have no open pieces.*<br>• **Reopen** (`action_ie_reopen`, QC users): clears the decision.<br>• **While a decision stands,** no repair is recorded on the defect and none returns to pending: *This defect is closed: reopen it first.*<br>• **Decisions offered:** every active disposition except the codes `accept_rework` and `reinspect`, so one a site adds is offered too; the server refuses those two as well: *Choose a decision that ends the defect.* `qms.disposition` tells logic to branch on `code`.<br>• ***Downgrade to Seconds*,** code `downgrade`: created at install and upgrade by `_ie_ensure_downgrade()` only when no disposition has that code, archived ones included, so it cannot stop an install. Nonconformities can choose it too, since the list is shared.<br>• **No figure depends on it** (P9), so it can be set, changed and removed in any period, and it does not hold the inspection. When the inspection leaves its confirmed states, its defects' decisions are cleared: they are entered anew.<br>• **`open_qty`,** in place of `to_repair_qty`: `qty` − pending − passed pieces, 0 once there is a decision; also for a defect without an operation. **`closed_qty`:** `qty` − passed pieces when there is a decision, else 0.<br>• **`status`,** stored, the first that holds: `open` (open pieces), `repair` (a repair pending), `closed` (a decision), `repaired`.<br>• **The list:** *Defect Follow-up* replaces *To Repair*: every attribution of a confirmed inspection, with or without an operation, opening on what is not finished (`open`, `repair`). It shows the responsibility and no worker. *Defects*, with workers and deductions, stays IE's. |
| D15 | **Working in the inspection** (step 2.1).<br>• **Each defect** on the page *Defect Attributions* shows its status, open pieces and decision once the inspection is confirmed, with *Record Repair* (an operation, open pieces), *Close Without Repair* (open pieces; QC users) and *Reopen* (a decision; QC users).<br>• **The page *Repairs*,** shown when there are any: `ie_repair_ids`, read-only, with *Pass*, *Fail*, *Partly Passed* and *Return to Pending* on each row for QC users.<br>• **Record and Pass:** in the *Record Repair* dialog, for QC users, saves the repair and passes it (`action_ie_pass`). *Record* leaves it pending.<br>• The lists *Defect Follow-up* and *Repairs* stay: line leaders do not open inspections, and a coupon in hand is found there. |

## Folder structure

```
ie_quality/
├── __init__.py, __manifest__.py
├── models/
│   ├── __init__.py
│   ├── ie_defect_attribution.py
│   ├── ie_repair.py                     (step 2)
│   ├── ie_worker_day.py
│   ├── qc_inspection.py
│   └── qms_disposition.py               (step 2.1)
├── data/
│   └── ie_quality_data.xml              (step 2.1)
├── wizards/                             (step 2)
│   ├── __init__.py
│   ├── ie_defect_close.py               (step 2.1)
│   ├── ie_defect_close_views.xml        (step 2.1)
│   ├── ie_repair_partial.py
│   └── ie_repair_partial_views.xml
├── security/
│   ├── ir.model.access.csv
│   └── ie_quality_security.xml
├── views/
│   ├── ie_defect_attribution_views.xml
│   ├── ie_repair_views.xml              (step 2)
│   ├── ie_worker_day_views.xml
│   ├── mes_credit_views.xml             (step 5)
│   ├── ie_quality_menus.xml
│   └── qc_inspection_views.xml
├── tests/
│   ├── __init__.py
│   ├── common.py
│   ├── test_attributions.py
│   ├── test_repairs.py                  (step 2)
└── readme/
    ├── DESCRIPTION.md
    └── USAGE.md
```

## Manifest

| Key | Value |
|---|---|
| `name` | `IE Quality` |
| `summary` | `Industrial engineering quality: QC defects attributed to bundle operations, repairs, deductions on worker-days` |
| `version` | `18.0.1.0.0`; step 2 `18.0.2.0.0`; step 2.1 `18.0.2.1.0`; step 3 `18.0.3.0.0`; step 4 `18.0.4.0.0`; step 5 `18.0.5.0.0` |
| `author`, `website`, `license`, `category` | as `ie_base` |
| `depends` | `ie_time`, `qms_quality_control`, `quality_control_mrp_oca` |
| `data` | `security/ir.model.access.csv`, `security/ie_quality_security.xml`, `views/ie_defect_attribution_views.xml`, `views/qc_inspection_views.xml`, `views/ie_worker_day_views.xml`, `views/ie_quality_menus.xml`; step 2 adds `wizards/ie_repair_partial_views.xml` and `views/ie_repair_views.xml` before `views/ie_defect_attribution_views.xml`; step 2.1 adds `data/ie_quality_data.xml` and `wizards/ie_defect_close_views.xml`; step 5 adds `views/mes_credit_views.xml` before the menus |
| `installable` | `True` |

## Access

`security/ir.model.access.csv`:

| id | model | group | r | w | c | d |
|---|---|---|---|---|---|---|
| `access_ie_defect_attribution_qc` | `model_ie_defect_attribution` | `quality_control_oca.group_quality_control_user` | 1 | 1 | 1 | 1 |
| `access_ie_defect_attribution_ie_user` | `model_ie_defect_attribution` | `ie_base.group_ie_user` | 1 | 0 | 0 | 0 |
| `access_mes_bundle_qc` | `mes_capture.model_mes_bundle` | `quality_control_oca.group_quality_control_user` | 1 | 0 | 0 | 0 |
| `access_mrp_routing_workcenter_qc` | `mrp.model_mrp_routing_workcenter` | `quality_control_oca.group_quality_control_user` | 1 | 0 | 0 | 0 |
| `access_mrp_workcenter_qc` | `mrp.model_mrp_workcenter` | `quality_control_oca.group_quality_control_user` | 1 | 0 | 0 | 0 |
| `access_qc_inspection_ie_user` | `quality_control_oca.model_qc_inspection` | `ie_base.group_ie_user` | 1 | 0 | 0 | 0 |
| `access_qc_inspection_line_ie_user` | `quality_control_oca.model_qc_inspection_line` | `ie_base.group_ie_user` | 1 | 0 | 0 | 0 |
| `access_ie_repair_qc` (step 2) | `model_ie_repair` | `quality_control_oca.group_quality_control_user` | 1 | 1 | 1 | 1 |
| `access_ie_repair_leader` (step 2) | `model_ie_repair` | `ie_base.group_ie_line_leader` | 1 | 1 | 1 | 1 |
| `access_ie_repair_ie_user` (step 2) | `model_ie_repair` | `ie_base.group_ie_user` | 1 | 0 | 0 | 0 |
| `access_ie_repair_partial_qc` (step 2) | `model_ie_repair_partial` | `quality_control_oca.group_quality_control_user` | 1 | 1 | 1 | 1 |
| `access_qms_disposition_qc` (step 2.1) | `qms_nonconformity.model_qms_disposition` | `quality_control_oca.group_quality_control_user` | 1 | 0 | 0 | 0 |
| `access_qms_disposition_ie_user` (step 2.1) | `qms_nonconformity.model_qms_disposition` | `ie_base.group_ie_user` | 1 | 0 | 0 | 0 |
| `access_ie_defect_close_qc` (step 2.1) | `model_ie_defect_close` | `quality_control_oca.group_quality_control_user` | 1 | 1 | 1 | 1 |

`security/ie_quality_security.xml`: a global company rule on `ie.defect.attribution`; step 2: the same on `ie.repair`.

## Models

### `ie.defect.attribution` — `models/ie_defect_attribution.py`

`_name = "ie.defect.attribution"`, `_description = "Defect Attribution"`, `_order = "id"`

| Field | Type | Attributes |
|---|---|---|
| `inspection_id` | Many2one `qc.inspection` | required; `index=True`; `ondelete="cascade"` |
| `inspection_line_id` | Many2one `qc.inspection.line` | string *Defect*; required; `index=True`; `ondelete="cascade"`; domain: the inspection's lines |
| `inspection_state` | Selection | related `inspection_id.state` |
| `defect_code_id` | Many2one `qms.defect.code` | related `inspection_line_id.qms_defect_code_id`; stored |
| `detection_point` | Selection | related `inspection_id.ie_detection_point`; stored |
| `coupon` | Char | not stored (D3) |
| `bundle_domain`, `operation_domain` | Binary | computed, not exportable (D3) |
| `bundle_id` | Many2one `mes.bundle` | required; `index=True`; `ondelete="restrict"` |
| `operation_id` | Many2one `mrp.routing.workcenter` | `ondelete="restrict"`; domain: the bundle's operations |
| `qty` | Float | string *Pieces*; required; default 1; SQL CHECK `qty > 0` |
| `responsibility` | Selection | `operator` / `material` / `cutting` / `machine` / `unknown`; required; default `operator`; SQL CHECK: an operation when `operator` |
| `line_id` | Many2one `mrp.workcenter` | related `bundle_id.line_id`; stored |
| `company_id` | Many2one `res.company` | related `bundle_id.company_id`; stored; `index=True` |
| `ie_date`, `ie_period_id` | Date, Many2one `ie.period` | read-only; `index=True`; the booking (D7) |
| `credit_id`, `employee_id`, `family_id` | Many2one `mes.credit`, `hr.employee`, `ie.family` | read-only; derived (D7); `index=True` on `employee_id` |
| `sam`, `k_def`, `dd` | Float | `digits=(16, 4)`; read-only; derived (D7) |

Methods: `create`, `write`, `unlink` (D3, D5, D6); `_onchange_coupon`; `_ie_parse_coupon(code)`; `_ie_entry_vals(vals)`; `_ie_is_refresh()`; `_ie_system_write(vals)`; `_ie_check_editable()`; `_ie_check_bundle()`; `_ie_check_bundle_limit()`; `_ie_refresh(periods)`.

**Step 2** adds:

| Field | Type | Attributes |
|---|---|---|
| `coupon` | Char | gains `search="_search_coupon"`: a coupon scanned into the search box finds the attributions of its bundle and operation; an unknown coupon finds none |
| `repair_ids` | One2many `ie.repair` | |
| `repaired_qty` | Float | string *Repaired*; stored compute (D11) |
| `failures` | Integer | string *Failed Repairs*; stored compute (D11) |
| `to_repair_qty` | Float | string *Still to Repair*; stored compute (D11) |

Methods: `_compute_repairs` (on `qty`, `operation_id`, `repair_ids.qty`, `repair_ids.result`); `_search_coupon`; `_ie_touch()`, which flushes, then touches the rows in id order; `action_ie_record_repair()`, which opens a new repair in a dialog, its pieces defaulting to `to_repair_qty`.

**Step 2.1** (D14): `to_repair_qty` is replaced, and the decision added:

| Field | Type | Attributes |
|---|---|---|
| `open_qty` | Float | string *Open Pieces*; stored compute |
| `closed_qty` | Float | string *Closed Pieces*; stored compute |
| `status` | Selection | `open` *Open* / `repair` *Under Repair* / `repaired` *Repaired* / `closed` *Closed*; stored compute; `index=True` |
| `disposition_id` | Many2one `qms.disposition` | string *Usage Decision*; read-only; not copied; `ondelete="restrict"` |
| `disposition_by_id`, `disposition_at` | Many2one `res.users`, Datetime | *Decided By*, *Decided On*; read-only; not copied |

The three decision fields are system fields: `create` drops them and `write` refuses them, like the booking. Methods: `_compute_repairs` also depends on `disposition_id`; `action_ie_close`, `action_ie_reopen`, `_ie_close(disposition)`, `_ie_check_qc()`, `_ie_check_closable()`; `_compute_display_name` (bundle, operation, defect code), for the wizard.

### `qms.disposition` — `models/qms_disposition.py` (step 2.1)

`_ie_ensure_downgrade()` (`@api.model`), called by a `<function>` in `data/ie_quality_data.xml`, without `noupdate`, so that an upgrade runs it too (D14).

### `ie.repair` — `models/ie_repair.py` (step 2)

`_name = "ie.repair"`, `_description = "Repair"`, `_inherit = ["mail.thread"]`, `_order = "id desc"`, `_check_company_auto = True`

| Field | Type | Attributes |
|---|---|---|
| `attribution_id` | Many2one `ie.defect.attribution` | string *Defect*; required; `index=True`; `ondelete="restrict"` |
| `badge` | Char | not stored (D9) |
| `employee_id` | Many2one `hr.employee` | string *Repaired By*; required; `index=True`; `check_company=True`; tracked |
| `qty` | Float | string *Pieces*; `digits="Product Unit of Measure"`; required; default 1; tracked; SQL CHECK `qty > 0` |
| `note` | Text | |
| `result` | Selection | `pending` / `pass` / `fail`; required; default `pending`; read-only; `index=True`; tracked |
| `decided_by_id`, `decided_at` | Many2one `res.users`, Datetime | read-only; not copied |
| `ie_date`, `ie_period_id` | Date, Many2one `ie.period` | *Result Date*, *IE Period*; read-only; not copied; `index=True`; `ondelete="restrict"` on the period (D10) |
| `inspection_id`, `defect_code_id`, `bundle_id`, `operation_id`, `line_id`, `family_id` | Many2one | related to the attribution's; stored |
| `company_id` | Many2one `res.company` | related to the attribution's; stored; `index=True` |
| `sam` | Float | related to the attribution's; stored |
| `em` | Float | string *Earned*; `digits=(16, 4)`; stored compute (D12) |

The recorder is `create_uid`.

Methods: `create`, `write`, `unlink` (D9, D10); `_onchange_badge`; `_ie_parse_badge(badge, company)`; `_ie_entry_vals(vals, attribution)`; `_ie_is_qc()`; `_ie_is_action_write()`; `_ie_action_write(vals)`; `_ie_check_qc()`; `_ie_check_editable()`; `_ie_check_attribution()`; `_ie_check_quantity()`; `_ie_check_pending()`; `_ie_decide(result)`; `_ie_pass_partly(qty_passed)`; `_ie_book()`; `_compute_display_name` (bundle and operation); `action_ie_pass`, `action_ie_fail`, `action_ie_partial`, `action_ie_reset`; `_compute_em`.

### `ie.repair.partial` — `wizards/ie_repair_partial.py` (step 2)

Transient. `repair_id` (required, read-only), `repair_qty` (related), `qty_passed` (Float, *Passed Pieces*, required). `action_confirm`: refused unless 0 < `qty_passed` < `repair_qty`: *Enter fewer pieces than the repair's %(qty)s, and more than 0; otherwise use Pass or Fail.* Then D10.

### `ie.defect.close` — `wizards/ie_defect_close.py` (step 2.1)

Transient. `attribution_ids` (Many2many, read-only), `disposition_id` (required; domain: the codes of D14). `action_confirm` calls `_ie_close`.

### `qc.inspection`, `qc.inspection.line` — `models/qc_inspection.py`

On `qc.inspection`: `ie_detection_point` (Selection `inline` / `end_of_line` / `final_audit`), `ie_attribution_ids` (One2many). Methods: `write` (D5, D7), `action_confirm` (D4), `_ie_bundle_domain()`, `_ie_check_attributions()`, `_ie_check_booked_open()`, `_ie_book_attributions()`; step 2: `_ie_check_repairs(state)`, called by `write` before `super()` when `state` is written (D11). Step 2.1: `ie_repair_ids` (One2many `ie.repair`, inverse `inspection_id`); `_ie_book_attributions()` also books the decided repairs of a final inspection and clears the decisions of one no longer confirmed.

On `qc.inspection.line`: `ie_attribution_ids` (One2many); `unlink` (D5).

### `ie.worker.day`, `ie.worker.day.family` — `models/ie_worker_day.py`

`dd` (*Deductions*) and `defective_qty` (*Defective Pieces*) on both: Float, `digits=(16, 4)`, read-only. Overrides of D1's points: `_ie_prepare`, `_ie_workers`, `_ie_in_scope`, `_ie_day_extras`, `_ie_finish_day`, `_ie_day_float_fields`, `_ie_family_float_fields`; `_ie_attributions(periods, employee=None)`.

Step 2: `em_repair` (*Repair EM*) on both, Float, `digits=(16, 4)`, read-only, in the day and family float fields; `_ie_repairs(periods, employee=None)`, the passed repairs with a family booked in the periods, read by `_ie_workers`, `_ie_in_scope` and `_ie_day_extras`, the last returning them under `vals`, `families` and `earned` (D12).

## Views and menus

| File | Content |
|---|---|
| `views/qc_inspection_views.xml` | On the inspection form: `ie_detection_point` beside the quantities; the page *Defect Attributions* after *Questions*, read-only outside `plan`, `draft` and `ready`, with coupon, defect, bundle, operation, pieces, responsibility; hidden on a re-inspection |
| `views/ie_defect_attribution_views.xml` | The central list, read-only (`create="0" edit="0" delete="0"`): date, inspection, defect code, bundle, operation, pieces, responsibility, worker, line, deduction, detection point; search (worker, line, code, family, bundle; *Not Counted Yet*: no `ie_date`; by responsibility and detection point; group by code, operation, line, worker, date); pivot (pieces and deduction by code and line) |
| `views/ie_repair_views.xml` (step 2) | **Repairs:** list (result as a badge, result date, defect code, bundle, operation, pieces, repaired by, line, recorded by; SAM and earned minutes for IE users), with *Pass* and *Fail* for QC on the selected repairs; form with a header (*Pass*, *Fail*, *Partly Passed*, *Return to Pending* for QC, by result; statusbar) and chatter, the badge before the repairer, read-only unless pending; search (repairer, bundle, operation, code, line; *Pending*, on by default, *Passed*, *Failed*; group by repairer, code, operation, line, result date). A short form for the *Record Repair* dialog |
| `wizards/ie_repair_partial_views.xml` (step 2) | the *Partly Passed* form |
| `views/ie_defect_attribution_views.xml` (step 2) | **To Repair:** a list of its own over attributions with `to_repair_qty > 0` whose inspection is `waiting`, `success` or `failed` (inspection, code, bundle, operation, pieces, still to repair, failed repairs, line; no worker, which QC does not see), with *Record Repair* on each row for line leaders and QC users; its search takes a coupon, a bundle, an operation, a code, a line. The central list and its search gain `repaired_qty`, `failures`, `to_repair_qty` |
| `views/ie_worker_day_views.xml` | `dd` and `defective_qty` on the worker-day list and form, and on its family lines; step 2: `em_repair` beside them |
| **Step 2.1:** `views/qc_inspection_views.xml` | On the page *Defect Attributions*: status, open pieces, decision and the buttons of D15; the page *Repairs* |
| **Step 2.1:** `views/ie_defect_attribution_views.xml` | **Defect Follow-up** in place of *To Repair*: inspection and its status, code, bundle, operation, responsibility, line, pieces, repaired, open, status as a badge, decision, failed repairs (optional); the buttons of D15 on each row, and *Close Without Repair* on the selected defects; search by coupon, bundle, operation, code, line, inspection; filters *Not Finished* (on by default), *Open*, *Under Repair*, *Repaired*, *Closed*, *Not the Operator*; group by status, decision, responsibility, line, code, operation, inspection. The central list gains the status and the decision |
| **Step 2.1:** `views/ie_repair_views.xml` | the dialog's footer: *Record and Pass* (QC users), *Record*, *Cancel*; `ie_date` is labelled *Counted On*, `decided_at` *Result Set On*; the filter *Not Counted Yet* (a result, no `ie_date`) |
| **Step 2.1:** `wizards/ie_defect_close_views.xml` | the *Close Without Repair* form |
| `views/ie_quality_menus.xml` | *Industrial Engineering → Quality → Defects*. Step 2 adds *To Repair* and *Repairs* there, and the same two under *Quality Control → Inspections*, since QC users do not see the IE menu; step 2.1 renames *To Repair* to *Defect Follow-up* in both |

## Tests

All classes are `@tagged("post_install", "-at_install")`.

### Step 0: `ie_time`'s 47 tests, unchanged

### `tests/common.py` — `IeQualityCommon(IeTimeCommon)`

A QC user and a QC manager of the test company, with no manufacturing or IE rights; a defect group with two codes of the quality domain, their `ref_code` built from the test's prefix; a test with two qualitative questions, each with a passing answer and a failing answer that names a code; an operation *Buttonhole* of SAM 1.70 on an automatic machine. Helpers: `_inspect(record, failed={question: pieces}, point="inline")`, an answered `ready` inspection; `_attribute(inspection, bundle, operation, qty, question=None, **vals)`, entered as the QC user; `_qc(records, user=None)`, the records as QC sees them; `_conclude(inspection, day=None)`, which confirms as QC and approves as the QC manager, then, for a past day, sets `date_done` and books again, since OCA stamps the current time; `_defect(bundle, operation, qty, day)`, the whole path. `assertRefused(pattern)`: `assertRaises` with the message checked, since `assertRaisesRegex` does not roll back what the refused block wrote (`odoo/odoo/tests/common.py:485-513`).

### Step 1: `tests/test_attributions.py`

| Test | Asserts |
|---|---|
| `test_deduction` | TC-EM-01: 280 pieces credited to A the day before; 3 attributed: DD 3.6 on the day of the result, `em_net` = `em_gross` − 3.6, the day before unchanged |
| `test_after_month_end` | TC-EM-02: October closed; an October bundle inspected on 3 November is booked in November |
| `test_bundle_limit` | TC-EM-03: 15 of 20 accepted, 10 more from another inspection refused, 5 accepted: DD 24.0. A cancelled inspection's pieces no longer count, and are checked again when it is confirmed anew |
| `test_line_limit` | TC-EM-03: 4 failed pieces with attributions of 3 and 2: confirmation refused; with 3 and 1 it confirms |
| `test_not_attributed` | TC-EM-04: *material*: no worker, DD 0, the line set. *operator* on an uncredited operation: the same; after a credit by hand, its worker has the deduction |
| `test_not_skill_evaluated` | TC-EM-05: 5 pieces on an automatic machine's operation of SAM 1.70: DD 8.5 |
| `test_defect_follows_credit` | TC-EM-09: the credit moved from X to Y: after one rebuild Y's day has the deduction and X's has none |
| `test_final_results_only` | TC-EM-10: *waiting*: not booked, DD 0; approved: DD 3.6 on that day; attributions locked from confirmation, for the QC manager too |
| `test_correction_by_reset` | TC-EM-10: cancelled, returned to draft, 2 pieces, confirmed and approved: DD 2.4 |
| `test_closed_period` | TC-EM-10: after the close, cancelling, resetting and approving again are refused, and so is deleting the line |
| `test_coupon` | a coupon fills bundle and operation, in the form and in `create`; an unknown coupon is refused |
| `test_bundles_offered` | an MO's inspection takes its own and its backorder's bundles and refuses another MO's; a product's inspection takes its variant's bundles only |
| `test_checks_at_confirmation` | an attribution on a passed line, a missing detection point, and attributions on a re-inspection are refused |
| `test_access` | a QC user without manufacturing or IE rights enters an attribution by coupon (positive control); an IE user reads it and cannot create one |
| `test_day_figures` | the day's and the family line's `dd` and `defective_qty`; `em_net`. (A worker whose only record in the period is an attribution is in scope: `test_after_month_end`) |
| `test_m1_with_deductions` | TC-MET-01: NAM 435, EM_g 336.0, DD 3.6: M1 76.4% |
| `test_refresh_failure` | a failing refresh: logged by the scheduled job, whose workers are still rebuilt; raised during a close, whose period returns to open |
| `test_refresh_writes_differences` | a second rebuild writes no attribution |

The touched lock (D6) is not covered: a `TransactionCase` has one transaction.

### Step 2: `tests/test_repairs.py`

`tests/common.py` gains `_credited`, moved from step 1's tests, `_repair(attribution, worker, qty, user=None)`, recorded as the line leader by default, and `_decide(repair, result, day=None)`, as the QC user; for a past day it sets `decided_at` and books again, as `_conclude` does. Unless said otherwise, the defect is TC-EM-01's: 3 side seams (SAM 1.20) of worker A, found on 5 November.

| Test | Asserts |
|---|---|
| `test_pass` | TC-EM-06: B's repair of 3, passed on 6 November: `em` 3.6; B's day `em_repair` 3.6; A's `dd` stays 3.6; `repaired_qty` 3, `to_repair_qty` 0 |
| `test_fail` | TC-EM-06: no credit and no worker-day for B; `failures` 1; the 3 pieces can be recorded again |
| `test_only_qc_decides` | TC-EM-06: the line leader passing, failing or returning a repair raises `AccessError`; the QC user passes it (positive control) |
| `test_pending_reserves` | TC-EM-06: a second repair of the same 3 pieces is refused while the first is pending; so is raising a repair of 2 to 4 |
| `test_own_repair` | TC-EM-06: A's own repair passed on 5 November: `dd` 3.6, `em_repair` 3.6, `em_net` = `em_production` |
| `test_partly_passed` | 2 of 3 pass: the repair has 2 pieces, `em` 2.4; a failed repair of 1 for the same worker; `to_repair_qty` 1; 0 and 3 passed pieces refused |
| `test_operation_needed` | a *material* defect without an operation: refused, `to_repair_qty` 0. The same defect on the side seam: nobody is deducted, and B's 2 repaired pieces earn 2.4 |
| `test_after_confirmation` | a repair is refused while the inspection is `ready` and recorded once it is `waiting`; its result is refused until the inspection is approved |
| `test_result_corrected` | passed, returned to pending, then failed: B's credit is gone at the next rebuild. A failed repair whose pieces another repair has taken cannot return to pending |
| `test_inspection_held` | with a repair, pending or failed, the inspection's cancel, draft and repeated approval are refused; approving it from `waiting` works; once the repair is deleted, it can be cancelled |
| `test_closed_period` | a repair passed in September: after the close it cannot return to pending or be deleted, and its `em` is unchanged |
| `test_pending_over_close` | a repair pending when September closes does not block it; passed on 5 November it earns 3.6 in November, at the attribution's frozen SAM |
| `test_who_edits` | the recorder changes their pending repair; another line leader is refused; the QC user changes it; a decided one is refused to all; writing `result` or `decided_at` is refused, and a `create` asking for `pass` gives `pending`; an IE user reads repairs and cannot record one |
| `test_badge` | a badge fills the repairer in the form, in `create` and in `write`, for a QC user without HR rights; a worker given with a badge stands; an unknown badge, and another company's, are refused |
| `test_batch` | three repairs passed together, one of them on an unapproved inspection: refused, and none is decided; without it, both pass |
| `test_mixed_day` | B's 20 side seams (24.0, with bundle minutes) and 2 repaired sleeve hems (1.8) on one day: `em_production` 24.0, `em_repair` 1.8, `em_gross` 25.8, `qty` 20; *Hemming* has 1.8 earned and a share of 0; the seam family keeps the whole NAM |
| `test_repair_only_day` | B only repairs, on a bundle of `line_2`: B is in scope; the day's line is `line_2`, and the repaired family has the whole NAM |
| `test_sam_follows` | a side-seam SAM of 1.30 dated in the open period: after a rebuild `dd` and `em` are both 3.9 |

The coupon search is asserted in `test_pending_reserves`, on the *To Repair* domain. The touched rows are not covered, as in step 1.

### Step 2.1: `tests/test_repairs.py`, `tests/test_outcomes.py`, `tests/test_attributions.py`

`_found`, the usual defect, moves to `tests/common.py`. **Changed:** `test_after_confirmation` (a result is accepted while the inspection waits, and counts nothing until its approval), `test_batch` (the refused repair is one already decided), `test_operation_needed` and `test_pending_reserves` (`open_qty`).

| Test | Asserts |
|---|---|
| `test_counts_from_approval` | passed on 5 November with the inspection waiting: no booking, no worker-day; approved on 6 November: booked and credited on the 6th, and the deduction with it. A result set after the approval counts on its own day |
| `test_status` | `open`; `repair` with all the pieces pending; `open` again once it fails; `repaired` once all have passed |
| `test_close_without_repair` | of 3 pieces 2 repaired, then closed as *Scrap*: `closed`, `closed_qty` 1, `open_qty` 0; `dd` and the repair's `em` are the same after a rebuild; a defect without an operation is closed the same way |
| `test_close_refused` | with a repair pending; with nothing open; on an unconfirmed inspection; two defects together, one of them refused: neither is closed |
| `test_closed_defect` | no repair can be recorded on it and a failed one cannot return to pending; *Reopen* restores its open pieces |
| `test_close_access` | the line leader closing or reopening raises `AccessError`; the QC user does both, without management-system rights; the decision written directly is refused; `accept_rework` and `reinspect` are not offered, `downgrade` is, and an archived one is not created again |
| `test_decision_and_inspection` | a decision does not hold the inspection; cancelling it clears the decision. In a closed period a decision can be set and removed, and the period's figures do not change |
| `test_coupon_corrected_by_hand` | an operation given together with a coupon stands, in `create` and in `write`; the form empties the coupon after reading it |

### Step 3: `tests/test_outcomes.py`

| Test | Asserts |
|---|---|
| `test_by_operation` | as the QC user, the attributions grouped by operation and defect code (`_read_group`, the pivot's call) give each operation's pieces; the follow-up action carries the pivot and graph views |

## Step 4: repairs as repair credits (TD-82, spec DEC-45)

| # | Decision |
|---|---|
| D16 | **The hooks** (`mes_capture` step 2.2 R5):<br>• `_mes_repair_clearance(bundle, operation, ignore)` = Σ `open_qty` of the bundle operation's attributions whose inspection is `waiting`, `success` or `failed` and whose status is `open`, plus the pieces of `ignore`'s pending lines on them. The attributions' rows are touched first (D6).<br>• `_mes_repair_decided()`: a repair credit with a line whose `result` is not `pending`. |
| D17 | **`ie.repair` is the allocation.** `credit_id` (Many2one `mes.credit`, required, `ondelete="cascade"`, `index=True`, domain `kind = repair`). When a repair credit is created, or its `qty` changes while all its lines are pending, its lines are rebuilt: the credit's pieces go to the bundle operation's open defects in id order, one line per defect, `qty` = the pieces taken. Archiving a pending repair credit deletes its lines. `employee_id` becomes related `credit_id.employee_id`, stored; `badge` and `_onchange_badge` move to the *Record Repair* wizard. Users no longer create, edit or delete lines: create, write and unlink are refused outside the system, except the result actions (D10) and *Partly Passed*, which splits a line within its credit. The checks of D9 that move to the scan: the inspection confirmed and the operation named are the clearance's conditions; the quantity limit is the clearance itself. |
| D18 | **The credit's figures.** `mes.credit._ie_enrich` is extended: for a repair credit, `ie_em_gross` = Σ its lines' `em`; method, family and SAM as enriched. `mes.credit._ie_book` is extended: a repair credit's `ie_date` and `ie_period_id` are those of its latest passed line (D10's booking), empty while none is passed. A line's result action re-books and re-enriches its credit. |
| D19 | **Record Repair, by hand** (QC users; wizard `ie.repair.record`: `attribution_id`, `badge`, `employee_id`, `note`): calls `mes.credit._mes_set_repair` for the defect's bundle and operation and the chosen worker. *Record and Pass* passes the new credit's lines. Line leaders no longer record repairs: workers scan them. |
| D20 | **Removing a pending repair** (QC users, *Remove* on a repair line): removes its credit through `mes_capture`'s removal (R10), which deletes its lines. The inspection is still held while it has repair lines (D11). |
| D21 | **Worker-days:** `em_repair`, `_ie_repairs` and the repair part of `_ie_day_extras`, `_ie_workers` and `_ie_in_scope` are removed: `ie_time` step 6 counts repair credits. |
| D23 | **As built:** a repair credit's SAM, family and method are set at once by `_ie_repair_refresh` (bundle time needs them before any result); the rebuild's `_ie_prepare` refreshes the repair credits booked in the periods, so their earned minutes follow their defects' SAM; *Remove* archives the credit as removed; `mes.credit` read for QC users; line leaders read repairs only |
| D22 | **Migration** (`migrations/18.0.4.0.0/pre-migrate.py`): the existing `ie_repair` rows, made on the test instance before this step, are deleted, and the attributions' repair figures recomputed by the upgrade. Nothing of IE runs on production. |
| D24 | **Step 5: what a repair credit shows.** `mes.credit.ie_passed_qty` (*Passed Pieces*), Float, `digits="Product Unit of Measure"`, computed from its lines' `qty` and `result`, not stored, read with elevated rights since supervisors do not read `ie.repair`. `qty` stays the pieces repaired: bundle time is shared on them. `views/mes_credit_views.xml`: IE's credit list and form (`ie_base`) gain `kind` and `ie_passed_qty`, its search the filters *Production* and *Repairs* and the group *Kind*; the shop floor's list and form (`mes_capture`), which already show the kind, gain `ie_passed_qty`. The field shows on repair credits only. |

**Manifest:** `depends` unchanged (`ie_time` brings `mes_capture`); version `18.0.4.0.0`. **Access:** `ie.repair` read for QC users, line leaders and IE users; no create, write or unlink by ACL. `ie.repair.record`: QC user. **Views:** the repair list and form show the credit, its start and finish and bundle minutes; *Record Repair* opens the wizard; *Remove* on pending lines.

**Tests.** `tests/common.py`: `_repair(attribution, worker, qty)` becomes a repair scan through the sync (`event_type` `repair`, then a finish), returning the credit's line on that defect; `_repair_by_hand(attribution, worker)` the wizard. The step 2 and 2.1 tests that recorded repairs on the form are rewritten on them (12 tests, same assertions on results, figures and outcomes). New, in `tests/test_repair_credits.py`:

| Test | Asserts |
|---|---|
| `test_scan_credits_repair` | TC-EM-06: B's repair scan 09:00, finish 09:09: a repair credit of 3, one line on the defect; passed: `em` 3.6, the credit's `ie_em_gross` 3.6, B's day `em_repair` 3.6 and 9 bundle minutes in seam join |
| `test_not_cleared_scan` | a repair scan of a coupon whose inspection is `ready`, or whose defect names no operation, or whose pieces are closed: `review`, `repair_not_cleared` |
| `test_two_defects` | 2 and 1 open pieces on two defects of one coupon: one credit of 3, two lines of 2 and 1 |
| `test_second_scan_after_failure` | a failed repair frees its pieces; a new repair scan is credited them |
| `test_by_hand` | *Record Repair* credits the chosen worker by hand, no bundle minutes; *Record and Pass* passes it |
| `test_remove_pending` | *Remove* deletes a pending repair's credit and lines; refused once a line has a result |
| `test_booking_follows_lines` | the credit has no booking while pending; passed on 6 November it books on the 6th; returned to pending it loses it |
| `test_passed_qty` (step 5) | a repair of 3: 0 passed while pending, 2 of 3 once partly passed, 0 returned to pending; a supervisor without access to repairs reads it; both lists hold `kind` and `ie_passed_qty` |
| `test_lines_locked` | a QC user writing a line's `qty` or deleting it is refused; the result actions work |

## Readme

| File | Content |
|---|---|
| `readme/DESCRIPTION.md` | Failed pieces of QC's inspections attributed to bundle operations; the deduction against the credit's current holder on the day the result became final; deductions on worker-days. Step 2: repairs credited to whoever made the pieces good, once QC passes them |
| `readme/USAGE.md` | QC staff need *Quality Control: User*, and *Manager* to approve. On an inspection, set the detection point, answer the questions with their failed quantities, then scan each defective piece's coupon under *Defect Attributions*, once per piece and operation. Attributions count once the inspection is approved. To correct one: *Cancel*, *Draft*, *Mark todo*, then confirm again, while its IE period is open. **Step 2:** name the operation on every defect whose repair means redoing it, whatever the cause: only those can be repaired in IE. Line leaders and QC record repairs under *To Repair*, by scanning the coupon and the repairer's badge; QC then sets *Pass*, *Fail* or *Partly Passed* under *Repairs*, once the inspection is approved. **Step 2.1, the QC flow in one inspection:** inspect, scan the defects' coupons, confirm; when a piece comes back, *Record Repair* on its defect, the badge, *Record and Pass*; for a piece nobody will repair, *Close Without Repair* and the decision. The supervisor approves when it suits; deductions and repairs count from then. *Defect Follow-up* lists what is not finished, for QC and line leaders. A decision moves no stock: scrap and seconds are booked with *Scrap*. A repaired piece that shows the same defect again is a failed repair: return it to pending and fail it, with no second attribution. A defect overlooked before is a new finding. An inspection with repairs cannot be corrected until they are deleted |

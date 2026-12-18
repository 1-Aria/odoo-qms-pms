# ie_quality

Industrial engineering quality, part 5 of the IE-MES suite:
- defects as attribution records: entered by QC against a bundle operation, attributed to its credited worker, and
  deducted at the credit's SAM on the detection date;
- repairs: a passed repair credits the repairer, a failed one counts against them;
- the deductions and repair credits on worker-days, so net earned minutes and M1 include them;
- the quality figures: defect rates and breakdowns.

Design: `docs/IE-MES/IE_Technical_Design_v1.0.md` §7 (TD-24, TD-25, TD-26); business rules:
`docs/IE-MES/IE_Business_Logic_Spec_v1.1.md` §6, §7.1 (DEC-05, DEC-14); expected results:
`docs/IE-MES/IE_Acceptance_Test_Cases_v1.1.md` (TC-EM-01 to 06 and 09, TC-MET-01's M1).

## Steps

| # | Scope | Status | Result |
|---|---|---|---|
| 0 | **In `ie_time`, its step 4:** extension points in the worker-day rebuild, with no change of behaviour (D1). `ie_time`'s 47 tests pass unchanged | to do | |
| 1 | Defects: the model, attribution fixed at entry, SAM and `k_def`, the limit per bundle operation, entry by coupon scan, open periods only, access, menus. Worker-days: deductions and defective pieces by detection date, `em_net` = `em_gross` − deductions, family lines, scope and workers. Tests | to do | |
| 2 | Repairs: the model, results set by QC, the repair credit on the result date, the defect's repaired quantity, failures and state. Worker-days: `em_repair` in `em_gross`, family lines. Tests | to do | |
| 3 | Quality figures: defect rates as ratios of sums on worker-days and family lines; the screens (function map 8.4): defect rates by worker, family and line, defects by operation, code and detection point, failed repairs by repairer. Tests | to do | |

## Technical design decisions this module rests on

| TD | Subject | State |
|---|---|---|
| TD-24 | Defects with the deduction at the credited SAM | Kept (v0.4), against the credit (§7.1) |
| TD-25 | Repair credit on pass | Kept (spec DEC-05, agreed) |
| TD-26 | QC users record defects and repairs | Kept; §7.3. Refined here: line leaders record repairs, QC sets their result (D6) |

## Points for Peter

| # | Point | Recommendation |
|---|---|---|
| P1 | **Defects are entered twice?** QMS inspections already capture defect codes and failed quantities on `qc.inspection` lines (`qms_quality_control` steps 2, 7) for the quality report. IE needs a different record: one bundle operation, one worker, one deduction. If QC inspects inline with QMS checklists, the same defect would be keyed twice | v1 keeps IE defects as their own records, entered by scanning the coupon (D3), and does not link them to inspections. How QC works on the line, and whether one entry should feed both, belongs to the pipeline workstream (roadmap item 3). It can add a link later without changing these records |
| P2 | **Who sets a repair's result.** The spec credits a repair "when it passes re-inspection" | Line leaders and QC record repairs as *pending*; only QC users set *pass* or *fail* (D6) |
| P3 | **Pending repairs reserve their pieces.** Otherwise two pending repairs of the same 3 pieces could both pass | A defect's pending and passed repairs together may not exceed its quantity; a failed one frees its pieces (D6) |
| P4 | **The limit under concurrency.** Two inspectors recording the same bundle operation at the same instant could both pass the limit check (the same snapshot effect as grants, TD-77) | Accept it: the chance is tiny and the cost bounded. No lock (D4) |

## Decisions

| # | Decision |
|---|---|
| D1 | **Extension points in `ie_time`** (its step 4, `18.0.4.0.0`), no change of behaviour:<br>• `_ie_in_scope(employee, period)`: today's scope rule (a credit with a method booked in the period), overridable.<br>• `_ie_workers(periods)` stays the place to add workers.<br>• `_ie_day_extras(employee, period, first, last)`: `{date: {"vals": {…}, "families": {family_id: {…}}}}`, empty in `ie_time`. Its dates join the day's dates; its families join the family lines.<br>• `_ie_finish_day(vals, extras)`: called on each day's values before writing; no-op in `ie_time`.<br>• **Comparing:** `_ie_day_float_fields()` (today's `DAY_FLOATS`) and family lines as `{family_id: {field: value}}` dicts compared field by field, so added fields are written only when they differ. |
| D2 | **Access** (technical design §7.3).<br>• `ie.defect`: QC user (`quality_control_oca.group_quality_control_user`) read, create, write; IE user and line leader read; IE manager all.<br>• `ie.repair`: QC user and line leader read, create, write (only QC sets the result, D6); IE user read; IE manager all.<br>• Company rules on both. |
| D3 | **Entering a defect.** QC scans a coupon into the form's *Coupon* field: `mes.bundle._mes_parse_coupon` (`addons/mes_capture/models/mes_bundle.py:213`) fills the bundle and the operation, as a terminal would read it. The bundle can also be chosen by hand, with the operation from its operations, or left empty when it cannot be traced (a final-audit defect). Defaults: detection date today (local), detected at now, inspector the user's employee. |
| D4 | **The defect** (spec §6, technical design §7.1).<br>• **Attribution at creation, never recomputed** (spec §6.2): `credit_id` = the active credit of the bundle operation; `employee_id` = its worker when responsibility is *operator*, else empty (the line). Moving the credit later does not move the defect (TC-EM-09).<br>• **SAM:** the credit's `ie_sam`, else the operation's method's SAM on the detection date, else 0. **`k_def`:** `ie.k_def` read on the detection date. Both copied at creation; changes to the bundle, operation, responsibility or quantity recompute them.<br>• **`dd`** = `qty × sam × k_def` when `employee_id` is set, else 0.<br>• **The limit** (spec §6.4, FLAG-TECH-21): for each bundle and operation (an empty operation counting as one), Σ `qty` of its defects ≤ the bundle's quantity; a record that would exceed it is refused with *Defects of %(op)s on bundle %(bundle)s would total %(total)s pieces; the bundle has %(qty)s.* Checked on create and on a write of `qty`, `bundle_id` or `operation_id`.<br>• **Open periods:** `detection_date` must lie in an open period of the bundle's company from its IE start date; create, write and unlink are refused otherwise. A defect found after its production month closed is booked in the open period by its detection date (TC-EM-02). |
| D5 | **Worker-days, step 1** (spec §7.1). On `ie.worker.day`: `dd` and `defective_qty`, the worker's defects by detection date; `em_net` = `em_gross` − `dd`. On family lines: `dd`, `defective_qty`. Through D1: workers with a defect attributed to them in the period are in scope (spec DEC-14) and in the rebuild's workers; days with a deduction get a day. |
| D6 | **Repairs** (step 2; spec §6.5).<br>• **Fields:** defect, repairer, quantity, `sam` and `family_id` copied from the defect, `result` (`pending`, `pass`, `fail`), `result_date`, `em` = `qty × sam` when passed.<br>• **Quantity:** > 0; the defect's pending and passed repairs together ≤ its quantity.<br>• **Result:** set only by QC users, with `result_date` (default today) in an open period. A pass adds to the defect's `repaired_qty`; a fail adds 1 to its `failures`. The defect is `closed` when `repaired_qty` = `qty`.<br>• **Own defects** net to zero by themselves: the deduction and the credit both count (TC-EM-06).<br>• **No off-standard time** and no bundle minutes. |
| D7 | **Worker-days, step 2.** `em_repair`: the worker's passed repairs by result date; `em_gross` = `em_production` + `em_repair`; `em_net` = `em_gross` − `dd`. Family lines: `em_repair`. Repairs do not change a day's line, which follows production credits (spec §7.2), nor its shares of NAM, which follow bundle minutes (spec §9.2). Workers with passed repairs in the period are in scope. |
| D8 | **Quality figures** (step 3; spec §6.6). `defect_rate` on worker-days and family lines: `defective_qty ÷ qty` as a percentage, a ratio of sums when grouped (as `ie_time`'s D11). Defects by operation, code and detection point are pivots over `ie.defect`; failed repairs by repairer over `ie.repair`. |

## Folder structure

```
ie_quality/
├── __init__.py, __manifest__.py
├── models/
│   ├── __init__.py
│   ├── ie_defect.py
│   ├── ie_repair.py                     (step 2)
│   └── ie_worker_day.py
├── security/
│   ├── ir.model.access.csv
│   └── ie_quality_security.xml
├── views/
│   ├── ie_defect_views.xml
│   ├── ie_repair_views.xml              (step 2)
│   ├── ie_worker_day_views.xml
│   ├── ie_quality_report_views.xml      (step 3)
│   └── ie_quality_menus.xml
├── tests/
│   ├── __init__.py
│   ├── common.py
│   ├── test_defects.py
│   ├── test_repairs.py                  (step 2)
│   └── test_quality_figures.py          (step 3)
└── readme/
    ├── DESCRIPTION.md
    └── USAGE.md
```

## Manifest

| Key | Value |
|---|---|
| `name` | `IE Quality` |
| `summary` | `Industrial engineering quality: defects attributed to workers, repairs, deductions on worker-days` |
| `version` | `18.0.1.0.0`; step 2 `18.0.2.0.0`; step 3 `18.0.3.0.0` |
| `author`, `website`, `license`, `category` | as `ie_base` |
| `depends` | `ie_time`, `qms_catalog`, `quality_control_oca` |
| `data` | `security/ir.model.access.csv`, `security/ie_quality_security.xml`, `views/ie_defect_views.xml`, `views/ie_worker_day_views.xml`, `views/ie_quality_menus.xml`; steps 2–3 add their views before the menus |
| `installable` | `True` |

## Models

### `ie.defect` — `models/ie_defect.py`

`_name = "ie.defect"`, `_description = "IE Defect"`, `_inherit = ["mail.thread"]`, `_order = "detection_date desc, id desc"`

| Field | Type | Attributes |
|---|---|---|
| `coupon` | Char | non-stored; the scanned coupon (D3) |
| `bundle_id` | Many2one `mes.bundle` | `index=True`; `ondelete="restrict"`; tracked |
| `operation_id` | Many2one `mrp.routing.workcenter` | string *Operation*; domain: the bundle's operations; tracked |
| `credit_id` | Many2one `mes.credit` | `readonly=True`; set at creation (D4) |
| `employee_id` | Many2one `hr.employee` | string *Attributed To*; `readonly=True`; `index=True`; set at creation (D4) |
| `line_id` | Many2one `mrp.workcenter` | related `bundle_id.line_id`, stored |
| `defect_code_id` | Many2one `qms.defect.code` | required; domain `[("parent_id", "!=", False), ("domain_kind", "in", ("qm", "both"))]`; tracked |
| `family_id` | Many2one `ie.family` | `readonly=True`: the credit's family, else the operation's method's |
| `qty` | Float | string *Defective Pieces*; required; SQL CHECK `qty > 0`; tracked |
| `detection_point` | Selection | `inline` / `end_of_line` / `final_audit`; required |
| `responsibility` | Selection | `operator` / `material` / `cutting` / `machine` / `unknown`; required; default `operator`; tracked |
| `detection_date` | Date | required; default the company's `_ie_today()`; tracked |
| `detected_at` | Datetime | default now |
| `inspector_id` | Many2one `hr.employee` | default the user's employee |
| `sam`, `k_def`, `dd` | Float | `digits=(16, 4)`; `readonly=True` (D4) |
| `repaired_qty`, `failures` | Float, Integer | step 2; `readonly=True` |
| `state` | Selection | step 2: `open` / `closed` |
| `period_id` | Many2one `ie.period` | stored: the period of `detection_date` |
| `company_id` | Many2one `res.company` | related `bundle_id.company_id`, stored |

**`create` / `write` / `unlink`:** D3 parses `coupon` when given; D4's attribution at creation; SAM, `k_def` and `dd` set at creation and on changes of their sources; the limit; the open-period check before and after.

### `ie.worker.day` — `models/ie_worker_day.py`

`_inherit = "ie.worker.day"`: `dd`, `defective_qty` (Float `digits=(16, 4)`, read-only); step 2: `em_repair`; step 3: `defect_rate` (`aggregator="avg"`, added to `IE_RATIOS`). Overrides of D1's points: `_ie_in_scope`, `_ie_workers`, `_ie_day_extras` (defects by detection date per family; step 2: passed repairs by result date), `_ie_finish_day` (`em_net`, step 2 `em_gross`), `_ie_day_float_fields`. Family lines (`ie.worker.day.family`): `dd`, `defective_qty`; step 2: `em_repair`.

### `ie.repair` — `models/ie_repair.py` (step 2)

As technical design §7.2 with D6.

## Views and menus

| File | Content |
|---|---|
| `views/ie_defect_views.xml` | Defects: list (date, bundle, operation, code, pieces, point, responsibility, attributed to, deduction, line), form (coupon first, then bundle and operation, code, pieces, point, responsibility, dates, inspector; attribution, SAM, `k_def` and deduction read-only; chatter), search (worker, line, code, family, point, responsibility; group by code, operation, line, worker, date), pivot (pieces and deduction by code and line) |
| `views/ie_worker_day_views.xml` | `dd`, `defective_qty` (step 2: `em_repair`) on the worker-day list and form; on family lines |
| `views/ie_quality_menus.xml` | *Industrial Engineering → Quality*: *Defects*; step 2: *Repairs*. Step 3 adds its screens under *Reporting* |

## Tests

All classes are `@tagged("post_install", "-at_install")`. `tests/common.py`: `IeQualityCommon(IeTimeCommon)`, adding a QC user (`quality_control_oca.group_quality_control_user`), defect codes made in the test under a group of the quality domain (`unique_code_prefix`-style codes, since `ref_code` is unique per table and the instance has real codes), and `_defect(bundle, operation, qty, responsibility="operator", date=…, user=None)`.

### Step 0 (`ie_time` step 4)
`ie_time`'s suite, unchanged, passes: the proof that the extension points change nothing.

### Step 1: `tests/test_defects.py`

| Test | Asserts |
|---|---|
| `test_deduction_today` | TC-EM-01: 14 side-seam bundles of 20 credited to A yesterday; 3 defective pieces found today, *operator*: DD 3.6 booked today; today's `em_net` = `em_gross` − 3.6; yesterday's figures unchanged after a rebuild |
| `test_after_month_end` | TC-EM-02: October closed; a defect found 3 November on an October bundle is booked in November |
| `test_limit` | TC-EM-03: on a bundle of 20, 15 pieces accepted (DD 18.0); 10 more refused; 5 accepted (total DD 24.0) |
| `test_not_attributed` | TC-EM-04: *material*, a final-audit defect without operation, and *operator* on an uncredited operation: no worker, DD 0, line set |
| `test_not_skill_evaluated` | TC-EM-05: 5 pieces on an operation whose family is not skill-evaluated (SAM 1.70): DD 8.5 |
| `test_moved_credit_keeps_defect` | TC-EM-09: a defect attributed to X; the credit moved to Y: the defect stays X's |
| `test_coupon_entry` | a scanned coupon fills bundle and operation; an unknown coupon is refused |
| `test_closed_period` | a defect dated in a closed period, and changes to one booked there, are refused |
| `test_access` | a QC user creates a defect (positive control); a line leader and an IE user cannot; an IE user reads it |
| `test_day_figures` | after a rebuild: the day's `dd`, `defective_qty`, `em_net`, the family line's `dd`; a worker with only a defect in the period is in scope |
| `test_m1_with_deductions` | TC-MET-01's M1: a day of NAM 435, EM_g 336.0 and DD 3.6 gives M1 76.4% |

Steps 2 and 3 are specified when step 1 is done.

## Readme

| File | Content |
|---|---|
| `readme/DESCRIPTION.md` | Defects attributed to the credited worker at entry and deducted at the credit's SAM on the detection date; repairs credited to the repairer when they pass; deductions and repair credits on worker-days; defect rates and breakdowns |
| `readme/USAGE.md` | Give QC staff *Quality Control: User*. Record defects under *Industrial Engineering → Quality → Defects* by scanning the bundle's coupon. Line leaders record repairs; QC sets their result after re-inspection |

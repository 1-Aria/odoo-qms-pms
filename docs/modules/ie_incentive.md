# ie_incentive

Industrial engineering bonus, part 7 and last of the IE-MES v1 modules:
- the threshold of each worker-day, lowered on ramp days;
- the learner leeway, per family, up to a cap over the worker's history;
- the monthly record's time, output, threshold and excess minutes, with its mode and *payable*;
- the read of closed months by payroll;
- the reports for shadow mode: incentive health, ramp days, runs against their curve, line and style efficiency;
- the worker's monthly sheet.

Design: `docs/IE-MES/IE_Technical_Design_v1.0.md` §9, §10, §11 (TD-46, TD-49, TD-OPEN-15); business rules:
`docs/IE-MES/IE_Business_Logic_Spec_v1.1.md` §7.3, §8.4, §10, §11.4, §11.5, §14 (DEC-07, DEC-08, DEC-10, DEC-30, DEC-36);
expected results: `docs/IE-MES/IE_Acceptance_Test_Cases_v1.1.md` (TC-INC-01 to 13, TC-MET-03, TC-PER-01, TC-PER-02,
TC-PAY-01, TC-PAY-02, the bars of TC-CO-01 to 07).

## Steps

| # | Scope | Status | Result |
|---|---|---|---|
| 1 | Worker-days: the threshold factor, threshold minutes, ramp lines with the ramp allowance, earned minutes above paid time and their list. `18.0.1.0.0`. Tests (9) | done 2026-12-23 | 9 post-tests; 137 with `ie_time`, `ie_quality` and `ie_skill`; UI checked |
| 2 | The monthly record: family lines and leeway, the figures, mode and payable, the payroll read, the screens. `18.0.2.0.0`. Tests (12) | done 2026-12-23 | 21 post-tests; 149 with `ie_time`, `ie_quality` and `ie_skill`; UI checked |
| 3 | Reports: incentive health, ramp days against normal days, ramp allowance, runs against their curve, line and style efficiency, by product type too. `18.0.3.0.0`. Tests (4) | done 2026-12-24 | 25 post-tests; 153 with `ie_time`, `ie_quality` and `ie_skill`; UI checked |
| 4 | The worker's monthly sheet, printed from the monthly record (D13; function map 8.14). `18.0.4.0.0`. Tests (3) | done 2026-12-24 | 28 post-tests; the sheet and its wording checked by Peter. **`ie_incentive` complete** |

## Points decided (Peter, 2026-12-23)

| # | Point | Decision |
|---|---|---|
| P1 | **Output on a day without enough paid minutes becomes excess.** Without paid minutes NAM and the threshold are 0, so all of it counts. On the test instance 3 of the 4 worker-days with earned minutes are like this | Attendance stays the clock (spec DEC-46). The days are listed and counted on the period, to be corrected before *Close*; no figure changes and nothing is blocked (D4). Working minutes from the day's scans were considered and set aside |
| P2 | **The cost of the ramp** (TD-OPEN-15): the threshold minutes a run's ramp gave away | Added on the ramp lines (D3). It enters no pay figure |
| P3 | **Reports without a module** and gaps in the reports | Runs against their curve here, widened to line and style efficiency (D10); the worker's monthly sheet as step 4. Capture monitoring (8.12) deferred. The self-funding analysis (7.9) gets its own design after this module |

## Divergences from the design

Agreed and corrected in the technical design on 2026-12-23 (TD-84):
- **No step of its own in the close** (§10, step 3). The closing period's worker-days are rebuilt by `ie_time`'s step, and the
  monthly figures with them (D6). They depend on nothing `ie_skill`'s step writes afterwards: that step only touches the next
  period's records.
- **Ramp lines per run day** (§9.1): the key is the run and its day number, not the run alone. Late credits of two days of one
  run can be booked on the same date, each at its own r. The line also carries the allowance (P2).
- **`theta_day` as a percentage,** like M1 to M8, so that it reads beside M1 and M2.
- **`state` is not added** (§9.3): `ie_skill`'s `period_state` already shows it.
- **Figures with 2 decimals** on the monthly record (spec, *Conventions*: "figures handed to payroll carry 2 decimals"), computed from
  the unrounded sums. Worker-days keep 4.
- **An override refreshes the threshold at once** (§5.7): it triggers the worker-day rebuild instead of waiting for the night.

## Decisions

| # | Decision |
|---|---|
| D1 | **θ of a day** (spec §8.4), in the worker-day rebuild, from the credits the worker has booked on the day:<br>• a **production** credit with a run takes the r of that run's day on its `credit_date`; without a run, or beyond the curve, r = 1. Repair credits count at 1;<br>• s = the earned minutes of the credits with r < 1, by run day, ÷ the day's `em_gross`;<br>• `theta_day` = max(θ_floor, θ × (1 − Σ s × (1 − r))), and `tm` = `theta_day` × `nam`, both from unrounded values;<br>• a day without earned minutes has θ.<br>`ie.theta` and `ie.theta_floor` are read on the period's first day, once per worker and period, and passed to the days through the context. |
| D2 | **Where it hooks in.** `ie_time`'s extension points are enough; `ie_time` does not change:<br>• `_ie_day_extras` gathers the ramp shares and the earned minutes booked on their own date;<br>• `_ie_finish_day`, after `super()`, computes `theta_day`, `tm`, `em_unpaid` and the ramp lines' values from the day's final figures;<br>• `_ie_write_day` takes the ramp lines out of the values, calls `super()` and writes the lines when they differ. |
| D3 | **Ramp lines** (`ie.worker.day.ramp`): one per run day with r < 1 behind the day, so that a worker's bar can be explained. `share` = the run day's part of `em_gross`. `allowance` (P2) = the day's (θ − θ_day) × NAM, split over its lines by share × (1 − r), so the lines add up to what the day was given, the floor included. |
| D4 | **Earned above paid time** (P1; spec §5.1): `em_unpaid` = max(0, the day's production earned minutes booked on their own date − `paid_minutes`) when the day is final (`provisional` false); else 0. It covers a missing record (all of the output), one that is too short, and overtime not approved. Late credits and repairs are left out. Nothing is deducted. |
| D5 | **Leeway** (spec §10.1), one `ie.worker.period.family` per family with earned minutes in the period:<br>• `em_period` = Σ `em_gross` of the worker's day lines in the period; `em_before` = the same over all days before the period's first day, closed periods and repairs included;<br>• `proven` = the family is in the record's own `proven_family_ids`; `skill_evaluated` as the family is now;<br>• `leeway` = (`ie.k_learn` − 1) × min(`em_period`, max(0, `ie.leeway_cap` − `em_before`)) when skill-evaluated and not proven; else 0.<br>The cap never resets, also not after inactivity. Deductions do not lower the leeway: it is on gross minutes. |
| D6 | **The monthly figures** (technical design §9.3), written on `ie.worker.period` by `_ie_refresh_figures()`:<br>• **When:** `ie.worker.day._ie_rebuild_worker`, after `super()` (which includes `ie_skill`'s record), for each rebuilt period, the earlier first. So every night, on *Recompute Period* and in the close, whose rebuild covers only the closing period and keeps its error handling.<br>• **From** the stored worker-days, by one grouped query per worker and period; only differences are written.<br>• **A record without worker-days** gets zeros: a grade set by hand before the first credit, or a worker whose credits were moved away.<br>• **Closed periods** are never refreshed.<br>• **An open month** is to date: worker-days stop at yesterday. |
| D7 | **Excess** = max(0, IM − TM) over the month, never per day (TC-INC-09). IM = `em_net` + `leeway`. No multiplier (DEC-30), no eligibility flag (DEC-39), no money. |
| D8 | **Ratios.** `m1`, `m2`, `m3` on the record and `theta_day` on the day are percentages; grouped, each is a ratio of sums, through `_read_group_select` as `ie_time` does (its D11). `theta_day` grouped = Σ TM ÷ Σ NAM. |
| D9 | **Payroll's read** (TD-49): `hr.employee.ie_period_record(date)`, for one employee, with the caller's own rights (payroll officers are IE users):<br>• no IE start date in the employee's company, or a date before it: an empty record;<br>• the month is not closed, or has no period yet: `UserError`, *IE period %(period)s is not closed.*;<br>• closed: the worker's record, or an empty one when the worker has none, whose figures read as 0.<br>`payable` is false in shadow mode; the figures are the same. What payroll does with them is payroll's design. |
| D10 | **Runs against their curve** (P3), a query (`_table_query`, so that no database view blocks later column changes) with a row per run day, worker and family:<br>• `em` = the production credits of the run booked on that day; `nam` = the worker-day's NAM × `em` ÷ its `em_gross`, the same share as in θ;<br>• `efficiency` = Σ `em` ÷ Σ `nam`, over days with available time: output on a day without paid minutes counts in `em` only; `curve` = r, weighted by `nam`;<br>• `proven`, from the month's family line, so that learners can be left out when curves are tuned, as spec §14.2 asks.<br>Run days after the curve's last day are included: they give the efficiency the ramp days are compared with.<br>• **Line and style efficiency** (function map 8.13) reads the same rows by line, product type, style and month.<br>• **Product type** (Peter, 2026-12-23) is the style's `ie_product_type_id` as it is now, here and on the ramp lines: how a line does on a kind of garment, before it takes a new style of that kind.<br>• **Not the line efficiency M4,** which counts whole worker-days on the day's line, days without output included (*Worker-Days*). |
| D11 | **Ramp days against normal days** (spec §14.3). A ramp day runs at a lower efficiency by design, so the two are compared through *Net against Threshold* = Σ `em_net` ÷ Σ `tm`: over 100% is above the bar on both. The leeway is monthly and is not in it. |
| D12 | **Read only for everyone,** like `ie_skill`'s models: the rebuild writes with elevated rights. |
| D13 | **The worker's monthly sheet** (function map 8.14; Peter, 2026-12-24): one A4 page per monthly record, in Vietnamese, printed by IE users from one or several records.<br>• **Content:** company, month, name, department, the line with most of the worker's available time, the grade; time (paid, each grant by code, time counted); output (made, less defects, plus leeway, counted); result (threshold in minutes and as a share of the time, excess, or what was missing); the families with their skill at the start of the month and leeway.<br>• **Notes** when they apply: provisional up to the last worker-day; trial period, not used for a bonus; days whose attendance looks short, while the month is open; the lower threshold on ramp days.<br>• **Left out:** money, single days, and the worker's badge, which signs scans.<br>• **Wording** is written in the template, as on the VN vouchers. Names of codes and families print in Vietnamese when translated, else in English. |

## Folder structure

```
ie_incentive/
├── __init__.py, __manifest__.py
├── models/
│   ├── __init__.py
│   ├── ie_worker_day.py
│   ├── ie_worker_day_ramp.py
│   ├── ie_production_run.py
│   ├── ie_period.py
│   ├── ie_worker_period.py               (step 2)
│   ├── ie_worker_period_family.py        (step 2)
│   ├── hr_employee.py                    (step 2)
│   └── ie_run_observation.py             (step 3)
├── security/
│   ├── ir.model.access.csv
│   └── ie_incentive_security.xml
├── views/
│   ├── ie_worker_day_views.xml
│   ├── ie_period_views.xml
│   ├── ie_worker_period_views.xml        (step 2)
│   ├── ie_incentive_report_views.xml     (step 3)
│   └── ie_incentive_menus.xml
├── report/                               (step 4)
│   ├── ie_worker_sheet_report.xml
│   └── ie_worker_sheet_templates.xml
├── tests/
│   ├── __init__.py
│   ├── common.py
│   ├── test_threshold.py
│   ├── test_monthly_record.py            (step 2)
│   ├── test_reports.py                   (step 3)
│   └── test_worker_sheet.py              (step 4)
└── readme/
    ├── DESCRIPTION.md
    └── USAGE.md
```

## Manifest

| Key | Value |
|---|---|
| `name` | `IE Incentive` |
| `summary` | `Industrial engineering bonus: thresholds with ramp-up, learner leeway and the monthly excess minutes payroll reads` |
| `version` | `18.0.1.0.0`; `18.0.2.0.0`; `18.0.3.0.0`; `18.0.4.0.0` |
| `author`, `website`, `license`, `category` | `1-Aria`, `https://github.com/1-Aria/odoo-qms-pms`, `AGPL-3`, `Manufacturing/Manufacturing` |
| `depends` | `ie_skill` |
| `data` | the security files, the report files (step 4), then the views in the order of the folder tree, menus last |

## Access

| Model | IE user |
|---|---|
| `ie.worker.day.ramp`, `ie.worker.period.family`, `ie.run.observation` | read |

- No other group gets rights; `ie_time` and `ie_skill` already give the IE user read access to worker-days and monthly records.
- **Multi-company:** a global rule `[('company_id', 'in', company_ids)]` on the three models.

## Models

### `ie.worker.day` (inherited) — `models/ie_worker_day.py`

| Field | Type | Notes |
|---|---|---|
| `theta_day` | Float `(16, 4)` | *Threshold %*, readonly, `aggregator="avg"` (D8) |
| `tm` | Float `(16, 4)` | *Threshold Minutes*, readonly |
| `em_unpaid` | Float `(16, 4)` | *Earned above Paid Time*, readonly (D4) |
| `ramp_line_ids` | One2many `ie.worker.day.ramp` | readonly |
| `ramp_day` | Boolean | *Ramp Day*, readonly; step 3; written by the rebuild: the day has ramp lines |
| `on_threshold` | Float `(16, 4)` | step 3; *Net against Threshold %*, stored compute `em_net` ÷ `tm`, `aggregator="avg"` (D11) |

Methods: `_ie_rebuild_period` (the two parameters into the context), `_ie_day_extras`, `_ie_finish_day`, `_ie_write_day`,
`_ie_day_float_fields` (the three floats), `_read_group_select` (D8); `_ie_theta(theta, floor, shares)`: the pure formula of
D1; step 2: `_ie_rebuild_worker` (D6).

### `ie.worker.day.ramp` — `models/ie_worker_day_ramp.py`

*Worker-Day Ramp Line*, `_order` `day_id, run_id, day_number`. Every field readonly.

| Field | Type | Notes |
|---|---|---|
| `day_id` | Many2one `ie.worker.day` | required, `index=True`, `ondelete="cascade"` |
| `run_id` | Many2one `ie.production.run` | *Run*, required, `index=True`, `ondelete="cascade"` |
| `day_number` | Integer | *Run Day* |
| `r` | Float `(16, 4)` | *Ramp Share* |
| `share` | Float `(16, 4)` | *Share of Output %* |
| `allowance` | Float `(16, 4)` | *Ramp Allowance*, minutes (D3) |
| `employee_id`, `date`, `period_id`, `company_id` | related to the day | stored |
| `line_id`, `product_tmpl_id`, `product_type_id` (step 3), `ramp_class` | related to the run | stored; `line_id` is the run's line, not the worker-day's |

SQL constraint: unique (`day_id`, `run_id`, `day_number`).

A run that a rebuild deletes takes its lines with it; the same rebuild writes the days again. Runs of closed periods are never
deleted, so closed days keep their lines.

### `ie.production.run` (inherited) — `models/ie_production_run.py`

`_ie_apply_curve()`: after `super()`, triggers the worker-day rebuild (`ie_time`'s job), so an override reaches the threshold
in a few minutes.

### `ie.period` (inherited) — `models/ie_period.py`

| Field | Type | Notes |
|---|---|---|
| `ie_unpaid_count` | Integer | *Days with Paid Time to Check*; compute, not stored: the period's worker-days with `em_unpaid` > 0 |

`action_ie_unpaid()`: opens those days.

### `ie.worker.period` (inherited, step 2) — `models/ie_worker_period.py`

Every field readonly, minutes as Float `(16, 2)`.

| Field | Label | Value |
|---|---|---|
| `paid_minutes`, `os_minutes`, `nam` | *Paid*, *Off-Standard*, *NAM* | Σ of the worker-days |
| `os_by_code` | – | Json `{code: minutes}`, from the days' off-standard lines |
| `os_summary` | *Off-Standard by Code* | Char, computed from it for the screen |
| `em_gross`, `dd`, `em_net` | *Earned (Gross)*, *Deductions*, *Earned (Net)* | Σ of the worker-days |
| `leeway` | *Leeway* | Σ of the family lines |
| `im` | *Incentive Minutes* | `em_net` + `leeway` |
| `tm` | *Threshold Minutes* | Σ of the worker-days |
| `excess` | *Excess Minutes* | max(0, `im` − `tm`) |
| `em_unpaid` | *Earned above Paid Time* | Σ of the worker-days (D4) |
| `m1`, `m2`, `m3` | *M1 Efficiency %*, *M2 Incentive %*, *M3 Overall %* | stored compute: `em_net` ÷ `nam`, `im` ÷ `nam`, `em_gross` ÷ `paid_minutes`; 0 without a denominator |
| `mode` | *Mode* | related `period_id.mode`, stored |
| `payable` | *Payable* | stored compute: `mode` is live |
| `family_figure_ids` | *Families* | One2many `ie.worker.period.family` |
| `above_threshold` | *Above Threshold %* | step 3; stored compute: 100 when `excess` > 0, else 0, `aggregator="avg"`: grouped, the share of workers |

Methods: `_ie_refresh_figures()` (D6, D7); `_ie_family_figures()` (D5), the lines' values; `_ie_write_families(families)`; `_read_group_select` (D8); step 4: `_ie_sheet_values()` (D13).

### `ie.worker.period.family` (step 2) — `models/ie_worker_period_family.py`

*Worker Month Family*, `_order` `worker_period_id, family_id`. Every field readonly.

| Field | Type | Notes |
|---|---|---|
| `worker_period_id` | Many2one `ie.worker.period` | required, `index=True`, `ondelete="cascade"` |
| `family_id` | Many2one `ie.family` | required, `ondelete="restrict"` |
| `skill_evaluated`, `proven` | Boolean | snapshots (D5) |
| `em_period` | Float `(16, 4)` | *Earned this Month* |
| `em_before` | Float `(16, 4)` | *Earned Before* |
| `leeway` | Float `(16, 4)` | |
| `employee_id`, `period_id`, `company_id` | related to the record | stored |

SQL constraint: unique (`worker_period_id`, `family_id`).

### `hr.employee` (inherited, step 2) — `models/hr_employee.py`

`ie_period_record(date)` (D9).

### `ie.run.observation` (step 3) — `models/ie_run_observation.py`

*Run Efficiency*, `_auto = False`, a query (D10), `_order` `date desc, id`; a row's id is its first credit's: `run_id`, `line_id`, `product_tmpl_id`, `product_type_id`, `familiarity`, `ramp_class`,
`date`, `day_number`, `employee_id`, `family_id`, `proven`, `em`, `nam`, `efficiency` and `curve` (percentages, `aggregator="avg"`,
grouped as in D10 through `_read_group_select`), `company_id`.

## Views and menus

| File | Content |
|---|---|
| `views/ie_worker_day_views.xml` | Worker-day list: `theta_day` and `tm`, shown; `em_unpaid`, optional. Form: threshold, threshold minutes, earned above paid time when there is any, and a page *Ramp* with the ramp lines. Search: *Ramp Days*, *Earned above Paid Time*. The action *Paid Time to Check*, with a list of its own: date, worker, line, paid minutes, production minutes, minutes above |
| `views/ie_period_views.xml` | Period form: a notice with `ie_unpaid_count` and a button to the list, when it is not 0 and the period is not closed |
| `views/ie_worker_period_views.xml` | Step 2. *Worker Grades'* form gets a page *Bonus* (time, output, threshold, excess, metrics, mode, payable) and a page *Families* (the lines behind the leeway). A list of its own for *Monthly Records*: period, worker, paid, off-standard, NAM, gross, deductions, net, leeway, threshold minutes, excess, M1, M2, grade, payable, with totals. Search: *Above Threshold*, *Payable*, *Graded* (G2 and above), *Earned above Paid Time* |
| `views/ie_incentive_report_views.xml` | Step 3. Pivots and graphs: *Incentive Health* (monthly records by period and grade: excess, above threshold, M2), *Ramp Days* (worker-days, ramp day against normal day, by month: NAM, M1, threshold, net against threshold), *Ramp Allowance* (ramp lines by line and product type, by month), *Runs against Curve* (run days in rows, ramp class in columns: efficiency, curve; filters *Proven Families*, *New*, *Return*), *Line and Style Efficiency* (the same rows by line and product type, by month; by style through *Group By*; a graph by week) |
| `views/ie_incentive_menus.xml` | *Industrial Engineering → Bonus* (sequence 19): *Monthly Records* (step 2), *Paid Time to Check*. *Reporting* (step 3): *Incentive Health* 50, *Ramp Days* 60, *Ramp Allowance* 70, *Runs against Curve* 80, *Line and Style Efficiency* 90 |
| `report/ie_worker_sheet_report.xml` | Step 4. *Worker's Monthly Sheet*, a PDF bound to `ie.worker.period`, for IE users; its own A4 paper format, margins 12 mm |
| `report/ie_worker_sheet_templates.xml` | Step 4. One page per record, without the company letterhead, in DejaVu Sans; the English of each label in comments |

All lists and forms carry `create="0" edit="0" delete="0"`.

## Tests

All classes are `@tagged("post_install", "-at_install")`.

### `tests/common.py` — `IeIncentiveCommon(IeSkillCommon)`

The style has class R2. IE starts on 1 September 2026, so runs from 30 November on take their class. Helpers: `_run(line)`;
`_override(run, ramp class)`, as an IE engineer; `_ramp(day)`, the day's ramp lines as tuples. Step 2: `_month(worker, families,
paid, grants, …)`, worker-days written directly, for the calculated cases.

### Step 1: `tests/test_threshold.py`

| Test | Asserts |
|---|---|
| `test_theta_formula` | TC-INC-07: the seven bars, on `_ie_theta` |
| `test_ramp_day` | credits on an R2 run's day 1: 35.0%, `tm`, one ramp line with day, r and share; an established day: 70% and no line; both grouped: Σ TM ÷ Σ NAM |
| `test_mixed_day` | half the output on the run, half on another style: 52.5%; a passed repair in the day counts at r = 1 |
| `test_day_without_output` | paid, no credits: 70% |
| `test_late_credits` | TC-CO-07: 38.5% for the late credit at day 2's r; 70% without a run day; two late credits from two days of one run give two lines |
| `test_allowance` | the lines add up to (θ − θ_day) × NAM, with one run, two runs and the floor |
| `test_override` | an override changes the bar after a rebuild, and triggers it |
| `test_parameter_dates` | TC-INC-10: θ 0.72 from 1 December applies to December; a version of the 15th from January |
| `test_unpaid` | TC-INC-13: output without attendance on a final day: `em_unpaid`, the period's count and list; the difference with too little attendance; 0 on a provisional day, for a repair, and once attendance is there. A late credit: in `test_late_credits` |

### Step 2: `tests/test_monthly_record.py`

| Test | Asserts |
|---|---|
| `test_worked_example` | TC-INC-01: every figure, X = 899 |
| `test_overtime_month` | TC-INC-02, TC-PAY-01: X = 1,168.00, off-standard by code |
| `test_learner` | TC-INC-03: leeway 480, X = 858 |
| `test_below_threshold` | TC-INC-04: X = 0, the grade G4 still there |
| `test_leeway_carries` | TC-INC-05: 80 with 2,000 before; 0 with 2,400; not reset by inactivity |
| `test_who_gets_leeway` | TC-INC-12: proven, not skill-evaluated, not proven; a family proven at a close loses it from the next month |
| `test_changeovers` | TC-INC-08: the ramp column, X = 1,028.8 |
| `test_excess_is_monthly` | TC-INC-09: 28, not 114 |
| `test_refresh` | real credits and attendance: the rebuild writes the record; a second run writes nothing; credits moved away leave zeros |
| `test_close_freezes` | TC-PER-01, TC-PER-02, TC-INC-11: the close leaves final figures, *payable* false in shadow and true in live; a later rebuild does not change them |
| `test_payroll_read` | TC-PAY-02: refused while open and while closing; the record after the close; empty for a worker without one and before the start date; readable by an IE user without other rights |
| `test_line_reconciliation` | TC-MET-03: the pooled ratios and the identity M3 = M4 × (1 − M5) |

### Step 3: `tests/test_reports.py`

| Test | Asserts |
|---|---|
| `test_grouped_ratios` | M2, threshold and net against threshold grouped as ratios of sums |
| `test_above_threshold` | the share of graded workers with excess |
| `test_ramp_days` | ramp and normal days separated; net against threshold on each; the ramp allowance by product type and line; the flag after an override |
| `test_run_observation` | efficiency per run day against r; a worker on two runs in a day split by output; learners left out by *proven*; output without paid time left out of the efficiency; by product type; read as an IE user |

### Step 4: `tests/test_worker_sheet.py`

| Test | Asserts |
|---|---|
| `test_sheet_figures` | TC-INC-01's figures in Vietnamese number format, name, month, department, line and grade; the families' states; rendered as an IE user |
| `test_sheet_notes` | the provisional and trial notes, the attendance note; none of them on a closed live month |
| `test_sheet_batch` | three workers, three sheets: what is missing below the threshold, the ramp note, a family not evaluated, a worker without work |

**Checked by hand:** the screens, as an IE user and as an IE manager; the sheet's PDF, one page, its wording.

## Readme

| File | Content |
|---|---|
| `readme/DESCRIPTION.md` | The bonus part of industrial engineering: a threshold per worker-day, lower while a line learns a new style; extra credit for workers learning a family; and, per month, the minutes earned above the threshold. No money: payroll decides what they are worth |
| `readme/USAGE.md` | *Bonus → Monthly Records* shows each worker's month, up to yesterday while the month is open. Before closing a month, look at *Paid Time to Check*: on these days a worker earned more minutes than they were paid for, so the bonus is too high. Correct the attendance, approve the overtime, or move the credit. In shadow mode the figures are complete but not payable. Payroll reads closed months only |

# ie_base

Industrial engineering base, part 3 of the IE-MES suite:
- IE's master data in timeSSD's shape: machine types, families on one machine type, methods with dated SAM
  versions, product types;
- IE fields on BoM operations, styles, variants and work centres;
- the IE start date, periods and the close framework;
- IE's dated parameters, read strictly through `base_time_parameter_strict`;
- the booking and enrichment of `mes.credit`, and the refusal of changes in closed periods;
- production runs and their ramp;
- the IE groups.

Design: `docs/IE-MES/IE_Technical_Design_v1.0.md` §5, §10 (TD-54, TD-58, TD-61, TD-65, TD-69 to TD-75); business
rules: `docs/IE-MES/IE_Business_Logic_Spec_v1.1.md` §3, §4.3–4.5, §8, §11, §12 (DEC-13 amended, DEC-38, DEC-40,
DEC-41); expected results: `docs/IE-MES/IE_Acceptance_Test_Cases_v1.1.md` (TC-EM-07, TC-EM-09, TC-CAP-06,
TC-PER-03, TC-CO-01 to 07).

## Steps

| # | Scope | Status | Result |
|---|---|---|---|
| 1 | Groups and access. Machine types, families, methods, SAM versions (frozen in closed periods), product types. Methods on BoM operations with operation times following the SAM; ramp class and product type on styles; garment SAM on variants; the line flag and warning on work centres. The company's IE start date; periods created ahead, closed dates, the booking rule; the *Start IE* wizard creating periods and parameters; the parameter access rules and menu; the daily job. Tests | done | 2026-12-16, `-i ie_base` with tests: `exit=0`, 23 post-tests (master data 9, periods 5, start 4, access 5). Then `-u mes_capture` with tests: 98 post-tests (`mes_capture` 75, `ie_base` 23), `exit=0`: `mes_capture`'s suite passes with `ie_base` installed. One bug found while coding and fixed before the run: `_ie_refresh_operation_times()` on an empty recordset refreshed every method's operations. UI checked by Peter as IE manager, engineer (with MRP administrator), IE user and payroll manager with IE manager. Found: the variant form a template's *Variants* button opens (`product.product_variant_easy_edit_view`) lacked the garment SAM; added there (18.0.1.0.1). A user in both groups sees IE and payroll parameters in OCA's parameter menu (which payroll's menu uses) and only IE's in IE's menu |
| 2 | Requires `mes_capture` step 2.1 (concurrency failures retried). IE fields on credits: booking at creation and when the credit date changes, the enrichment flag and job, the change hook, the IE credit lists. The close: checks, the lock, the close job and its rollback. The daily job books waiting credits. Tests | done | 2026-12-16, `-u mes_capture` with tests: `exit=0`, 118 post-tests (`mes_capture` 77, `ie_base` 41: step 1's 23, booking 8, enrichment 6, close 4), no failures. Before the UI check, `ie_to_enrich` got the label *Waiting*. UI checked by Peter on the test instance (IE started 2026-12-01): a waiting credit of 14 December booked by *Start IE*; an operation given a method re-enriches its credit; a credit by hand booked and enriched; a new SAM version re-rates the open period and the operation's duration; a credit moved in the open period; *Close* on December refused as not ended; an IE user without manufacturing rights opens credits and sees no *Close*. The full close is covered by the tests only: no period on the instance has ended |
| 3 | Production runs and run days: the builder per line (difficulty, familiarity, the start window, late credits), overrides, the runs' screens and reports; the enrichment job and the close build runs. Checked against steps 1–2 before coding (2026-12-17): the builder counts only `closed` periods as closed, a rebuild reaches back to a credit's previous run, a run kept across `date_from` is reset. Tests (12) | done | 2026-12-17, `-u mes_capture` with tests: `exit=0`, 130 post-tests (`mes_capture` 77, `ie_base` 53), no failures. UI checked by Peter on the test instance: a style's ramp class change rebuilt its credits' run (Chuyền Đời, 14 and 16 December, *Start*, R0); an engineer's override to R2 (ramp shares 0.5, 0.6875, tracked in the chatter); the override kept when a new credit added day 3 (0.875); the class-mix pivot and filters; an IE user reads runs without *Override Ramp*. Familiarity bands, late credits and closed periods are covered by the tests only |
| 3.1 | The style class fixed on a run when it is created (a reused record keeps its own); a style's ramp class change flags nothing; *Ramp Class* and *Product Type* tracked on the style. TD-75 amended (Peter, 2026-12-17). Tests (2) | done | 2026-12-17. First run: 132 post-tests, 1 failure, `test_style_class_tracked`: the style's creation in `setUpClass` had parked a tracking discard that no precommit had cleared; the test now runs precommit before and after the write. The log also showed `ie_product_type_id` and core's `type` sharing the label *Product Type*; relabelled *IE Product Type*. Second run: `exit=0`, 132 post-tests (`mes_capture` 77, `ie_base` 55), no failures. UI checked by Peter: the style's class change logged in its chatter, *IE Product Type* shown, the running run unchanged |
| 3.2 | `ie.leader_grant_limit` dropped from the parameter catalogue (`IE_PARAMETERS`): grants are decided by approval, with no leader limit (spec DEC-31 revised, TD-77, 2026-12-18). Delivered with `ie_time` step 1.1. No new tests: `test_start` reads the catalogue | done | 2026-12-18, with `ie_time` step 1.1: 149 post-tests, `ie_base` 55, no failures |
| 3.3 | **For repairs and skill** (TD-82, TD-83, 2026-12-22), on `mes_capture` step 2.2. **Runs from production credits only:** `PRODUCTION_CREDIT` adds `kind = 'production'`, and so does every search that gives credits a run (the run days' credits, `_ie_link_late_credits`): a repair credit adds no production day and takes no run, so it counts at r = 1 (spec §8.4). **The catalogue:** `ie.inactive_days` (*Inactivity (days)*, integer, `180`) replaces `ie.fails_to_lose` and `ie.lapse_days` in `IE_PARAMETERS`; parameters already created stay, unused. `18.0.3.3.0`. Tests (2): `test_repair_credit_no_run` (a repair credit with a method on a run day neither adds a day nor takes the run), and `test_start`'s catalogue assertion reading `ie.inactive_days` | done | 2026-12-22. First `-u mes_capture` with tests: 246 post-tests, 3 failures, all in `ie_quality`'s repair-credit refresh (fixed: it skips credits without lines, and the rebuild also refreshes the repair credits of its periods' defects). Then `-u ie_time`: `exit=0`, 101 post-tests; `-u qms_quality_control`: `exit=0`, 154 post-tests. The migration deleted the four test repairs |
| 3.4 | `ie.inactive_days` starts at `365` instead of `180` (spec §9.7, Peter 2026-12-23). Parameters already created keep their value. `18.0.3.4.0`. No new test | done 2026-12-23 | Installed with `ie_skill` step 1 |

## Technical design decisions this module settles

| TD | Subject | As built here |
|---|---|---|
| TD-61 | Parameters through `base_time_parameter_strict` | Agreed 2026-12-15. D9, D10 |
| TD-65 | Ramp class on the product template | Agreed 2026-12-15. D4 |
| TD-70 | Booking at creation, refusal by booking period | D12, D13 |
| TD-71 | Enrichment by a flag | D14 |
| TD-72 | Start date, periods ahead, closed dates | D6, D7, D8 |
| TD-73 | Fields and access corrected against the code | D1, D2, D5 |
| TD-74 | Operation times, line warning | D3, D5 |
| TD-75 | Runs | D17 to D20 |

## Divergences from the design

Against technical design §5 as of 2026-12-16:
- **The start action** is a menu item, *Industrial Engineering → Configuration → Start IE*, not a button in
  *Settings*: the Settings app needs *Administration* rights, which IE managers need not hold (D8).
- **The start date is set once.** TD-72 allows changing it until a period closes; changing it would have to
  delete or create periods and rebook credits. Set once is simpler and enough (D8).
- **The IE groups show as checkboxes** on the user form, not a selection: line leader and engineer both imply
  IE user and neither implies the other, so the category is not one chain
  (`odoo/odoo/addons/base/models/res_users.py:1843-1858`) (D1).
- **IE's credit screens** are views of `mes.credit` of their own, without the MO: an IE user need not read
  `mrp.production` (D15).

## Decisions

| # | Decision |
|---|---|
| D1 | **Groups** (technical design §5.1).<br>• **Category** `module_category_industrial_engineering`, *Industrial Engineering*, parent `base.module_category_manufacturing`.<br>• **Groups:** `group_ie_user` (implies `base.group_user`), `group_ie_line_leader` and `group_ie_engineer` (each implies `group_ie_user`), `group_ie_manager` (implies engineer and line leader).<br>• **IE engineers are MRP administrators** (Peter, 2026-12-15): methods on operations, ramp classes and product types on styles, sections and work-centre flags are edited with MRP's rights. The module adds no write access on core models or on `mes.section`.<br>• **IE users read capture data:** read access to `mes.credit`, `mes.bundle`, `mrp.routing.workcenter`, `mrp.workcenter`. `mes_capture`'s company rules apply. |
| D2 | **Master data.** Shared by companies (no `company_id`). Codes unique per table. Families carry a code (TD-73). A method's machine type is its family's (related, stored). A machine type's `skill_evaluated` is a stored compute from its complexity, editable, recomputed when the complexity changes. Credits copy no grade or skill flag from the family (TD-73). |
| D3 | **SAM versions and operation times.**<br>• `ie.method._ie_sam_at(date)`: the version with the latest `date_from ≤ date`.<br>• **Frozen in closed periods** (spec DEC-41, TD-72): create, write and unlink are refused when the version's `date_from`, old or new, is a closed date for any company with a start date (D7).<br>• **Operation times** (v0.4 TD-12, TD-74): an operation whose method is set or changed gets `time_mode = "manual"` and `time_cycle_manual` = the method's current SAM, when that is positive. A version's create, write or unlink, and the daily job, bring every active operation of the method in line; those writes carry `tracking_disable`, so operations (a `mail.thread`, `odoo/addons/mrp/models/mrp_routing.py:12`) get no chatter message for them. `mrp_bom_conversion_cost` reads the BoM's own minutes (`addons/mrp_bom_conversion_cost/models/mrp_production.py:37-52`), not operation times. |
| D4 | **Styles.** `product.template.ie_ramp_class` (R1–R3, empty = the default class) and `ie_product_type_id`, both tracked in the style's chatter (step 3.1). The ramp class is the difficulty of runs that start afterwards; a running run changes only through the override. A template is the style; the style numbers it names share its BoM (Peter, 2026-12-15). |
| D5 | **Variants and lines.**<br>• `product.product.ie_garment_sam` (non-stored, computed with elevated rights: `_bom_find` searches BoMs as the user, `odoo/addons/mrp/models/mrp_bom.py:377`, and only MRP and Inventory users read them): Σ the current SAM of the operations with a method of the variant's BoM (`mrp.bom._bom_find`, `odoo/addons/mrp/models/mrp_bom.py:362`) that apply to it (`_skip_operation_line`, `odoo/addons/mrp/models/mrp_routing.py:167-179`). Shown on the variant form.<br>• `mrp.workcenter.ie_is_line` marks a sewing line; `ie_config_warning` (non-stored) lists, for lines, `costs_hour ≠ 0` (fit-gap R2, TD-64), `default_capacity ≠ 1` and product capacities (`capacity_ids`) (fit-gap R1, TD-74). A banner; it blocks nothing. |
| D6 | **Periods** (`ie.period`, TD-72).<br>• One per company and calendar month, unique `(company_id, date_from)`.<br>• **Created ahead, never on demand:** `_ie_ensure_periods(company)` creates every missing month from the start date to the month after today. The start wizard and the daily job call it. Booking never creates a period.<br>• **Mode** read-only: `ie.mode` on `date_from`, set at creation and refreshed by the daily job while open; final at close. A missing parameter leaves the mode as it is and logs a warning. |
| D7 | **Closed dates and booking** (TD-70, TD-72).<br>• **Today** for a company: the local date in its calendar's time zone (`company.resource_calendar_id.tz`, UTC when empty), as `mes.credit._mes_local_date`.<br>• `_ie_closed_through(company)`: the latest `date_to` of the company's `closing` or `closed` periods, else False. A date up to it is closed.<br>• `_ie_booking(date, company)` returns `(booking date, period)`, or `(False, empty)`:<br>&nbsp;&nbsp;– no start date, `date` before it, or `date` after today: nothing;<br>&nbsp;&nbsp;– `date` closed: the first open period and its first day;<br>&nbsp;&nbsp;– otherwise `date` and its period; nothing when that period does not exist yet.<br>• **Lock:** the period chosen is locked `FOR SHARE` before its state is trusted, so a booking and the close button wait for each other (D16). |
| D8 | **Start IE** (`ie.start`, TD-72, spec DEC-40).<br>• For IE managers, for the current company, from *Industrial Engineering → Configuration → Start IE*.<br>• **The first time** it takes the start date, which must be the first day of a month, and writes `res.company.ie_start_date`. Once set, the date is shown read-only and never changes.<br>• **Every time** it creates the missing IE parameters (D9), dated on the start date, never changing an existing one; then the periods (D6); step 2: then it books the company's waiting credits (D12).<br>• **Not at install:** OCA's company rule hides parameters without a company (`oca/server-tools/base_time_parameter/security/security.xml:6-13`), seeding must not fail an install, and IE is switched on per company. |
| D9 | **The parameter catalogue** (technical design §5.5): `ie.mode` (string, `shadow`), `ie.theta` (0.70), `ie.theta_floor` (0.30), `ie.k_def` (1.0), `ie.k_learn` (1.20), `ie.leeway_cap` (2400), `ie.eff_min` (0.80), `ie.dr_max` (0.015), `ie.min_volume` (600), `ie.window_days` (integer 60), `ie.inactive_days` (integer 365, 180 until step 3.4; from step 3.3, in place of `ie.fails_to_lose` (2) and `ie.lapse_days` (180)), `ie.grades` (json), `ie.ramp_curves` (json, with R0 for overrides), `ie.default_class` (string `R1`), `ie.repeat_days` (integer 90), `ie.return_days` (integer 365), `ie.run_break_days` (integer 2), `ie.bundle_cap` (3.0), `ie.combined_gap_min` (2.0). `ie.leader_grant_limit` (60) was in the catalogue until step 3.2, which drops it (TD-77); a parameter already created stays, unused. Read with `base.time.parameter._strict_get` (`addons/base_time_parameter_strict/models/base_time_parameter.py:14`). Builders cache values per run. |
| D10 | **Parameter access** (TD-61).<br>• IE managers get all rights on `base.time.parameter` and `base.time.parameter.version` (OCA grants them to `base_time_parameter.group_time_parameter` only).<br>• **Group rules:** for IE managers, `[("code", "=like", "ie.%")]` on both models (`code` is a stored related field on versions); for `group_time_parameter`, `[(1, "=", 1)]` on both, so a user in both groups still sees every parameter. Group rules are OR-ed over the user's groups that have one (`odoo/odoo/addons/base/models/ir_rule.py:142-161`).<br>• **Menu:** *Industrial Engineering → Configuration → Parameters*, OCA's views, domain `code =like 'ie.%'`. OCA's own menu sits under *Settings → Technical*. |
| D11 | **The daily job** (`ir_cron_ie_daily`): for every company with a start date, `_ie_ensure_periods`, and the mode of its open periods refreshed; every method's operation times brought in line (D3); step 2: waiting credits booked (D12). |
| D12 | **Booking credits** (step 2; TD-70).<br>• **Fields:** `ie_date`, `ie_period_id`.<br>• **At creation:** `_ie_book()` on the new credits.<br>• **When `credit_date` changes,** credits that are unbooked or booked in an open period are booked again.<br>• **Waiting credits:** `mes.credit._ie_book_waiting()` books the unbooked credits of companies with a start date whose `credit_date` is from the start date to today; the daily job and the start wizard call it. |
| D13 | **The change hook** (step 2; TD-58, TD-70). `mes.credit._mes_change_refusal()`: `super()`'s reason first; else, for a credit whose `ie_period_id` is `closing` or `closed`: *This credit is booked in closed period %(period)s.* Judging (`addons/mes_capture/models/mes_scan.py`, `_mes_judge`) and the supervisor wizard ask it before a change of worker or start, or archiving. |
| D14 | **Enrichment** (step 2; TD-71).<br>• **The flag** `ie_to_enrich`, with a partial index where true. Set by booking; by a write of `employee_id`, `operation_id`, `date_start`, `credit_date`, `qty` or `active`; on the open-period credits of a method whose versions or family change, and of an operation whose method changes. (Step 3 also flagged a style's credits when its ramp class changed; removed in step 3.1.)<br>• **The job** `mes.credit._ie_enrich(periods=None)` (every 5 minutes, `ir_cron_ie_enrich`): the flagged credits, archived included, of companies with a start date and no `closing` period (or, from the close, of the periods given). A credit booked in an open period, or in a period given, gets `ie_method_id`, `ie_family_id`, `ie_sam_version_id`, `ie_sam` (the version on its `credit_date`) and `ie_em_gross`; every flag is cleared. Step 3: then the runs of the lines touched are rebuilt (D17), each from the earliest of its credits' `credit_date` and the `date_start` of the run they were linked to: a credit can move to a later date (its start scan undone) or be archived, and its old day must leave its run. |
| D15 | **IE credit screens** (step 2). Views of `mes.credit` of the module's own: *Credits* (booked), *Without Method* (booked, active, no method), *Unbooked* (active, unbooked, of companies with a start date). Read-only; no MO field, the bundle without a link. |
| D16 | **The close** (step 2; technical design §10).<br>• **`ie.period.action_close()`**, IE managers. Checks, reported together by `_ie_close_checks()` (later modules add theirs): the period is open; its last day is before today; every earlier period of the company is closed.<br>• **Then** it locks the period row `FOR UPDATE`, writes `closing`, `closed_by` and an empty `close_message`, and triggers `ir_cron_ie_close` (`ir.cron._trigger`, `odoo/odoo/addons/base/models/ir_cron.py:644`). A sync that loses the race to the lock is retried by Odoo once `mes_capture` step 2.1 is in.<br>• **The job** `ie.period._ie_run_close()` takes the `closing` periods in date order. Each runs `_ie_close_steps()` in a savepoint (`ie_base`: enrich the period's flagged credits; later modules add their steps by inheritance), then writes `closed`, `closed_at` and the final mode. On an error the savepoint rolls back, the period returns to `open` and the error goes to `close_message`. There is no reopening. |
| D17 | **Runs, building** (step 3; TD-75, spec §8).<br>• `ie.production.run._ie_rebuild(line, date_from)`, with elevated rights, for all the line's styles. `date_from` is raised to the day after the company's last `closed` period, and to its start date; nothing before it changes. A `closing` period is built: the close builds its own period's runs, and the enrichment job never runs for a company with a closing period.<br>• **Production days:** the dates of active credits with a method on the line booked on their own date (`ie_date = credit_date`); a late credit never makes one. The styles of a day are its credits' `product_tmpl_id`.<br>• **Walk** the line's production days from `date_from`. For each style of a day: its latest run on the line starting before that day continues it when the number of the line's production days strictly between the run's `date_last` and the day is at most `ie.run_break_days` (read on that run's `date_start`); otherwise a run starts.<br>• **Keeping records:** a run starting before `date_from` keeps its record and its days before `date_from`; its `date_last` and `day_count` are reset to those days before the walk. Runs starting from `date_from` are set aside with their days deleted and are invisible to the walk's lookups; a run computed with the same line, style and `date_start` reuses its record, override and chatter included; the rest are deleted at the end. Builder writes carry `tracking_disable`. |
| D18 | **Runs, class** (step 3; spec §8.2, DEC-13).<br>• `style_class`: the style's `ie_ramp_class`, else `ie.default_class` (`class_source` `style` or `default`), read when the run is created. A record reused by a rebuild keeps its `style_class` and `class_source` (step 3.1, TD-75 amended 2026-12-17).<br>• `familiarity`, in this order: `start` when the run starts fewer than `ie.repeat_days` days after the company's start date; `repeat` when the line's latest earlier run of the style has `date_last` within `ie.repeat_days`; `return` when `earlier_runs` > 0, the line's earlier runs of the style with `date_last` within `ie.return_days`; else `new`.<br>• `ramp_class`: R0 for `start` and `repeat`; `style_class` lowered once per earlier run for `return` (R3 → R2 → R1 → R0); `style_class` for `new`. An override keeps its class.<br>• Parameters and the curve (`ie.ramp_curves[ramp_class]`) are read on `date_start`. |
| D19 | **Run days and credits** (step 3). A run day per production day of the run: `day_number` from 1, `r` = `curve[day_number − 1]`, else 1. Credits of the run's style on the line on a run day get `ie_run_id`. A late credit gets the run of its line and style that has its `credit_date` as a run day, else none. Other credits, and archived ones, get none. |
| D20 | **Overrides** (step 3). `ie.production.run.override`, for IE engineers: `ramp_class` (R0–R3) and a required reason. It writes `ramp_class`, `class_source = "override"` and `override_reason` with tracking, re-reads the curve and recomputes the run's days in open periods. Refused for a run that started on a closed date. |

## Folder structure

```
ie_base/
├── __init__.py, __manifest__.py
├── data/
│   └── ie_base_cron.xml
├── models/
│   ├── __init__.py
│   ├── base_time_parameter.py           (the catalogue)
│   ├── ie_family.py
│   ├── ie_machine_type.py
│   ├── ie_method.py
│   ├── ie_period.py
│   ├── ie_product_type.py
│   ├── ie_production_run.py             (step 3)
│   ├── ie_sam_version.py
│   ├── mes_credit.py                    (step 2)
│   ├── mrp_routing_workcenter.py
│   ├── mrp_workcenter.py
│   ├── product.py
│   └── res_company.py
├── wizards/
│   ├── __init__.py
│   ├── ie_production_run_override.py    (step 3)
│   ├── ie_production_run_override_views.xml (step 3)
│   ├── ie_start.py
│   └── ie_start_views.xml
├── security/
│   ├── ie_base_groups.xml
│   ├── ir.model.access.csv
│   └── ie_base_security.xml
├── views/
│   ├── ie_master_data_views.xml
│   ├── ie_period_views.xml
│   ├── ie_parameter_views.xml
│   ├── ie_production_run_views.xml      (step 3)
│   ├── mes_credit_views.xml             (step 2)
│   ├── mrp_routing_workcenter_views.xml
│   ├── mrp_workcenter_views.xml
│   ├── product_views.xml
│   └── ie_menus.xml
├── tests/
│   ├── __init__.py
│   ├── common.py
│   ├── test_master_data.py
│   ├── test_periods.py
│   ├── test_start.py
│   ├── test_access.py
│   ├── test_booking.py                  (step 2)
│   ├── test_enrichment.py               (step 2)
│   ├── test_close.py                    (step 2)
│   └── test_runs.py                     (step 3)
└── readme/
    ├── DESCRIPTION.md
    └── USAGE.md
```

## Manifest

| Key | Value |
|---|---|
| `name` | `IE Base` |
| `summary` | `Industrial engineering: master data and SAM, styles and lines, periods, parameters, credit booking and production runs` |
| `version` | `18.0.1.0.0`, `18.0.1.0.1` (variant form fix); step 2 `18.0.2.0.0`; step 3 `18.0.3.0.0`; step 3.1 `18.0.3.1.0`; step 3.2 `18.0.3.2.0`; step 3.3 `18.0.3.3.0` |
| `author` | `1-Aria` |
| `website` | `https://github.com/1-Aria/odoo-qms-pms` |
| `license` | `AGPL-3` |
| `category` | `Manufacturing/Manufacturing` |
| `depends` | `mes_capture`, `base_time_parameter_strict` |
| `data` | `security/ie_base_groups.xml`, `security/ir.model.access.csv`, `security/ie_base_security.xml`, `data/ie_base_cron.xml`, `wizards/ie_start_views.xml`, `views/ie_master_data_views.xml`, `views/ie_period_views.xml`, `views/ie_parameter_views.xml`, `views/mrp_routing_workcenter_views.xml`, `views/mrp_workcenter_views.xml`, `views/product_views.xml`, `views/ie_menus.xml`. Step 2 adds `views/mes_credit_views.xml` before `views/ie_menus.xml`. Step 3 adds `wizards/ie_production_run_override_views.xml` after the other wizard and `views/ie_production_run_views.xml` before `views/ie_menus.xml` |
| `installable` | `True` |

## Python packages

| File | Content |
|---|---|
| `__init__.py` | `from . import models, wizards` |
| `models/__init__.py` | `from . import base_time_parameter, ie_machine_type, ie_family, ie_method, ie_sam_version, ie_product_type, ie_period, mrp_routing_workcenter, mrp_workcenter, product, res_company`; step 2 adds `mes_credit`; step 3 adds `ie_production_run` |
| `wizards/__init__.py` | `from . import ie_start`; step 3 adds `ie_production_run_override` |
| `tests/__init__.py` | `from . import test_access, test_master_data, test_periods, test_start`; step 2 adds `test_booking, test_close, test_enrichment`; step 3 adds `test_runs` |

## Groups

`security/ie_base_groups.xml`:

| Record id | Model | Content |
|---|---|---|
| `module_category_industrial_engineering` | `ir.module.category` | `name` *Industrial Engineering*; `parent_id` `base.module_category_manufacturing`; `sequence` 30 |
| `group_ie_user` | `res.groups` | *User*; implies `base.group_user`; comment *Reads IE data: master data, credits, periods, runs and, later, the monthly records.* |
| `group_ie_line_leader` | `res.groups` | *Line Leader*; implies `group_ie_user`; comment *Grants off-standard time within the leader limit (ie_time).* |
| `group_ie_engineer` | `res.groups` | *Engineer*; implies `group_ie_user`; comment *Maintains machine types, families, methods, SAM versions and product types, and overrides run ramps. Give IE engineers Manufacturing Administrator too.* |
| `group_ie_manager` | `res.groups` | *Manager*; implies `group_ie_engineer`, `group_ie_line_leader`; comment *Starts IE, closes periods, edits IE parameters.* |

## Access

`security/ir.model.access.csv`:

| id | model | group | r | w | c | d |
|---|---|---|---|---|---|---|
| `access_ie_machine_type_user` | `model_ie_machine_type` | `group_ie_user` | 1 | 0 | 0 | 0 |
| `access_ie_machine_type_engineer` | `model_ie_machine_type` | `group_ie_engineer` | 1 | 1 | 1 | 1 |
| `access_ie_family_user` | `model_ie_family` | `group_ie_user` | 1 | 0 | 0 | 0 |
| `access_ie_family_engineer` | `model_ie_family` | `group_ie_engineer` | 1 | 1 | 1 | 1 |
| `access_ie_method_user` | `model_ie_method` | `group_ie_user` | 1 | 0 | 0 | 0 |
| `access_ie_method_engineer` | `model_ie_method` | `group_ie_engineer` | 1 | 1 | 1 | 1 |
| `access_ie_sam_version_user` | `model_ie_sam_version` | `group_ie_user` | 1 | 0 | 0 | 0 |
| `access_ie_sam_version_engineer` | `model_ie_sam_version` | `group_ie_engineer` | 1 | 1 | 1 | 1 |
| `access_ie_product_type_user` | `model_ie_product_type` | `group_ie_user` | 1 | 0 | 0 | 0 |
| `access_ie_product_type_engineer` | `model_ie_product_type` | `group_ie_engineer` | 1 | 1 | 1 | 1 |
| `access_ie_period_user` | `model_ie_period` | `group_ie_user` | 1 | 0 | 0 | 0 |
| `access_ie_period_manager` | `model_ie_period` | `group_ie_manager` | 1 | 1 | 0 | 0 |
| `access_ie_start_manager` | `model_ie_start` | `group_ie_manager` | 1 | 1 | 1 | 1 |
| `access_base_time_parameter_ie_manager` | `base_time_parameter.model_base_time_parameter` | `group_ie_manager` | 1 | 1 | 1 | 1 |
| `access_base_time_parameter_version_ie_manager` | `base_time_parameter.model_base_time_parameter_version` | `group_ie_manager` | 1 | 1 | 1 | 1 |
| `access_mrp_routing_workcenter_ie_user` | `mrp.model_mrp_routing_workcenter` | `group_ie_user` | 1 | 0 | 0 | 0 |
| `access_mrp_workcenter_ie_user` | `mrp.model_mrp_workcenter` | `group_ie_user` | 1 | 0 | 0 | 0 |
| `access_mes_bundle_ie_user` | `mes_capture.model_mes_bundle` | `group_ie_user` | 1 | 0 | 0 | 0 |
| `access_mes_credit_ie_user` (step 2) | `mes_capture.model_mes_credit` | `group_ie_user` | 1 | 0 | 0 | 0 |
| `access_ie_production_run_user` (step 3) | `model_ie_production_run` | `group_ie_user` | 1 | 0 | 0 | 0 |
| `access_ie_production_run_day_user` (step 3) | `model_ie_production_run_day` | `group_ie_user` | 1 | 0 | 0 | 0 |
| `access_ie_production_run_override_engineer` (step 3) | `model_ie_production_run_override` | `group_ie_engineer` | 1 | 1 | 1 | 1 |

Names follow the ids (`ie.machine.type user`, …).

`security/ie_base_security.xml`:
- `ie_period_company_rule`: global, `ie.period`, `[("company_id", "in", company_ids)]`.
- `ie_parameter_rule_ie_manager`: `base.time.parameter`, `groups` `group_ie_manager`, `[("code", "=like", "ie.%")]`.
- `ie_parameter_version_rule_ie_manager`: `base.time.parameter.version`, `groups` `group_ie_manager`, `[("code", "=like", "ie.%")]`.
- `ie_parameter_rule_time_parameter`: `base.time.parameter`, `groups` `base_time_parameter.group_time_parameter`, `[(1, "=", 1)]`.
- `ie_parameter_version_rule_time_parameter`: `base.time.parameter.version`, `groups` `base_time_parameter.group_time_parameter`, `[(1, "=", 1)]`.
- Step 3: `ie_production_run_company_rule`: global, `ie.production.run`, `[("company_id", "in", company_ids)]`.

## Models

### `ie.machine.type` — `models/ie_machine_type.py`

`_name = "ie.machine.type"`, `_description = "Machine Type"`, `_order = "code"`, `_rec_names_search = ["code", "name"]`

| Field | Type | Attributes |
|---|---|---|
| `code` | Char | required; help *The IE's code, as in timeSSD, e.g. LOCK1.* |
| `name` | Char | required; `translate=True` |
| `purpose` | Char | help *e.g. Sewing machine, Pressing.* |
| `complexity` | Selection | `[("automat", "Automatic"), ("semiautomat", "Semi-automatic"), ("mechanic", "Mechanic"), ("manual", "Manual")]`; required |
| `skill_evaluated` | Boolean | compute `_compute_skill_evaluated` (depends `complexity`): True for `mechanic` and `manual`; `store=True`; `readonly=False`; help *Families on this machine type are skill-evaluated: qualifications, leeway and the grade. Follows the complexity; can be changed.* |
| `family_ids` | One2many `ie.family` | inverse `machine_type_id` |
| `active` | Boolean | default `True` |

SQL constraint `code_unique`: `UNIQUE (code)`, *This machine type code already exists.* `_compute_display_name`: `"[<code>] <name>"`.

### `ie.family` — `models/ie_family.py`

`_name = "ie.family"`, `_description = "Operation Family"`, `_order = "code"`, `_rec_names_search = ["code", "name"]`

| Field | Type | Attributes |
|---|---|---|
| `code` | Char | required |
| `name` | Char | required; `translate=True`; help *e.g. Collar setting.* |
| `machine_type_id` | Many2one `ie.machine.type` | required; `ondelete="restrict"`; `index=True` |
| `grade` | Selection | `[("A", "A"), ("B", "B"), ("C", "C")]`; required; help *A: critical and precise or visible; C: not critical, hidden, low precision; B: the rest (spec §3.5).* |
| `skill_evaluated` | Boolean | `related="machine_type_id.skill_evaluated"` |
| `method_ids` | One2many `ie.method` | inverse `family_id` |
| `active` | Boolean | default `True` |

SQL constraint `code_unique`. `_compute_display_name`: `"<name> · <machine type code> · <grade>"`.

### `ie.method` — `models/ie_method.py`

`_name = "ie.method"`, `_description = "Library Method"`, `_order = "code"`, `_rec_names_search = ["code", "name"]`

| Field | Type | Attributes |
|---|---|---|
| `code` | Char | required; help *The library operation code, as in timeSSD.* |
| `name` | Char | required; `translate=True` |
| `family_id` | Many2one `ie.family` | required; `ondelete="restrict"`; `index=True` |
| `machine_type_id` | Many2one `ie.machine.type` | `related="family_id.machine_type_id"`; `store=True` |
| `grade` | Selection | `related="family_id.grade"` |
| `tst` | Float | string *TST*; `digits=(16, 4)`; for reference |
| `allowance` | Float | `digits=(16, 4)`; for reference |
| `sam_version_ids` | One2many `ie.sam.version` | inverse `method_id` |
| `sam` | Float | string *Current SAM*; `digits=(16, 4)`; non-stored compute `_compute_sam`: `_ie_sam_at(today).sam` (today = `fields.Date.context_today`) |
| `operation_ids` | One2many `mrp.routing.workcenter` | inverse `ie_method_id` |
| `operation_count` | Integer | non-stored |
| `active` | Boolean | default `True` |

SQL constraint `code_unique`. `_compute_display_name`: `"[<code>] <name>"`.

**`_ie_sam_at(date)`**: `ensure_one()`. The version of `sam_version_ids` with the latest `date_from ≤ date`, else an empty recordset.

**`_ie_refresh_operation_times()`**: nothing when `self` is empty. For the active operations of the methods in `self`, read with elevated rights and written with `tracking_disable`, each method's current SAM when positive; operations whose `time_mode` is not `manual` or whose `time_cycle_manual` differs (`float_compare`, 4 digits) are written `{"time_mode": "manual", "time_cycle_manual": sam}` (D3).

**`write(vals)`** (step 2): after `super()`, when `family_id` is in `vals`, `self._ie_flag_open_credits()`.

**`_ie_flag_open_credits()`** (step 2): the credits with `ie_method_id` in `self`, or whose operation's `ie_method_id` is in `self`, booked in an open period, read with elevated rights and `active_test=False`, get `ie_to_enrich = True`.

### `ie.sam.version` — `models/ie_sam_version.py`

`_name = "ie.sam.version"`, `_description = "SAM Version"`, `_order = "method_id, date_from desc"`

| Field | Type | Attributes |
|---|---|---|
| `method_id` | Many2one `ie.method` | required; `ondelete="cascade"`; `index=True` |
| `date_from` | Date | string *Effective From*; required |
| `sam` | Float | string *SAM*; required; `digits=(16, 4)` |
| `reason` | Selection | `[("initial", "Initial"), ("method_change", "Method or specification change"), ("standard_error", "Proven standard error")]`; required; default `"initial"` |
| `note` | Text | |

SQL constraints: `method_date_unique` `UNIQUE (method_id, date_from)`, *A method has one version per date.*; `sam_positive` `CHECK (sam > 0)`, *A SAM must be positive.* `_compute_display_name`: `"<method code> · <date_from> · <sam>"`.

**`_ie_check_open(dates)`** — `@api.model`: when any date is closed for a company with a start date (`ie.period._ie_closed_for_any(date)`) → `UserError` *SAM versions dated in a closed IE period cannot be created, changed or deleted (%(date)s). Add a new version in the open period instead.*

**`create(vals_list)`**: `_ie_check_open` on the new `date_from`s; `super()`; then `methods._ie_refresh_operation_times()`; step 2: `methods._ie_flag_open_credits()`.

**`write(vals)`**: `_ie_check_open` on the records' current `date_from` and, when given, the new one; `super()`; then as for `create`.

**`unlink()`**: `_ie_check_open` on the records' `date_from`; keeps the methods; `super()`; then as for `create`.

### `ie.product.type` — `models/ie_product_type.py`

`_name = "ie.product.type"`, `_description = "Product Type"`, `_order = "code"`, `_rec_names_search = ["code", "name"]`

| Field | Type | Attributes |
|---|---|---|
| `code` | Char | required; help *e.g. SHR.* |
| `name` | Char | required; `translate=True`; help *e.g. Shirt, Trousers.* |
| `active` | Boolean | default `True` |

SQL constraint `code_unique`. `_compute_display_name`: `"[<code>] <name>"`.

### `mrp.routing.workcenter` — `models/mrp_routing_workcenter.py`

`_inherit = "mrp.routing.workcenter"`

| Field | Type | Attributes |
|---|---|---|
| `ie_method_id` | Many2one `ie.method` | string *IE Method*; `ondelete="restrict"`; `index="btree_not_null"` |
| `ie_family_id` | Many2one `ie.family` | `related="ie_method_id.family_id"`; string *Family* |
| `ie_machine_type_id` | Many2one `ie.machine.type` | `related="ie_method_id.machine_type_id"`; string *Machine Type* |
| `ie_sam` | Float | `related="ie_method_id.sam"`; string *Current SAM* |

**`_onchange_ie_method_id()`** — `@api.onchange("ie_method_id")`: an empty `name` takes the method's name; `time_mode` and `time_cycle_manual` as D3.

**`create(vals_list)`**: for `vals` with `ie_method_id` and no `name`, `name` = the method's name. `super()`; then `records.filtered("ie_method_id").ie_method_id._ie_refresh_operation_times()`.

**`write(vals)`**: `super()`; when `ie_method_id` is in `vals`: the methods' `_ie_refresh_operation_times()`; step 2: the operations' credits booked in an open period are flagged.

### `mrp.workcenter` — `models/mrp_workcenter.py`

`_inherit = "mrp.workcenter"`

| Field | Type | Attributes |
|---|---|---|
| `ie_is_line` | Boolean | string *Sewing Line*; help *A sewing line for IE: reports, runs and the checks below.* |
| `ie_config_warning` | Char | non-stored compute `_compute_ie_config_warning` (depends `ie_is_line`, `costs_hour`, `default_capacity`, `capacity_ids`): for lines, the messages joined by a space: *Cost per hour should be 0: conversion cost values production, not work orders.* (`costs_hour`), *Capacity should be 1, so expected durations equal quantity × SAM.* (`default_capacity`), *Product capacities should be empty.* (`capacity_ids`); else False |

### `product.template`, `product.product` — `models/product.py`

`_inherit = "product.template"`

| Field | Type | Attributes |
|---|---|---|
| `ie_ramp_class` | Selection | string *Ramp Class*; `[("R1", "R1 – easy"), ("R2", "R2 – new construction"), ("R3", "R3 – hard construction or fabric")]`; `tracking=True` (step 3.1); help *The style's difficulty, for runs that start from now on. Empty: the default class. A line that made the style recently gets less ramp. To change a running run, override it.* |
| `ie_product_type_id` | Many2one `ie.product.type` | string *IE Product Type* (step 3.1: *Product Type* clashed with core's `type` label, `product/models/product_template.py`); `ondelete="restrict"`; `tracking=True` (step 3.1) |

`_inherit = "product.product"`

| Field | Type | Attributes |
|---|---|---|
| `ie_garment_sam` | Float | string *Garment SAM*; `digits=(16, 4)`; non-stored compute `_compute_ie_garment_sam` (D5), with elevated rights: `boms = self.env["mrp.bom"].sudo()._bom_find(self.sudo(), bom_type="normal", company_id=self.env.company.id)`; for each variant, Σ `op.ie_method_id.sam` over `boms[variant].operation_ids` with a method and `not op._skip_operation_line(variant)` |

### `res.company` — `models/res_company.py`

`_inherit = "res.company"`

| Field | Type | Attributes |
|---|---|---|
| `ie_start_date` | Date | string *IE Start Date*; `readonly=True`; `copy=False`; help *The first day of IE's first period. Set once by Start IE.* |

**`_ie_today()`**: `ensure_one()`. Today's date in the time zone of the company's working calendar (UTC when empty).

### `ie.period` — `models/ie_period.py`

`_name = "ie.period"`, `_description = "IE Period"`, `_order = "company_id, date_from desc"`, `_check_company_auto = True`

| Field | Type | Attributes |
|---|---|---|
| `name` | Char | compute `_compute_name` (depends `date_from`): `YYYY-MM`; `store=True` |
| `date_from` | Date | required; `readonly=True`; `index=True` |
| `date_to` | Date | required; `readonly=True` |
| `state` | Selection | `[("open", "Open"), ("closing", "Closing"), ("closed", "Closed")]`; required; default `"open"`; `readonly=True` |
| `mode` | Selection | `[("shadow", "Shadow"), ("live", "Live")]`; required; default `"shadow"`; `readonly=True` |
| `closed_by` | Many2one `res.users` | `readonly=True` (step 2) |
| `closed_at` | Datetime | `readonly=True` (step 2) |
| `close_message` | Text | `readonly=True` (step 2) |
| `company_id` | Many2one `res.company` | required; `readonly=True`; `index=True` |

SQL constraint `company_month_unique`: `UNIQUE (company_id, date_from)`, *A company has one IE period per month.*

**`_ie_mode_on(date, company)`** — `@api.model`: `_strict_get("ie.mode", date, company)`; a `UserError` is logged at `WARNING` and returns None.

**`_ie_ensure_periods(company)`** — `@api.model`, with elevated rights: nothing without `company.ie_start_date`. For each month from the start date's month to the month after `company._ie_today()`'s, creates the missing period (`date_from` its first day, `date_to` its last, `mode` from `_ie_mode_on` or `shadow`). Returns the periods created.

**`_ie_refresh_mode()`**: for the open periods in `self`, `mode` from `_ie_mode_on(date_from)` when it returns a value.

**`_ie_closed_through(company, closed_only=False)`** — `@api.model`: the latest `date_to` of the company's periods in `closing` or `closed` (only `closed` with `closed_only`, for the run builder, step 3), with elevated rights, else False.

**`_ie_closed_for_any(date)`** — `@api.model`: True when, for a company with `ie_start_date`, `date ≤ _ie_closed_through(company)`.

**`_ie_first_open(company)`** — `@api.model`: the company's open period with the lowest `date_from`.

**`_ie_lock(mode)`**: `SELECT id FROM ie_period WHERE id IN %s FOR SHARE` (`mode="share"`) or `FOR UPDATE` (`mode="update"`), then `invalidate_recordset(["state"])`.

**`_ie_booking(date, company)`** — `@api.model`, D7: returns `(date or False, period)`.
1. No `company.ie_start_date`, `date` before it, or `date` after `company._ie_today()` → `(False, empty)`.
2. `period` = the company's period with `date_from ≤ date ≤ date_to` (elevated rights). None → `(False, empty)`.
3. `period._ie_lock("share")`. `period.state == "open"` and `date` after `_ie_closed_through(company)` → `(date, period)`.
4. Otherwise `first = _ie_first_open(company)`; `first._ie_lock("share")`; `(first.date_from, first)`, or `(False, empty)` without one.

**`_ie_daily()`** — `@api.model`, the daily job (D11): for each company with `ie_start_date`, `_ie_ensure_periods(company)` and its open periods' `_ie_refresh_mode()`; then `ie.method.search([])._ie_refresh_operation_times()`; step 2: `mes.credit._ie_book_waiting()`.

**Step 2 adds:**

**`action_close()`**: `ensure_one()`; `check_access("write")`. `errors = self._ie_close_checks()`; any → `UserError` with the messages, one per line. Then `_ie_lock("update")`; writes `state="closing"`, `closed_by=uid`, `close_message=False`; `self.env.ref("ie_base.ir_cron_ie_close")._trigger()`.

**`_ie_close_checks()`**: a list of messages: *The period is not open.*; *The period has not ended yet.* (`date_to ≥ company._ie_today()`); *Earlier periods are not closed: %(periods)s.* (any earlier period of the company not `closed`). Later modules extend the list.

**`_ie_run_close()`** — `@api.model`, the close job (D16): for each `closing` period, ordered by `company_id, date_from`: in a savepoint, `period._ie_close_steps()`, then `write({"state": "closed", "closed_at": now, "mode": _ie_mode_on(date_from) or mode})`. An exception is logged (`_logger.exception`), and after the savepoint's rollback the period is written `state="open"`, `close_message` = the error's text.

**`_ie_close_steps()`**: `ensure_one()`. `self.env["mes.credit"]._ie_enrich(periods=self)`. Later modules call `super()` and add their steps.

### `base.time.parameter` — `models/base_time_parameter.py`

Module constant `IE_PARAMETERS`: a list of `(code, name, type, value)`, D9, values as text:

| Code | Name | Type | Value |
|---|---|---|---|
| `ie.mode` | IE mode (shadow or live) | string | `shadow` |
| `ie.theta`, `ie.theta_floor` | Threshold factor; floor | float | `0.70`, `0.30` |
| `ie.k_def` | Defect deduction factor | float | `1.0` |
| `ie.k_learn`, `ie.leeway_cap` | Learner factor; leeway cap (min per family) | float | `1.20`, `2400` |
| `ie.eff_min`, `ie.dr_max` | Efficiency criterion; defect-rate limit | float | `0.80`, `0.015` |
| `ie.min_volume` | Minimum volume (min) | float | `600` |
| `ie.window_days`, `ie.inactive_days` | Evaluation window (days); inactivity (days) | integer | `60`, `365` (`180` until step 3.4). Step 3.3: `ie.inactive_days` replaces `ie.fails_to_lose` (2) and `ie.lapse_days` (180) |
| `ie.grades` | Grade rules | json | `[["G4", 6, 2], ["G3", 4, 1], ["G2", 2, 0]]` |
| `ie.ramp_curves` | Ramp curves | json | `{"R0": [], "R1": [0.75, 0.9], "R2": [0.5, 0.6875, 0.875], "R3": [0.4, 0.55, 0.7, 0.85, 0.95]}` |
| `ie.default_class` | Default ramp class | string | `R1` |
| `ie.repeat_days`, `ie.return_days`, `ie.run_break_days` | Repeat window (days); return window (days); run break (production days) | integer | `90`, `365`, `2` |
| `ie.bundle_cap`, `ie.combined_gap_min` | Bundle-time cap (× standard); combined-scan gap (min) | float | `3.0`, `2.0` |

`_inherit = "base.time.parameter"`

**`_ie_missing_codes(company)`** — `@api.model`: the codes of `IE_PARAMETERS` the company has no parameter for (elevated rights).

**`_ie_create_missing(company, date)`** — `@api.model`, with elevated rights: for each code of `IE_PARAMETERS` without a parameter of that code and company, creates one: `name`, `code`, `type`, `company_id`, `country_id` = the company's, `description` *Created by Start IE.*, and one version `{date_from: date, value}`. Returns the codes created.

## Wizards

### `ie.start` — `wizards/ie_start.py`

`_name = "ie.start"`, `_description = "Start IE"` (TransientModel)

| Field | Type | Attributes |
|---|---|---|
| `company_id` | Many2one `res.company` | required; default the current company; `readonly=True` |
| `started` | Boolean | non-stored: the company has `ie_start_date` |
| `start_date` | Date | required; compute (depends `company_id`): the company's `ie_start_date`, else the first day of the current month; `store=True`; `readonly=False`; `precompute=True` |
| `missing_codes` | Text | non-stored: the codes of `IE_PARAMETERS` the company lacks, one per line, or *None.* |

**`action_confirm()`**: `ensure_one()`.
1. Not an IE manager → `AccessError`.
2. Not `started`: `start_date.day != 1` → `UserError` *The IE start date must be the first day of a month.* Otherwise the company is written `ie_start_date` (elevated rights).
3. `codes = base.time.parameter._ie_create_missing(company, company.ie_start_date)`.
4. `periods = ie.period._ie_ensure_periods(company)`.
5. Step 2: `mes.credit._ie_book_waiting()`.
6. Returns a `display_notification`: *IE started on %(date)s: %(periods)s periods and %(params)s parameters created.*

`wizards/ie_start_views.xml`: `ie_start_view_form`: `company_id` (`groups="base.group_multi_company"`), `start_date` (`readonly="started"`), `missing_codes` (read-only, under *Parameters to create*), `started` invisible; a paragraph *Periods are created from the start date to next month, and the missing IE parameters with their starting values, dated on the start date. Existing parameters are never changed. The start date cannot change once set.*; footer *Start / Create Missing* (`action_confirm`, primary), *Cancel*. `action_ie_start`: `ir.actions.act_window`, `ie.start`, form, `target="new"`.

### `ie.production.run.override` — `wizards/ie_production_run_override.py` (step 3)

`_name = "ie.production.run.override"`, `_description = "Override Run Ramp"` (TransientModel): `run_id` (Many2one, required, read-only; `force_save` in the view), `ramp_class` (Selection R0–R3, required; stored compute from the run, editable, `precompute=True`), `reason` (Text, required).

**`action_confirm()`** (D20): not an IE engineer → `AccessError`. `run.date_start` closed (`ie.period._ie_closed_through(company)`) → `UserError` *This run started in a closed period.* Otherwise, with elevated rights, `run.write({"ramp_class", "class_source": "override", "override_reason"})` (tracked), then `run._ie_apply_curve()` and its open days' `r` recomputed.

## Step 2

### `mes.credit` — `models/mes_credit.py`

`_inherit = "mes.credit"`

| Field | Type | Attributes |
|---|---|---|
| `ie_date` | Date | string *Booking Date*; `readonly=True`; `copy=False` |
| `ie_period_id` | Many2one `ie.period` | string *IE Period*; `readonly=True`; `index=True`; `ondelete="restrict"` |
| `ie_to_enrich` | Boolean | string *Waiting*; `readonly=True`; `copy=False`; help *Waiting for the enrichment job.* |
| `ie_method_id` | Many2one `ie.method` | string *Method*; `readonly=True`; `index="btree_not_null"`; `ondelete="restrict"` |
| `ie_family_id` | Many2one `ie.family` | string *Family*; `readonly=True`; `ondelete="restrict"` |
| `ie_sam_version_id` | Many2one `ie.sam.version` | string *SAM Version*; `readonly=True`; `ondelete="restrict"` |
| `ie_sam` | Float | string *SAM*; `digits=(16, 4)`; `readonly=True` |
| `ie_em_gross` | Float | string *Earned Minutes*; `digits=(16, 4)`; `readonly=True` |
| `ie_run_id` | Many2one `ie.production.run` | step 3; string *Run*; `readonly=True`; `index="btree_not_null"`; `ondelete="set null"` |

**`init()`**: `create_index(cr, "mes_credit_ie_to_enrich_index", "mes_credit", ["id"], where="ie_to_enrich")`; `create_index(cr, "mes_credit_ie_employee_date_index", "mes_credit", ["employee_id", "ie_date"])`; `create_index(cr, "mes_credit_ie_line_date_index", "mes_credit", ["line_id", "credit_date"])` (`odoo/odoo/tools/sql.py:548`).

**`IE_FLAG_FIELDS`** = `{"employee_id", "operation_id", "date_start", "credit_date", "qty", "active"}`.

**`create(vals_list)`**: `credits = super()`; `credits._ie_book()`; returns `credits`.

**`write(vals)`**: `res = super()`. When `"credit_date"` is in `vals`: `self.filtered(lambda c: not c.ie_period_id or c.ie_period_id.state == "open")._ie_book()`. Else when `IE_FLAG_FIELDS & vals.keys()`: `self.sudo().write({"ie_to_enrich": True})`. Returns `res`.

**`_ie_book()`**: with elevated rights, for each credit: `ie_date, period = ie.period._ie_booking(credit.credit_date, credit.company_id)`; writes `ie_date`, `ie_period_id` and `ie_to_enrich = bool(period)`.

**`_ie_book_waiting()`** — `@api.model`: for each company with `ie_start_date`, the active unbooked credits with `ie_start_date ≤ credit_date ≤ company._ie_today()` are booked (`_ie_book()`).

**`_mes_change_refusal()`**: `reason = super()`; when `reason` → `reason`. Otherwise the first credit of `self` whose `ie_period_id.state` is `closing` or `closed` → *This credit is booked in closed IE period %(period)s.*; else False (D13).

**`_ie_enrich(periods=None)`** — `@api.model`, with elevated rights, D14:
1. `domain = [("ie_to_enrich", "=", True)]` with `active_test=False`; with `periods`, `("ie_period_id", "in", periods.ids)`; without, `("company_id", "in", companies.ids)` for the companies with `ie_start_date` and no `closing` period.
2. For each credit booked in an open period, or in `periods`: `method = credit.operation_id.ie_method_id`; `version = method._ie_sam_at(credit.credit_date)` when `method`; writes `ie_method_id`, `ie_family_id`, `ie_sam_version_id`, `ie_sam` (`version.sam` or 0), `ie_em_gross` (`qty × ie_sam`).
3. All credits read: `ie_to_enrich = False`.
4. Step 3: for each line, `ie.production.run._ie_rebuild(line, date)` over the credits read that are booked, `date` the earliest of their `credit_date` and their previous `ie_run_id.date_start` (D14).

`data/ie_base_cron.xml` (`noupdate="1"`):
- `ir_cron_ie_daily`: *IE: periods ahead, operation times, waiting credits*; `model_ie_period`; `model._ie_daily()`; every 1 day; `base.user_root`.
- `ir_cron_ie_enrich` (step 2): *IE: enrich credits and build runs*; `mes_capture.model_mes_credit`; `model._ie_enrich()`; every 5 minutes; `base.user_root`.
- `ir_cron_ie_close` (step 2): *IE: close periods*; `model_ie_period`; `model._ie_run_close()`; every 1 day (it runs when triggered; an untriggered run finds nothing); `base.user_root`.

### `views/mes_credit_views.xml`

| Record id | Type | Content |
|---|---|---|
| `ie_credit_view_list` | list, `mes.credit`, primary | `create="0" edit="0" delete="0"`; `ie_date`, `credit_date` (`optional="hide"`), `ie_period_id`, `employee_id`, `product_tmpl_id`, `bundle_id` (`options="{'no_open': True}"`), `operation_id` (`options="{'no_open': True}"`), `ie_method_id`, `ie_family_id` (`optional="show"`), `qty`, `ie_sam`, `ie_em_gross` (`sum`), `line_id`, `source` (`optional="hide"`), `ie_run_id` (step 3, `optional="show"`) |
| `ie_credit_view_form` | form, `mes.credit`, primary | read-only: the fields above, `date_start`, `date_finish`, `ie_sam_version_id`, `fixed`, `active`; no MO |
| `ie_credit_view_search` | search, `mes.credit`, primary | `employee_id`, `product_tmpl_id`, `ie_method_id`, `ie_family_id`, `line_id`, `ie_period_id`; filters *Without Method* (`[("ie_method_id", "=", False)]`), *Late* (`[("ie_late", "=", True)]`), *Waiting* (`[("ie_to_enrich", "=", True)]`); group by period, employee, line, family, style |
| `action_ie_credit` | act_window | *Credits*; views above; domain `[("ie_period_id", "!=", False)]` |
| `action_ie_credit_no_method` | act_window | *Credits Without Method*; domain `[("ie_period_id", "!=", False), ("ie_method_id", "=", False)]` |
| `action_ie_credit_unbooked` | act_window | *Unbooked Credits*; domain `[("ie_period_id", "=", False), ("company_id.ie_start_date", "!=", False)]` |

`mes.credit.ie_late` (Boolean, non-stored, `search="_search_ie_late"`): `ie_date` set and different from `credit_date`; the search runs `SELECT id FROM mes_credit WHERE ie_date IS NOT NULL AND ie_date <> credit_date` and returns `[("id", "in", ids)]` (or `not in`).

## Step 3

### `ie.production.run` — `models/ie_production_run.py`

`_name = "ie.production.run"`, `_description = "Production Run"`, `_inherit = ["mail.thread"]`, `_order = "date_start desc, line_id"`, `_check_company_auto = True`

| Field | Type | Attributes |
|---|---|---|
| `name` | Char | compute (depends line, style, `date_start`): `"<line> · <style> · <date_start>"`; `store=True` |
| `line_id` | Many2one `mrp.workcenter` | required; `readonly=True`; `index=True` |
| `product_tmpl_id` | Many2one `product.template` | string *Style*; required; `readonly=True`; `index=True` |
| `date_start`, `date_last` | Date | required; `readonly=True` |
| `day_count` | Integer | `readonly=True` |
| `style_class` | Selection R1–R3 | `readonly=True` |
| `familiarity` | Selection | `[("new", "New"), ("return", "Return"), ("repeat", "Repeat"), ("start", "Start")]`; `readonly=True` |
| `earlier_runs` | Integer | `readonly=True` |
| `ramp_class` | Selection R0–R3 | `readonly=True`; `tracking=True` |
| `class_source` | Selection | `[("style", "Style"), ("default", "Default"), ("override", "Override")]`; `readonly=True`; `tracking=True` |
| `override_reason` | Text | `readonly=True`; `tracking=True` |
| `curve` | Json | `readonly=True` |
| `day_ids` | One2many `ie.production.run.day` | inverse `run_id` |
| `credit_ids` | One2many `mes.credit` | inverse `ie_run_id` |
| `company_id` | Many2one `res.company` | required; `readonly=True`; `index=True` |

SQL constraint `run_unique`: `UNIQUE (line_id, product_tmpl_id, date_start)`.

**`ie.production.run.day`**: `_name = "ie.production.run.day"`, `_order = "run_id, date"`: `run_id` (required, `ondelete="cascade"`, index), `date` (required), `day_number` (Integer), `r` (Float, `digits=(16, 4)`). SQL constraint `run_date_unique` `UNIQUE (run_id, date)`.

**`_ie_production_days(line, date_from)`** — `@api.model`: `{date: set of style ids}` from SQL over `mes_credit`: `active`, `line_id = line`, `ie_method_id IS NOT NULL`, `ie_period_id IS NOT NULL`, `ie_date = credit_date`, `credit_date ≥ date_from`.

**`_ie_days_between(line, after, before)`** — `@api.model`: the number of distinct production-day dates of the line (as above) strictly between `after` and `before`.

**`_ie_rebuild(line, date_from)`** — `@api.model`, D17:
1. `company = line.company_id`; `date_from` = max(`date_from`, the day after `ie.period._ie_closed_through(company, closed_only=True)`, `company.ie_start_date`).
2. Runs of the line with `date_start ≥ date_from` are kept aside by `(style, date_start)` and their days deleted; until reused they are invisible to every lookup of this walk (continuation in 3, earlier runs in `_ie_new_run`), which sees only runs starting before `date_from` and runs this walk has created or reused; days on or after `date_from` of runs starting earlier are deleted, and those runs' `date_last` and `day_count` reset to their remaining days; credits of the line with `credit_date ≥ date_from` lose `ie_run_id`.
3. For each `date` of `_ie_production_days(line, date_from)` in order, for each style: `run` = the line's latest run of the style with `date_start < date`. When `run` and `_ie_days_between(line, run.date_last, date) ≤ run_break_days(run.date_start)`, the day continues it. Otherwise `run = _ie_new_run(line, style, date)`, reusing the record kept aside for `(style, date)` (with its override) when there is one.
4. The day is appended (`day_number` = the run's days + 1, `r` from the curve); `date_last` and `day_count` updated; the credits of that line, style and date (not late) get `ie_run_id`.
5. Records kept aside and not reused are deleted.
6. `_ie_link_late_credits(line)`: late credits of the line with a method booked in an open period (`ie_late`) get the run of their style that has their `credit_date` as a run day, else none.

**`_ie_new_run(line, style, date, earlier, existing, param)`**, D18 (`earlier`: the runs the walk may see, latest first; `param`: the walk's cached parameter reader): computes `style_class`, `class_source`, `familiarity`, `earlier_runs` and, unless `existing.class_source == "override"`, `ramp_class`; reads the curve on `date`; writes `existing` or creates the run.

**`_ie_apply_curve()`**: `curve = ie.ramp_curves[ramp_class]` read on `date_start`; each day's `r` = `curve[day_number − 1]` or 1.

**`action_override()`**: opens `ie.production.run.override` for the run.

### `views/ie_production_run_views.xml`

| Record id | Type | Content |
|---|---|---|
| `ie_production_run_view_list` | list | `create="0" delete="0"`; `line_id`, `product_tmpl_id`, `date_start`, `date_last`, `day_count`, `style_class`, `familiarity`, `earlier_runs` (`optional="hide"`), `ramp_class`, `class_source`, `company_id` (`groups="base.group_multi_company"`) |
| `ie_production_run_view_form` | form | header: *Override Ramp* (`action_override`, `groups="ie_base.group_ie_engineer"`); read-only fields; `day_ids` list (`date`, `day_number`, `r`); `override_reason`; `<chatter/>` |
| `ie_production_run_view_search` | search | line, style; filters by familiarity, *Overridden* (`class_source = override`); group by line, style, `ramp_class`, familiarity, month of `date_start` |
| `ie_production_run_view_pivot` | pivot | rows `line_id`, columns `ramp_class`, measure count: the class mix (function map 8.8) |
| `action_ie_production_run` | act_window | *Runs*; `list,form,pivot` |

## Views

### `views/ie_master_data_views.xml`

| Record id | Type | Content |
|---|---|---|
| `ie_machine_type_view_list` | list | `editable="bottom"`; `code`, `name`, `purpose`, `complexity`, `skill_evaluated`, `active` (`widget="boolean_toggle"`, `optional="hide"`) |
| `ie_family_view_list`, `ie_family_view_form` | list, form | `code`, `name`, `machine_type_id`, `grade`, `skill_evaluated`; the form lists its methods |
| `ie_method_view_list` | list | `code`, `name`, `family_id`, `machine_type_id`, `grade` (`optional="show"`), `sam`, `operation_count` (`optional="hide"`) |
| `ie_method_view_form` | form | `code`, `name`, `family_id`, `machine_type_id`, `tst`, `allowance`, `sam`; `sam_version_ids` (editable list: `date_from`, `sam`, `reason`, `note`); `operation_ids` (read-only list: BoM, name, work centre) |
| `ie_sam_version_view_list` | list | `method_id`, `date_from`, `sam`, `reason`, `note` (`optional="show"`) |
| `ie_product_type_view_list` | list | `editable="bottom"`; `code`, `name`, `active` |
| search views | search | code and name for each; `archived` filters; families and methods group by machine type and family |
| actions | act_window | *Machine Types*, *Families*, *Methods*, *SAM Versions*, *Product Types* |

### `views/ie_period_views.xml`

| Record id | Type | Content |
|---|---|---|
| `ie_period_view_list` | list | `create="0" delete="0"`; `name`, `date_from`, `date_to`, `state` (badge), `mode`, `closed_by` (step 2), `closed_at` (step 2), `company_id` (`groups="base.group_multi_company"`) |
| `ie_period_view_form` | form | `create="0" delete="0"`; step 2 header: *Close* (`action_close`, `groups="ie_base.group_ie_manager"`, `invisible="state != 'open'"`, `confirm` *Closing freezes the period's figures for good. There is no reopening. Continue?*); `state` statusbar; `close_message` as a warning alert when set; the fields read-only |
| `action_ie_period` | act_window | *Periods*; `list,form` |

### `views/ie_parameter_views.xml`

`action_ie_parameter`: `ir.actions.act_window` on `base.time.parameter`, *IE Parameters*, domain `[("code", "=like", "ie.%")]`, views `base_time_parameter.base_time_parameter_view_tree` and `base_time_parameter.base_time_parameter_view_form`, context `{"default_company_id": allowed_company_ids[0]}`.

### `views/mrp_routing_workcenter_views.xml`

| Record id | Inherits | Change |
|---|---|---|
| `mrp_routing_workcenter_tree_view_ie` | `mrp.mrp_routing_workcenter_tree_view` | after `//field[@name='workcenter_id']`: `ie_method_id` (`optional="show"`), `ie_family_id` (`optional="hide"`), `ie_sam` (`optional="show"`). The BoM's operation list inherits this view |
| `mrp_routing_workcenter_form_view_ie` | `mrp.mrp_routing_workcenter_form_view` | after `//field[@name='workcenter_id']`: `ie_method_id`, `ie_family_id`, `ie_machine_type_id`, `ie_sam` |

### `views/mrp_workcenter_views.xml`

`mrp_workcenter_view_ie` inherits `mrp.mrp_workcenter_view`: at the start of `//sheet`, `<div class="alert alert-warning" role="alert" invisible="not ie_config_warning"><field name="ie_config_warning"/></div>`; after `//field[@name='code']`, `ie_is_line`. `mrp_workcenter_tree_view_ie` inherits `mrp.mrp_workcenter_tree_view`: `ie_is_line` (`optional="hide"`) after `code`.

### `views/product_views.xml`

- `product_template_form_view_ie` inherits `product.product_template_form_view`: after `//field[@name='categ_id']`, `ie_ramp_class` and `ie_product_type_id`, `groups="ie_base.group_ie_user"`. The variant form inherits it.
- `product_normal_form_view_ie` inherits `product.product_normal_form_view`: after `ie_product_type_id`, `ie_garment_sam` (`groups="ie_base.group_ie_user"`).
- `product_variant_easy_edit_view_ie` inherits `product.product_variant_easy_edit_view`, the form a template's *Variants* button opens: `ie_garment_sam` at the end of `//group[@name='codes']`, same groups (step 1, UI check).

### `views/ie_menus.xml`

| Record id | Parent | Action | Groups | Sequence |
|---|---|---|---|---|
| `menu_ie_root` *Industrial Engineering* | — | — | `group_ie_user` | 147; `web_icon` `mrp,static/description/icon.png` |
| `menu_ie_credits` *Credits* (step 2) | root | — | — | 10 |
| `menu_ie_credit` *Credits*, `menu_ie_credit_no_method` *Without Method*, `menu_ie_credit_unbooked` *Unbooked* (step 2) | `menu_ie_credits` | the three credit actions | — | 10, 20, 30 |
| `menu_ie_run` *Runs* (step 3) | root | `action_ie_production_run` | — | 20 |
| `menu_ie_period` *Periods* | root | `action_ie_period` | — | 30 |
| `menu_ie_master_data` *Master Data* | root | — | — | 40 |
| *Machine Types*, *Families*, *Methods*, *SAM Versions*, *Product Types* | `menu_ie_master_data` | their actions | — | 10–50 |
| `menu_ie_configuration` *Configuration* | root | — | `group_ie_manager` | 100 |
| `menu_ie_parameter` *Parameters* | `menu_ie_configuration` | `action_ie_parameter` | — | 10 |
| `menu_ie_start` *Start IE* | `menu_ie_configuration` | `action_ie_start` | — | 20 |

## Tests

All classes are `@tagged("post_install", "-at_install")`: the fixtures create products, users and companies.

### `tests/common.py` — `IeBaseCommon(MesCaptureFlow)`

Built on `odoo.addons.mes_capture.tests.common_capture.MesCaptureFlow` (its test company, calendar in `Asia/Ho_Chi_Minh`, workers A, B, X, Y, Z with badges, terminals, `op_1`, `op_2`, `op_m` on `style`, helpers `_event`, `_send`, `_at`, `_credit`, `_new_bundle`, `_change`, `_as`).

**Fixtures** (`setUpClass`), codes with a random prefix:
- machine types `mt_lock` (`mechanic`) and `mt_button` (`automat`); families `fam_placket` (A, on `mt_lock`), `fam_seam` (C, on `mt_lock`), `fam_button` (C, on `mt_button`); methods `m_placket` (`fam_placket`, version 1.40 from 2026-01-01) and `m_seam` (`fam_seam`, version 0.60 from 2026-01-01); `op_1.ie_method_id = m_placket`, `op_2.ie_method_id = m_seam`;
- product type `pt_shirt`;
- users of the test company: `ie_user` (`group_ie_user`), `ie_engineer` (`group_ie_engineer`, `mrp.group_mrp_manager`), `ie_manager` (`group_ie_manager`).

**Helpers:**
- `_start(date)`: `ie.start` for the test company with `start_date`, confirmed.
- `_period(date)`: the test company's period of `date`.
- `_close(period)`: `period.action_close()`, then `ie.period._ie_run_close()` (step 2).
- `_ready_to_close(period)`: meets the close checks later modules add, where their fields exist: `ie_time`'s `attendance_through` set to the period's last day. `_close` and every test that closes a period directly call it first (added with `ie_time` step 1, whose close check would otherwise fail these tests).
- `_version(method, date, sam, reason="initial")`; `_set_state(date, state)` writes a period's state with elevated rights; `_parameter(code)`: the test company's parameter.
- `_scan_credit(worker, operation, at, bundle=None)`: sends one event from `terminal_1` and returns the coupon's credit (step 2).
- `_enrich()`: `mes.credit._ie_enrich()` (step 2).

### `tests/test_master_data.py` — `TestMasterData(IeBaseCommon)`

| Test | Asserts |
|---|---|
| `test_codes_unique` | a second machine type, family, method and product type with an existing code each raise `IntegrityError` on flush |
| `test_skill_evaluated_default` | `mt_lock` (mechanic) True, `mt_button` (automat) False; written False on `mt_lock`, it stays False; changing `mt_lock`'s complexity to `manual` recomputes it to True; `fam_seam.skill_evaluated` follows `mt_lock` |
| `test_method_machine_type` | `m_seam.machine_type_id` is `mt_lock`; after moving `fam_seam` to `mt_button`, it is `mt_button` |
| `test_sam_at` | versions 1.40 from 2026-01-01 and 1.55 from 2026-11-01: `_ie_sam_at` gives 1.40 on 2026-10-31, 1.55 on 2026-11-01, empty on 2025-12-31 |
| `test_version_constraints` | a SAM of 0 and a second version on the same date each raise `IntegrityError` |
| `test_operation_time` | an operation given `m_placket` has `time_mode` `manual` and `time_cycle_manual` = the current SAM; a new version dated today updates it; a new operation with `m_seam` and no name takes the method's name |
| `test_daily_refreshes_future_version` | a version of `m_placket` dated tomorrow leaves `op_1`'s time unchanged; under `freeze_time` (freezegun) on tomorrow, `_ie_daily()` brings it to the new SAM |
| `test_garment_sam_per_variant` | `variant_s.ie_garment_sam` = 1.40 + 0.60; with `op_m` given `m_seam`, `variant_m.ie_garment_sam` = 1.40 + 0.60 + 0.60 and `variant_s`'s is unchanged |
| `test_line_warning` | `line_1` marked a line with `costs_hour` 10 shows the cost message; with `costs_hour` 0 and `default_capacity` 2, the capacity message; with both right, no warning; not a line, no warning |

### `tests/test_periods.py` — `TestPeriods(IeBaseCommon)`

| Test | Asserts |
|---|---|
| `test_periods_ahead` | after `_start(2026-09-01)`: periods 2026-09 to the month after today, one per month, no gaps; `_ie_ensure_periods` again creates none |
| `test_mode_from_parameter` | `ie.mode` set to `live` from 2026-11-01: a period created afterwards for 2026-11 or later reads `live`; `_ie_refresh_mode()` brings open periods dated from 2026-11 to `live` |
| `test_closed_dates` | with 2026-09 and 2026-10 written `closed` (elevated rights): `_ie_closed_through` is 2026-10-31; `_ie_closed_for_any(2026-10-15)` True, `(2026-11-01)` False |
| `test_booking_rule` | TC-PER-03, rule part: with 2026-09 and 2026-10 closed: `_ie_booking(2026-11-05)` → (2026-11-05, 2026-11); `(2026-10-31)` → (2026-11-01, 2026-11); `(2026-08-20)` (before the start) → nothing; tomorrow → nothing; for a new company without a start date → nothing. With 2026-11 written `closing`: `(2026-11-05)` → (2026-12-01, 2026-12) |
| `test_sam_versions_frozen` | with 2026-10 closed: creating a version dated 2026-10-15, moving a version from 2026-11-01 to 2026-10-20, changing the SAM of the 2026-01-01 version, and deleting it each raise `UserError`; a version dated 2026-11-10 is created (positive control) |

### `tests/test_start.py` — `TestStart(IeBaseCommon)`

| Test | Asserts |
|---|---|
| `test_start_creates` | as `ie_manager`, *Start* with 2026-09-01: `ie_start_date` set; every code of `IE_PARAMETERS` exists for the test company, its one version dated 2026-09-01 with the catalogue's value; `_strict_get("ie.ramp_curves", 2026-09-01, company)["R3"]` has 5 values |
| `test_start_twice` | after a first start, `ie.theta`'s version edited to 0.72; a second confirm creates nothing and keeps 0.72; the wizard shows `start_date` read-only (`started` True) |
| `test_start_first_of_month` | a start date of 2026-09-15 raises `UserError`; nothing is created |
| `test_start_needs_manager` | as `ie_engineer`, `action_confirm` raises `AccessError` |

### `tests/test_access.py` — `TestAccess(IeBaseCommon)`

| Test | Asserts |
|---|---|
| `test_user_reads` | as `ie_user`: reading methods, families, periods, `op_1.ie_method_id` and `line_1.name` works; writing a method raises `AccessError` |
| `test_user_reads_garment_sam` | as `ie_user`, who holds no MRP or Inventory group, `variant_s.ie_garment_sam` reads 1.40 + 0.60 |
| `test_engineer_writes` | as `ie_engineer`: creating a family and a SAM version works (positive control); writing a period raises `AccessError` |
| `test_parameters_ie_manager` | a parameter `iebasetest.x` of the test company exists; as `ie_manager`, a search for parameters finds the `ie.` codes and not `iebasetest.x`; editing `ie.theta`'s version works |
| `test_parameters_both_groups` | `ie_manager` also given `base_time_parameter.group_time_parameter`: the search finds `iebasetest.x` too |

### Step 2: `tests/test_booking.py` — `TestBooking(IeBaseCommon)`

Each test starts IE on 2026-09-01. Credits come from scans (`_scan_credit`) unless stated.

| Test | Asserts |
|---|---|
| `test_booked_at_creation` | a scan on 2026-11-05: `ie_date` 2026-11-05, `ie_period_id` 2026-11, `ie_to_enrich` True |
| `test_late_scan` | TC-CAP-06: 2026-09 and 2026-10 closed; a scan dated 2026-10-31 16:20 arriving now: `credit_date` 2026-10-31, `ie_date` 2026-11-01, period 2026-11; October's credits unchanged |
| `test_before_start_and_future` | a scan dated 2026-08-20: unbooked, not flagged. A scan dated tomorrow: unbooked; `_ie_book_waiting()` leaves it; under `freeze_time` on the day after, it books it |
| `test_start_books_waiting` | a credit dated 2026-11-05 made before IE starts is unbooked; *Start* on 2026-09-01 books it |
| `test_rebook_on_new_date` | Y scans on 2026-11-06, then X's earlier scan of 2026-11-05 arrives: the credit is X's, `ie_date` 2026-11-05 |
| `test_closing_books_next` | 2026-09 closed, 2026-10 `closing` (`action_close` without the job): a scan dated 2026-10-20 is booked 2026-11-01 |
| `test_refusal_closed` | TC-EM-09: a credit dated and booked 2026-10-10; 2026-09 and 2026-10 closed: *Move* and *Remove* raise `UserError` naming 2026-10; an earlier scan by another worker for that coupon is `conflict` and the credit stays its holder's |
| `test_late_credit_movable` | TC-EM-09: the late credit of `test_late_scan` is moved to Y (positive control) |

### Step 2: `tests/test_enrichment.py` — `TestEnrichment(IeBaseCommon)`

| Test | Asserts |
|---|---|
| `test_enriched` | a bundle of 100, `op_1` scanned on 2026-11-05: after `_enrich()`, method `m_placket`, family `fam_placket`, SAM 1.40, earned minutes 140.0, flag cleared |
| `test_sam_versions` | TC-EM-07: credits of 100 on 2026-10-30 and 2026-11-05; 2026-09 and 2026-10 closed; a version of 1.55 from 2026-11-01 (`standard_error`) flags the November credit only; after `_enrich()`: October 140.0, November 155.0. Variant (separate method set-up): a version from 2026-11-20 leaves the 2026-11-05 credit at 140.0 |
| `test_late_keeps_sam` | TC-EM-07: with the 1.55 version from 2026-11-01, a late credit of 100 dated 2026-10-31 booked 2026-11-01 earns 140.0 |
| `test_flags` | writing `employee_id` flags a credit; giving `op_2` another method flags its open credits and, after `_enrich()`, they carry the new method; moving `m_placket` to another family flags its credits |
| `test_operation_without_method` | a credit of an operation without a method: booked, enriched with no method and 0 minutes; listed by `action_ie_credit_no_method`'s domain |
| `test_skips_closing_company` | with a period `closing`, `_enrich()` leaves the company's flagged credits flagged; `_enrich(periods=that period)` enriches its own |

### Step 2: `tests/test_close.py` — `TestClose(IeBaseCommon)`

| Test | Asserts |
|---|---|
| `test_close_checks` | TC-PER-01, rule part: closing 2026-10 while 2026-09 is open raises `UserError` naming 2026-09; closing the current month raises *not ended*; closing 2026-09 works: `closed`, `closed_by`, `closed_at` set |
| `test_close_enriches` | a flagged credit of 2026-09 is enriched by the close |
| `test_close_error_rolls_back` | `_ie_close_steps` patched to raise: after `_ie_run_close()`, the period is `open` with `close_message` holding the error, and a credit the steps had written is unchanged |
| `test_close_needs_manager` | as `ie_engineer`, `action_close` raises `AccessError` |

### Step 3: `tests/test_runs.py` — `TestRuns(IeBaseCommon)`

A second style `style_t` with a BoM on `line_1` and an operation with `m_seam`; more lines `line_3` to `line_6` of the test company. Credits are created directly (elevated rights, `source` `manual`, `date_start` 09:00 local on the date given), on bundles generated in quantity from one MO per style, each day's credits on one line; booking and enrichment run as in production. IE starts on 2024-01-01 unless stated, so the start window is past.

| Test | Asserts |
|---|---|
| `test_class_style_s` | TC-CO-01, style S (R2): first run R2, `new`, day-1 `r` 0.5; a run 60 days after the last → R0, `repeat`; 120 days after its only earlier run → R1, `return`, `earlier_runs` 1, `r` 0.75; more than a year after → R2, `new`. A style without a class → R1, `default`. Between S's runs the line makes `style_t` on 3 production days |
| `test_class_style_h` | TC-CO-01, style H (R3): first R3 (`r` 0.40); one earlier run ending 182 days before → R2; two ending 120 and 240 → R1; three ending 120, 240 and 330 → R0 `return`; runs ending 400 and 520 → R3. After each of H's runs the line makes `style_t` on 3 production days, so H's runs stay apart |
| `test_run_break` | TC-CO-02 (Monday 2025-03-03): on `line_1`, S on Monday and Tuesday, `style_t` Wednesday and Thursday, S Friday: one run, Friday day 3 (`r` 0.875). On `line_2`, `style_t` also on Friday and S on Saturday: Saturday starts a second run, R0 `repeat`, `r` 1 |
| `test_other_style_ends_run` | TC-CO-02 variant: S Mon–Tue, T Wed–Thu, S Sat: Saturday is day 3. A `style_t` credit dated Friday then arrives: after `_enrich()`, Saturday starts a new run, R0 `repeat`; the first run has 2 days |
| `test_not_new_runs` | TC-CO-03: S's variants M and S on consecutive days are one run; a new SAM version of `m_placket` leaves the runs as they were |
| `test_override` | TC-CO-04: a repeat run overridden to R1 with a reason: `class_source` `override`, `r` of day 1 0.75, the chatter holds the tracked change; a rebuild from before the run keeps the override; as `ie_user` the override raises `AccessError` |
| `test_curve_on_first_day` | TC-CO-05: a run of S starts 2026-11-03 on `line_1` as R2; a new `ie.ramp_curves` version from 2026-11-05 with R2 `[0.6, 0.8]`: after a rebuild the run keeps `[0.5, 0.6875, 0.875]`; a run of S starting 2026-11-10 on `line_3`, which never made S, uses the new curve |
| `test_start_window` | TC-CO-06: IE started 2026-09-01: an R2 run on 2026-09-20 → R0, `start`; overridden to R2 → `r` 0.5; a run of S on `line_2` starting 2026-12-14 → R2, `new` |
| `test_late_credit_run_day` | TC-CO-07: IE started 2026-07-01; R3 run of S on 2026-10-30 and 2026-10-31; 2026-07 to 2026-10 closed; a credit of S dated 2026-10-31 arrives: booked 2026-11-01, `ie_run_id` that run, whose 2026-10-31 day has `r` 0.55; S on 2026-11-02 is day 3 (`r` 0.70); a late credit dated 2026-10-29 (not a run day) has no run |
| `test_closed_runs_untouched` | after October closes, a rebuild from 2026-10-01 leaves October's run days and their `r` unchanged |
| `test_close_builds_runs` | IE started 2026-07-01; S's credits of 2026-09-14 and 15 left unenriched; closing July and August, then September: the close builds the September run (2 days) |
| `test_style_class_fixed_on_run` (step 3.1) | a run of S (R2) on `line_1`; S's class changed to R3; S's next day on `line_1` and a first day on `line_3`: after enrichment and a rebuild of `line_1` from the run's first day, the `line_1` run keeps `style_class` R2, `ramp_class` R2 and day 2 at 0.6875; the `line_3` run is R3 |
| `test_style_class_tracked` (step 3.1) | after a `precommit.run()` that clears the tracking discard left by the style's creation in `setUpClass`, writing `ie_ramp_class` and `ie_product_type_id` and running precommit again records both in the style's tracking values |
| `test_redated_credit_rebuilds` | a run of S on Monday to Wednesday; Monday's only credit re-dated to Thursday (`date_start` and `credit_date` written): after enrichment one run, `new`, with days Tuesday to Thursday; Monday has no run day and no second run exists |

## Readme

| File | Content |
|---|---|
| `readme/DESCRIPTION.md` | Industrial engineering on top of MES capture. IE's master data in timeSSD's shape: machine types, operation families on one machine type, library methods with dated SAM versions, product types. Methods on the style's BoM operations, whose durations follow the SAM. Each company starts IE on a date; periods run monthly from it and close in order. Credits from the shop floor are booked into periods, late ones into the open period, and given their method, SAM and earned minutes. Production runs carry the ramp of new styles: the style's difficulty, lowered by how recently the line made it. IE's parameters are dated and read strictly |
| `readme/USAGE.md` | Give IE engineers *Industrial Engineering: Engineer* and *Manufacturing: Administrator*. Enter machine types, families, methods with SAM versions and product types under *Industrial Engineering → Master Data*; give each BoM operation its method, each style its ramp class and product type, and mark sewing lines. An IE manager starts IE under *Configuration → Start IE* with the first day of the first shadow month; parameters are under *Configuration → Parameters*. Close each month under *Periods* once it has ended; there is no reopening |

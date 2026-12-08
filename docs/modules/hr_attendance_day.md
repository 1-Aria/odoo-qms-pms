# hr_attendance_day

Each employee's attendance per day, derived from Odoo's own attendance: day type, scheduled and expected hours, normal hours, days worked, overtime and its night part, late arrival, early leave and absence. One method for server code (payroll, later IE) and three fields on the working calendar; no stored records, screens or scheduled job.
Design: `docs/HR-Contract-Payroll/Attendance Daily Time — Design Note v0.2.md` (AD-xx), on the Attendance Specification v0.4.

## Steps

| # | Scope | Status | Result |
|---|---|---|---|
| 1 | The whole module: the calendar fields and their form, `hr.employee._attendance_days()`, tests, readme | done | 2026-11-08, two runs. First: `-i`, 17 tests, 3 failures (`test_overtime`, `test_unapproved`, `test_batch`): the tests expected 1 h of overtime from a 07:30–18:30 scan, which is 1 h 30 after the 17:00 end, as Odoo and the module computed; the scans changed to 07:30–18:00, the code unchanged. Second: `-u`, `exit=0`, 17 tests, 0 failures. UI checked by Peter: the three fields on the calendar form |
| 2 | Normal hours: time present beyond the overtime makes up lateness, also when Odoo's company tolerance ignores the stay (D6); `test_late_made_up_by_short_stay` | done | 2026-11-08, one run: `-u`, `exit=0`, 18 tests, 0 failures; May 2026 compared again on the test copy: no worker's days worked below the old summaries. Found by comparing May 2026 on the test copy, where 138 workers lost 1.3 days in total: a worker 7 minutes late who stayed 32 minutes lost the 7 minutes, against AD-04 |
| 3 | Attendance corrections (Technical Design v0.6 PTD-22): a *Correction Reason* on `hr.attendance`, shown on Odoo's attendance form and list; the day figures flag a date with a corrected attendance and carry its reasons; two tests | done | 2026-11-12, one run: `-u`, `exit=0`, 20 tests, 0 failures; UI checked by Peter: *Correction Reason* on the attendance form and list |
| 4 | Controlled corrections, per company (D14–D19, divergence 6): *Control Corrections* on the company; an attendance added or changed by hand is marked *Changed by Hand* by the module, whatever the user types; a hand change needs a *Correction Reason* in the same save; only attendance administrators delete; the day figures flag marked attendances; version 18.0.1.1.0 | done | 2026-12-08: `-u hr_attendance_day --test-enable`, 473 post-tests (31 here, 257 `l10n_vn_payroll`, 48 payment, 91 contract documents, 32 garment, 14 account), 1 failure: `test_mark_alone_flags_day`, the day figures still set `corrected` from reasons only (D13 not coded); fixed in `hr_employee.py`, rerun with `--test-tags /hr_attendance_day`: 31 passed. UI checked by Peter on the test copy: the switch, a change refused without reason and marked with one, the filter, an officer refused deleting, a closed period's attendance refused until reopened |

## Divergences from the design

| # | Design | This module | Reason |
|---|---|---|---|
| 1 | Note §4: depends on `hr_attendance` only | also `hr_contract` | Calendars come from contracts on the instance, and with `hr_contract` installed an employee's calendar periods are their contracts (`hr_contract/models/hr_employee.py:149`). Depending on it makes the result the same in every database and in the tests. Payroll installs it anyway |
| 2 | Note §3: expected hours from `hr.employee._get_expected_attendances()`, lunch from `_employee_attendance_intervals(lunch=True)` | scheduled, expected and lunch intervals from the calendar methods of each calendar period (D3) | One source of periods for all three. `hr_contract` builds expected hours the same way, per contract (`hr_contract/models/hr_employee.py:247-264`), so the result matches Odoo's overtime |
| 3 | Note §4: the method returns `{date: figures}` | `{employee id: {date: figures}}` | It is batched over employees |
| 4 | Note §4: a calendar line starting at 00:00 that continues one ending at 24:00 belongs to the day before | calendars whose shifts cross midnight are not supported (D4) | Odoo's overtime reads the expected intervals only up to midnight after the last attendance date (`hr_attendance/models/hr_attendance.py:394-395`), so a 22:00–06:00 shift is planned as 2 hours and its overtime is wrong. Route A takes Odoo's overtime as it is; no calendar on the instance crosses midnight. A shift ending at 24:00 and presence running past midnight are handled |
| 5 | Note v0.2 §9: overrides no method, inherits no Odoo view, writes no Odoo record | adds a field to `hr.attendance` and inherits its form and list views (step 3) | A reason must sit on the attendance it explains, entered where attendance is entered; additive, and the method still writes nothing |
| 6 | Technical Design v0.6 PTD-22, D12: entering the reason is the user's responsibility; nothing sets anything automatically | with *Control Corrections* on (step 4), the module marks hand changes itself, refuses one without a reason and keeps deleting to attendance administrators; off, step 3's behaviour | The reason alone could not show a change made without one: the times were then paid as scanned (Peter, 2026-12-08) |

## Decisions

| # | Decision |
|---|---|
| D1 | **One reader, no storage:** `hr.employee._attendance_days(date_from, date_to)` computes from Odoo's data at each call and returns plain dictionaries. It writes nothing (AD-01) |
| D2 | **As superuser:** the method reads as superuser for the employees it is given. It is a private method (leading underscore), so it cannot be called through RPC; its callers decide who sees the figures |
| D3 | **Intervals per calendar period:** for each period of `_get_calendar_periods()` and its calendar, scheduled intervals from `_attendance_intervals_batch()`, lunch from `_attendance_intervals_batch(lunch=True)`, expected intervals from `_work_intervals_batch()` (leave and public holidays removed), with `tz` the employee's `tz` when set, else none (the calendar's), as `hr_contract` does. Dates outside every period have no scheduled hours |
| D4 | **The work day:** an attendance belongs to the local date of its check-in in `employee._get_tz()`, as in Odoo's overtime (`hr_attendance.py:296-304`); an interval belongs to the local date of its start. Odoo merges touching intervals (`resource/models/utils.py:117-131`), so quilting's two shifts are one interval 06:00–22:00. The intervals are read from one day before `date_from` to two days after `date_to`, so presence running past midnight meets the next day's schedule and night window. Calendars whose shifts cross midnight are not supported (divergence 4) |
| D5 | **How much time is Odoo's** (AD-02): *D* = the sum of `hr.attendance.overtime.duration` for the employee and date with `adjustment` False; *V* = the sum over the day's attendances of max(0, `validated_overtime_hours`) |
| D6 | **The figures** (note §5): `normal_hours` = 0 without attendance, else max(0, min(`expected_hours`, max(`expected_hours` + min(0, *D*), `worked_hours` − max(0, *D*)))): Odoo's figure keeps the grace period, and the time present beyond the overtime makes up lateness even when Odoo's company tolerance ignores the stay (step 2); `overtime_hours` = min(max(0, *D*), *V*); `unapproved_hours` = max(0, *D*) − `overtime_hours`; `day_hours` = the calendar's `paid_day_hours`, else `scheduled_hours`; `days_worked` = `normal_hours` ÷ `day_hours`, 0 when `day_hours` is 0 |
| D7 | **Night** (AD-07): the window from `night_start` to `night_end` of the date's calendar, crossing midnight when the start is later than the end, taken for the date and the days before and after. `normal_night_hours` = \|*P* ∩ *S* ∩ *N*\|; `overtime_night_hours` = min(`overtime_hours`, \|(*P* − *S*ₐₗₗ − *L*ₐₗₗ) ∩ *N*\|), where *S*ₐₗₗ and *L*ₐₗₗ are the expected and lunch intervals of the whole range, so presence running into the next day's schedule is not taken as overtime |
| D8 | **Late arrival and early leave** (AD-08): references are the first expected interval's start and the last one's end on the date. On a calendar with `paid_day_hours`, the references are instead the start and end of the calendar line nearest to the first check-in and last check-out. The lines are the records of the date's scheduled intervals, placed on the date or the next day by their `dayofweek`, with `hour_to` 24 as midnight. Minutes are whole, from 0; `late` and `early_leave` are minutes above the company's `overtime_employee_threshold` |
| D9 | **Absent and incomplete:** `absent` when `expected_hours` > 0 and the date has no attendance at all; `incomplete` when one of the date's attendances has no check-out. Open attendances count for neither presence nor overtime (Odoo computes no overtime for that day) |
| D10 | **Day type:** `holiday` when a public holiday covers the date: a `resource.calendar.leaves` with no resource, calendar the date's or none, company the employee's or none, whose local dates span it. Else `rest` when `scheduled_hours` is 0, else `workday` |
| D11 | **Which dates:** every date in the range with scheduled hours or an attendance. Hours are rounded to 4 decimals |
| D12 | **The correction reason** (step 3): `hr.attendance.correction_reason`, a Char, empty for a scanned attendance. An attendance added or changed by hand carries it: a forgotten check-in or check-out, off-site work, a probation day without scans. Entering it is the user's responsibility; nothing sets it automatically |
| D13 | **Corrected dates** (step 3, step 4): a date is `corrected` when one of its attendances (open ones included) has `changed_by_hand` (step 4) or a correction reason; `correction_reasons` lists their distinct reasons in check-in order, so a date marked without a reason has `corrected` True and `correction_reasons` empty |
| D14 | **Control per company** (step 4): `res.company.attendance_correction_control`, default False, set in *Attendances → Configuration*, block *Corrections*. An attendance is controlled when its employee's company has it. Off, the module behaves as in step 3: nothing is marked or refused. Off by default so that other modules' tests, which create attendances freely, run unchanged |
| D15 | **Added by hand** (step 4): a controlled attendance created without the context key `import_file` and with an `in_mode` that is not a machine mode (`kiosk`, `systray`, `technical`; absent means core's default `manual`). Odoo's import sets `import_file` (`base_import/models/base_import.py:1452`); the kiosk and the systray create with `in_mode` from `_attendance_action_change()` (`hr_attendance/models/hr_employee.py:172-192`). The form, scripts and the API create with neither. A context key is not a security boundary: an API caller could pass `import_file`; the creating user stays on the record |
| D16 | **Changed by hand** (step 4): a write on a controlled attendance that gives `employee_id`, `check_in` or `check_out` a value different from the record's, unless the values carry an `out_mode` that is a machine mode (`kiosk`, `systray`, `technical`, `auto_check_out`): the kiosk's and the systray's check-out completing an open attendance (`hr_employee.py:195-204`) and Odoo's automatic check-out. An import updating existing rows, a check-out typed on the form, an attendance moved to another employee are hand changes. `hr_attendance_normalize` moves times inside these creates and writes, so its changes follow the act that carries them. Writing the reason alone, or a time equal to the stored one, is no change |
| D17 | **The mark** (step 4): `hr.attendance.changed_by_hand`, set True by the module on an attendance added or changed by hand and never cleared. A value for it in the values of `create` or `write` is dropped, unless the module writes it itself |
| D18 | **The reason in the same save** (step 4): after a create or write that adds or changes a controlled attendance by hand, the attendance must hold a `correction_reason`, given in the values or already on the record; otherwise `UserError` *Enter a Correction Reason: this attendance is added or changed by hand.* Emptying the reason of a controlled, marked attendance raises the same. A later edit of an attendance that keeps its first reason passes: Check In and Check Out are tracked in its chatter (`hr_attendance/models/hr_attendance.py:42-43`), which shows each change, its user and both times |
| D19 | **Deleting** (step 4): a controlled attendance is deleted only by an attendance administrator (`hr_attendance.group_hr_attendance_manager`) or the superuser; others get `AccessError` *Only attendance administrators delete attendances: correct the attendance instead.* A deletion leaves no record to mark |

## Folder structure

```
hr_attendance_day/
├── __init__.py
├── __manifest__.py
├── migrations/
│   └── 18.0.1.1.0/
│       └── post-migrate.py          (step 4)
├── models/
│   ├── __init__.py
│   ├── hr_attendance.py             (step 3)
│   ├── hr_employee.py
│   ├── res_company.py               (step 4)
│   ├── res_config_settings.py       (step 4)
│   └── resource_calendar.py
├── views/
│   ├── hr_attendance_views.xml      (step 3)
│   ├── res_config_settings_views.xml (step 4)
│   └── resource_calendar_views.xml
├── readme/
│   ├── DESCRIPTION.md
│   └── USAGE.md
└── tests/
    ├── __init__.py
    ├── common.py
    ├── test_attendance_days.py
    └── test_corrections.py          (step 4)
```

No `security/` folder: the module adds no model.

## Manifest

| Key | Value |
|---|---|
| `name` | `Attendance Daily Figures` |
| `summary` | `Per-day normal hours, overtime with its night part, late arrivals and absences, derived from Odoo's attendance` |
| `version` | `18.0.1.1.0` (step 4) |
| `author` | `1-Aria` |
| `website` | `https://github.com/1-Aria/odoo-qms-pms` |
| `license` | `AGPL-3` |
| `category` | `Human Resources/Attendances` |
| `depends` | `hr_attendance`, `hr_contract` |
| `data` | `views/resource_calendar_views.xml`, `views/hr_attendance_views.xml` (step 3), `views/res_config_settings_views.xml` (step 4) |
| `installable` | `True` |

## Python packages

| File | Content |
|---|---|
| `__init__.py` | `from . import models` |
| `models/__init__.py` | `from . import resource_calendar`, `from . import hr_employee` |
| `tests/__init__.py` | `from . import test_attendance_days` |

## Models

### `resource.calendar` — `models/resource_calendar.py`

`_inherit = "resource.calendar"`.

| Field | Type | Attributes |
|---|---|---|
| `paid_day_hours` | Float | string *Hours per Paid Day*, help *Hours that make one paid day. Empty: the day's scheduled hours. Set it on a calendar that combines shifts, so that each shift worked counts as a day.* |
| `night_start` | Float | string *Night From*, default 22.0 |
| `night_end` | Float | string *Night To*, default 6.0 |

**`_check_attendance_day_hours`** — `@api.constrains("paid_day_hours", "night_start", "night_end")`, `ValidationError`: `paid_day_hours` ≥ 0; `night_start` and `night_end` between 0 and 24.

### `hr.employee` — `models/hr_employee.py`

`_inherit = "hr.employee"`.

| Method | Behaviour |
|---|---|
| `_attendance_days(date_from, date_to)` | Dates (`datetime.date`), both included. Returns `{employee.id: {date: figures}}` for the employees in `self` (D1, D2, D11), the figures below |

Per employee, in order:

1. The range: local midnight of `date_from` − 1 day to local midnight of `date_to` + 2 days, in `_get_tz()`, as aware UTC datetimes (D4).
2. Periods from `_get_calendar_periods(start, stop)`; per period, the three interval sets (D3), joined over the periods, and the period calendar of each date.
3. Public holidays over the range (D10).
4. Attendances whose check-in falls in the local dates `date_from`…`date_to`, grouped by date (D4).
5. *D* per date from `hr.attendance.overtime` (D5).
6. Per date with scheduled hours or an attendance: the figures (D6–D10).

**Figures per date:**

| Key | Type | Rule |
|---|---|---|
| `day_type` | str | D10 |
| `scheduled_hours` | float | length of the date's scheduled intervals |
| `expected_hours` | float | length of the date's expected intervals (*S*) |
| `worked_hours` | float | sum of the closed attendances' `worked_hours` |
| `normal_hours`, `day_hours`, `days_worked` | float | D6 |
| `normal_night_hours` | float | D7 |
| `overtime_hours`, `unapproved_hours` | float | D6 |
| `overtime_night_hours` | float | D7 |
| `late_minutes`, `early_leave_minutes` | int | D8 |
| `late`, `early_leave` | bool | D8 |
| `absent`, `incomplete` | bool | D9 |

### `hr.attendance` — `models/hr_attendance.py` (step 3)

`_inherit = "hr.attendance"`.

| Field | Type | Attributes |
|---|---|---|
| `correction_reason` | Char | string *Correction Reason*, help *Why this attendance was added or changed by hand. Payroll lists corrected days for review.* |

### `hr.employee` figures added (step 3)

| Key | Type | Rule |
|---|---|---|
| `corrected` | bool | D13 |
| `correction_reasons` | list of str | D13 |

`models/__init__.py` gains `from . import hr_attendance`.

### `hr.attendance` — step 4 additions

`MACHINE_IN = ("kiosk", "systray", "technical")`, `MACHINE_OUT = ("kiosk", "systray", "technical", "auto_check_out")`, module constants.

| Field | Type | Attributes |
|---|---|---|
| `changed_by_hand` | Boolean | string *Changed by Hand*, readonly, `copy=False`, index; help *Added or changed by a person, not by the import, the kiosk or the systray. Payroll lists such days for review.* |

| Method | Behaviour |
|---|---|
| `_correction_controlled()` | the records whose employee's company has `attendance_correction_control`, read as superuser (D14) |
| `_correction_hand_created(vals)` | `@api.model`: True when `import_file` is not in the context and `vals.get("in_mode")` is not in `MACHINE_IN` (D15) |
| `_correction_hand_changed(vals)` | the records of `self` changed by hand by `vals` (D16): none when `vals.get("out_mode")` is in `MACHINE_OUT`; else those for which `employee_id`, `check_in` or `check_out` is in `vals` with a value different from the record's (datetimes compared after `fields.Datetime.to_datetime`, the employee by id) |
| `create(vals_list)` | `@api.model_create_multi`. Drops `changed_by_hand` from each `vals` unless the context has `attendance_correction_mark`. For each `vals` whose employee's company is controlled and `_correction_hand_created(vals)`: `UserError` (D18) without a `correction_reason`, else `changed_by_hand` True in `vals`. Then `super()` |
| `write(vals)` | Drops `changed_by_hand` unless the context has `attendance_correction_mark`. `hand` = `self._correction_controlled()._correction_hand_changed(vals)`, taken before `super()`. `UserError` (D18) when `correction_reason` is in `vals` and empty while one of `self._correction_controlled()` has `changed_by_hand`, or when one of `hand` has no reason after the write (`vals["correction_reason"]` when given, else its own). `super().write(vals)`, then `hand.with_context(attendance_correction_mark=True).write({"changed_by_hand": True})` |
| `unlink()` | D19: unless `self.env.su` or the user has `hr_attendance.group_hr_attendance_manager`, `AccessError` when `self._correction_controlled()` is not empty. Then `super()` |

### `res.company` — `models/res_company.py` (step 4)

| Field | Type | Attributes |
|---|---|---|
| `attendance_correction_control` | Boolean | string *Control Attendance Corrections*, default False; help *Mark attendances added or changed by hand, require a correction reason for them, and let only attendance administrators delete attendances.* |

### `res.config.settings` — `models/res_config_settings.py` (step 4)

`attendance_correction_control`: related `company_id.attendance_correction_control`, `readonly=False`.

`models/__init__.py` gains `from . import res_company` and `from . import res_config_settings`.

## Views — `views/resource_calendar_views.xml`

| XML id | Inherits | Change |
|---|---|---|
| `resource_calendar_form` | `resource.resource_calendar_form` | after `//field[@name='hours_per_day']`: `paid_day_hours`, `night_start`, `night_end`, each `widget="float_time"` |

## Views — `views/hr_attendance_views.xml` (step 3)

| XML id | Inherits | Change |
|---|---|---|
| `hr_attendance_view_form` | `hr_attendance.hr_attendance_view_form` | `correction_reason` after `check_out` |
| `view_attendance_tree` | `hr_attendance.view_attendance_tree` | `correction_reason` after `check_out`, `optional="show"` |

The manifest's `data` gains `views/hr_attendance_views.xml`.

### Step 4 view changes

| XML id | Inherits | Change |
|---|---|---|
| `hr_attendance_view_form` | (as above) | `changed_by_hand` after `correction_reason` |
| `view_attendance_tree` | (as above) | `changed_by_hand` after `correction_reason`, `optional="hide"` |
| `hr_attendance_view_filter` (new) | `hr_attendance.hr_attendance_view_filter` | after `//filter[@name='nocheckout']`: filter *Changed by Hand* `changed_by_hand`, domain `[('changed_by_hand', '=', True)]` |
| `res_config_settings_view_form` (new, `views/res_config_settings_views.xml`) | `hr_attendance.res_config_settings_view_form` | after `//block[@name='overtime_settings']`: a block *Corrections* (`name="attendance_correction_settings"`) with one setting *Control Corrections* holding `attendance_correction_control` and the field's help as its text |

The manifest's `data` gains `views/res_config_settings_views.xml`; `version` `18.0.1.1.0`.

## Migration — `migrations/18.0.1.1.0/post-migrate.py` (step 4)

In SQL: `changed_by_hand` True on attendances with a non-empty `correction_reason`, so the corrections typed before the control keep their meaning (D13).

## Readme

| File | Content |
|---|---|
| `readme/DESCRIPTION.md` | What a day's figures are and where each comes from: Odoo's expected hours, worked hours, overtime and its approval; the module's day type, night part, days worked, late arrival, early leave and absence. No screens: other modules (payroll) read them |
| `readme/USAGE.md` | The settings that shape the figures: the two tolerances in *Attendances → Configuration* (the grace period and the overtime minimum) and their recompute of all past overtime when changed; *Hours per Paid Day* for a calendar that combines shifts; the night window on the calendar |

## Tests

`@tagged("post_install", "-at_install")`: the fixtures create employees, whose work contacts are `res.partner` records. No import from a core `tests` package.

### `tests/common.py` — `AttendanceDayCase(TransactionCase)`

Holds no test methods.

**Fixtures** (`setUpClass`):
- `company`: a new company, `overtime_employee_threshold` 5, `overtime_company_threshold` 48, `attendance_overtime_validation` `no_validation`.
- `day_calendar`, tz `Asia/Ho_Chi_Minh`: Monday–Saturday 07:30–11:30 and 13:00–17:00, with lunch 11:30–13:00.
- `shift_calendar`: Monday–Saturday 06:00–14:00 and 14:00–22:00, `paid_day_hours` 8.
- `night_calendar`: Monday–Saturday 16:00–24:00, no lunch.
- `employee` in `company`, tz `Asia/Ho_Chi_Minh`, with an open contract on `day_calendar` from 2026-01-01.

**Helpers:**
- `_hire(calendar, date_start, date_end=None)`: a new employee with an open contract on that calendar.
- `_scan(employee, day, start, end=None)`: an attendance with local times on that date; `end` the next day when earlier than `start`; no check-out when `end` is None. Created with the context `import_file` (step 4): a scan is an import
- `_days(employee, date_from, date_to=None)` returns `_attendance_days(...)[employee.id]`.

The base week is 2026-10-05 (Monday) to 2026-10-11 (Sunday).

### `tests/test_attendance_days.py` — `TestAttendanceDays(AttendanceDayCase)`

| Test | Scans (local) | Asserts |
|---|---|---|
| `test_on_time_short_stay` | Mon 07:30–17:30 | `workday`; scheduled and expected 8; normal 8; days 1; overtime 0; not late |
| `test_overtime` | Mon 07:30–18:00 | overtime 1; normal 8; night 0 |
| `test_late_within_grace` | Mon 07:34–17:00 | normal 8; `late_minutes` 4; `late` False |
| `test_late_beyond_grace` | Mon 07:45–17:00 | normal 7.75; days 0.9688; `late_minutes` 15; `late` True |
| `test_late_made_up` | Mon 07:45–18:15 | normal 8; overtime 1; `late` True |
| `test_late_made_up_by_short_stay` (step 2) | Mon 07:37–17:32 | normal 8 (the 32 minutes make up the 7 late); overtime 0 (within the company tolerance); `late` True |
| `test_afternoon_only` | Mon 13:00–17:00 | normal 4; days 0.5; `late_minutes` 330 |
| `test_early_leave` | Mon 07:30–16:00 | normal 7; `early_leave_minutes` 60; `early_leave` True |
| `test_rest_day` | Sun 07:30–11:30 | `rest`; scheduled 0; normal 0; overtime 4 |
| `test_public_holiday` | a public holiday on Wed; Wed 07:30–11:30 | `holiday`; expected 0; overtime 4; normal 0 |
| `test_half_day_leave` | a leave for the employee's resource Thu 07:30–11:30; Thu 13:00–17:00 | expected 4; normal 4; days 0.5; not late; not absent |
| `test_absent` | none on Fri | `absent` True; normal 0; days 0 |
| `test_incomplete` | Sat 07:30, no check-out | `incomplete` True; overtime 0; not absent |
| `test_unapproved` | validation `by_manager`; Mon 07:30–18:00 with validated 0.5 | overtime 0.5; unapproved 0.5 |
| `test_shift_calendar` | employee on `shift_calendar`: Mon 06:00–14:00, Tue 14:00–22:00, Wed 06:00–22:00, Thu 06:00–22:30, Fri 06:00–23:30 | scheduled 16 each; days 1, 1, 2, 2, 2; Tue not late (nearest start 14:00); overtime 0, 0, 0, 0, 1.5; Fri night overtime 1.5 |
| `test_night_shift` | employee on `night_calendar`: Mon 16:00–24:00; Tue 16:00–Wed 01:30 | Mon: scheduled 8, normal 8, normal night 2 (22:00–24:00), overtime 0. Tue: normal 8, normal night 2, overtime 1.5, all at night; the attendance counts on Tuesday only |
| `test_two_contracts` | employee on `day_calendar` until 2026-10-07, then `shift_calendar` | scheduled 8 on Mon–Wed, 16 on Thu–Sat; `day_hours` 8 throughout |
| `test_batch` | two employees, one scan each | both employees in the result, each with its own figures |
| `test_correction_flagged` (step 3) | Mon 07:30–17:00 with reason *Forgot check-out*: `corrected` True, `correction_reasons` `['Forgot check-out']`; Tue scanned: `corrected` False, `correction_reasons` `[]` |
| `test_correction_on_open_attendance` (step 3) | Sat 07:30 without check-out, reason *Forgot check-out*: `corrected` True and `incomplete` True |

**Expected count:** 20 tests (17 in step 1, 18 after step 2).

### `tests/test_corrections.py` — `TestCorrections(AttendanceDayCase)` (step 4)

`setUpClass`: `company.attendance_correction_control` True; users `officer` (*Officer: Manage attendances*) and `administrator` (attendance *Administrator*), both in `company` only, used through `self.env(user=..., context=dict(self.env.context, allowed_company_ids=[company.id]))`. Helper `_by_hand(employee, day, start, end, **vals)` creates without `import_file`.

| Test | Asserts |
|---|---|
| `test_off_by_default` | an employee of a new company without the control: an attendance created by hand without reason is saved, not marked; its times changed: not marked (positive control of D14) |
| `test_import_not_marked` | `_scan`: `changed_by_hand` False, no reason needed |
| `test_kiosk_not_marked` | `employee._attendance_action_change({"mode": "kiosk"})` twice: one attendance, `in_mode` and `out_mode` *kiosk*, not marked |
| `test_hand_create_needs_reason` | `_by_hand` without reason: `UserError`; with *Forgot check-in*: marked; the date `corrected` with that reason |
| `test_edit_needs_reason` | a scan's `check_out` changed without reason: `UserError`; with *Power cut*: marked, the date `corrected` |
| `test_open_closed_by_hand` | a scan without check-out, `check_out` written without `out_mode`: `UserError`; with a reason: marked |
| `test_no_change_not_marked` | writing the stored `check_in` again, and writing only a reason: not marked |
| `test_employee_change_marked` | a scan moved to another employee of the company with a reason: marked |
| `test_mark_kept` | a marked attendance written `changed_by_hand` False: still True; a scan created with `changed_by_hand` True: False; emptying the reason of a marked attendance: `UserError` |
| `test_mark_alone_flags_day` | a marked attendance whose reason is emptied with the control off: the date `corrected` True, `correction_reasons` `[]` |
| `test_delete_restricted` | a new employee whose *Attendance Manager* is the officer (core's officer rule, `hr_attendance_rule_attendance_manager_restrict`); the officer corrects one of its scans with a reason (positive control of access), then deleting it: `AccessError`; the administrator deleting the other: succeeds |

**Expected count after step 4:** 20 + 11 = 31.

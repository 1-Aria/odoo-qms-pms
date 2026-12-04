# hr_attendance_normalize

Scanned attendance times are moved to the working schedule's shift start or end when they fall within a window set
per company, at the moment the attendance is recorded: a check-in when the attendance is created (an import, the
kiosk, the systray, a manual entry), a check-out when it is first set. The time the machine recorded is kept beside
the normalized one. Normalizing before the record is saved means Odoo computes overtime once, on the normalized times.
Generic, in OCA's `<base_module>_<feature>` form, with unprefixed field names; OCA `hr-attendance` 18.0 has no such
module. First use: the garment company's early check-ins, until now moved by hand with the server action *Normalize
Attendance* (id 1045 on production), which writes each attendance separately and recalculates its overtime each time.

## Steps

| # | Scope | Status | Result |
|---|---|---|---|
| 1 | Four windows per company; check-in normalized at creation, check-out when first set; the original times kept; public holidays, flexible schedules and rest days left alone | done | 2026-12-04: `-i` on the test database, 16 post-tests passed; an import of November attendance checked in the UI (Peter) |
| 2 | The shift of each end chosen by where the scan falls, not by the nearest start or end; touching shifts settled by overlap; an attendance normalized when it is complete, both ends together | done | 2026-12-04: spec agreed, code written; the selection logic checked outside Odoo on 26 cases (the 20 tests' cases and a 17:30 delivery). `-u` on the test database: 20 post-tests passed (Peter) |

## Divergences from the design

| # | Design | Here | Why |
|---|---|---|---|
| 1 | Attendance design note v0.2, AD-05 (changed in v0.3 to this module): the counting window is an Odoo automation rule running the *Normalize Attendance* code on every new attendance | A module normalizes the values before the attendance is created | Peter, 2026-12-04. A rule runs after creation and rewrites the record, so Odoo computes overtime twice per attendance, and it must write records one at a time: `hr.attendance.write` reads `self.in_mode` when `check_in` is written (`hr_attendance/models/hr_attendance.py:584`), which fails for more than one record, so the batched rule code on the test database (action 1191) could never have run. The hand-run action on production writes per record and recalculates overtime per record (`:586-592`): very slow on a month's import. Production never had the rule (`base_automation` is not installed) |
| 2 | AD-05: check-ins only | Both ends, each with an early and a late window; all off by default | Peter, 2026-12-04: a generic module, useful beyond early check-ins |
| 3 | AD-OPEN-03: creation only, an edit is a deliberate correction | Kept for the check-in. A check-out is also normalized when it is first set on an open attendance | The kiosk and systray check out by writing `check_out` on the open attendance (`hr_attendance/models/hr_employee.py:193-202`); without this the check-out windows would apply to imports only. Changing a check-out already set stays a correction and is left alone. Step 2: both ends are normalized when the attendance becomes complete — at creation when both are given (imports), else at the write that sets its first check-out (kiosk, systray, closing by hand), when its check-in is normalized too. Setting the check-in at that moment is not a hand edit of it; a check-in or check-out edited on a complete attendance is still left alone |

## Decisions

| # | Decision |
|---|---|
| D1 | **Four windows per company, in minutes,** on `res.company`: early and late check-in, early and late check-out. A time inside a window is moved to the scheduled time; 0 turns that window off; a window of 1440 takes any time that day. All four are 0 by default, so the module does nothing until a company is configured, and the tests of other modules never meet it (the per-company lesson of `l10n_vn_payroll_account`) |
| D2 | **The schedule is the target; no fixed time.** A fixed time is a working schedule with one shift; a company-wide time would be wrong wherever shifts start at different times (06:00, 07:00 and 07:30 here) (Peter, 2026-12-04) |
| D3 | **Shift times come from the calendar lines, not from Odoo's work intervals.** Odoo merges touching intervals (`resource/models/utils.py:117-131`), so quilting's 06:00–14:00 and 14:00–22:00 come back as one 06:00–22:00 interval and the afternoon shift's start would be lost: a 13:30 scan would stay, and with *Hours per Paid Day* 8 (`hr_attendance_day`) the worker would be paid more than one day. Same reasoning as the attendance design note §6 and the current action |
| D4 | **The calendar in force that day:** `employee._get_calendars(day)[employee.id]` — the employee's calendar (`resource/models/resource_mixin.py:81-82`), or with `hr_contract` installed the calendar of the contract running on that date (`hr_contract/models/hr_employee.py:124-147`). No dependency on `hr_contract` |
| D5 | **The lines of the day:** `dayofweek` = the weekday; not `day_period` *lunch*; no `display_type` (section lines); on a two-week calendar, `week_type` = `resource.calendar.attendance.get_week_type(day)` (`resource/models/resource_calendar_attendance.py:62-69`); `date_from` / `date_to` empty or around the day; `resource_id` empty or the employee's resource |
| D6 | **Times in the employee's time zone** (`employee.tz`, else the calendar's, else UTC), as Odoo's overtime reads the schedule (`hr/models/hr_employee.py:652-663`, `tz=employee_timezone`) |
| D7 | **Replaced by D15 in step 2.** *Step 1:* **Nearest shift of the same local day.** A check-in is compared with the start of the line whose start is nearest to it; a check-out with the end of the line whose end is nearest to it; only lines of the local day the scan falls on count, so a late-evening scan is never moved to the next morning. A line ending at 24:00 ends at the next midnight |
| D8 | **No schedule, no change:** no calendar, a flexible calendar (`flexible_hours`: Odoo invents intervals for it, `resource/models/resource_calendar.py:383`), a weekday without lines (rest day), or a line overlapping a public holiday (`resource.calendar.leaves` without `resource_id`, `calendar_id` empty or the calendar, `company_id` empty or the employee's company) is not a shift. Work on those days is overtime as scanned. Employee time off does not remove lines: a scan on a leave day counts as worked (the attendance guide, §3) |
| D9 | **An attendance is never inverted.** When both ends are known and the normalized check-in would not be before the normalized check-out, neither is changed |
| D10 | **The original is kept.** `check_in_original` / `check_out_original` hold the scanned time when, and only when, the module moved it; read-only, not copied. A later hand edit does not touch them |
| D11 | **Batch work, one overtime computation.** `create` normalizes the whole `vals_list` before `super()`: one `_get_calendars` call per local day of the batch for all its employees, one search of public holidays over the batch's span. `super().create` then computes overtime once on the normalized times (`hr_attendance/models/hr_attendance.py:566-571`) |
| D12 | **Replaced by D16 in step 2.** *Step 1:* **The check-out on write.** `write` with a truthy `check_out` normalizes it for the attendances that had none; each such attendance whose normalized value differs is written on its own, the rest together. Odoo's own write already reads singletons when `check_out` is written (`:582-583`) |
| D13 | **A context key turns it off:** `attendance_normalize_skip`, for scripts that load times deliberately (data corrections, history) |
| D14 | **The company of the employee** gives the windows, as for Odoo's overtime tolerances (`hr_attendance/models/hr_attendance.py:413-414`) |
| D15 | **Step 2: the shift of each end by where the scan falls.** The nearest start (D7) cannot tell "late for this shift" from "early for the next": on 26 November 2026 the hand-run action moved a 10:36–14:02 attendance on *8 Hours 2 Shifts* to 14:00–14:02, about 3½ hours lost (tracking values on `prod_copy_1202d`), and a 10:30 arrival on the 07:30 schedule would go to 13:00. The shifts are those of the local days of both ends (D5, D8), sorted by start; a shift is half-open, `[start, end)` for a check-in and `(start, end]` for a check-out. **Check-in:** inside a shift S → S, the check-in is late (or on time); else (before the first shift, in a gap such as lunch) → the next shift starting after it, the check-in is early; none after it → no shift, unchanged. **Check-out:** inside a shift S → S, the check-out is early (or on time); else → the last shift ending before it, the check-out is late; none before it → unchanged. The windows (D1) then apply against that shift's start or end. A scan inside a shift is never moved to another one, except as D17 says |
| D16 | **Step 2: normalized when complete, both ends together.** At `create`, only vals with both `check_in` and `check_out` are normalized; an open attendance (check-in only) is saved as scanned. At the `write` that sets the first `check_out` of an open attendance, both ends are normalized: the check-in from `vals` when given, else the record's, and the given check-out; each such attendance is written on its own with its new values and originals (Odoo's write reads singletons when `check_in` or `check_out` is written, `hr_attendance/models/hr_attendance.py:582-585`). Odoo has computed no overtime for an open attendance, so the write's single recomputation is still the only one. A check-in or check-out written on a complete attendance is left alone (AD-OPEN-03) |
| D17 | **Step 2: touching shifts settled by overlap.** Where a shift ends exactly when the next begins (quilting's 06:00–14:00 and 14:00–22:00), a scan inside the first shift may be a late start of it or an early start of the next. A check-in inside S, when the next shift T starts at S's end, belongs to T if the attendance overlaps T longer than S: 13:30–22:00 → T, early, 14:00; 10:36–14:02 → S, late, kept. Mirrored for the check-out: inside S, when the previous shift P ends at S's start, it belongs to P if the attendance overlaps P longer than S: 06:00–14:20 → P, late by 20 minutes. Shifts separated by a gap are never ambiguous: a scan inside the morning shift is a morning scan |
| D18 | **Step 2: wording.** The field helps, the settings text and `readme/` say "the start (end) of its shift" instead of "the nearest shift start (end)", and that an attendance is normalized once it has both times |

## Folder structure

```
hr_attendance_normalize/
├── __init__.py, __manifest__.py
├── models/
│   ├── __init__.py
│   ├── res_company.py
│   ├── res_config_settings.py
│   └── hr_attendance.py
├── views/
│   ├── res_config_settings_views.xml
│   └── hr_attendance_views.xml
├── tests/
│   ├── __init__.py
│   └── test_normalize.py
└── readme/ DESCRIPTION.md, CONFIGURE.md
```

## Manifest

| Key | Value |
|---|---|
| `name` | `HR Attendance Normalize` |
| `summary` | `Move scanned check-ins and check-outs to the shift start or end within set windows` |
| `version` | `18.0.1.0.0`; step 2: `18.0.1.1.0` |
| `author` | `1-Aria` |
| `website` | `https://github.com/1-Aria/odoo-qms-pms` |
| `license` | `AGPL-3` |
| `category` | `Human Resources/Attendances` |
| `depends` | `hr_attendance` |
| `data` | `views/res_config_settings_views.xml`, `views/hr_attendance_views.xml` |
| `installable` | `True` |

## Python packages

| File | Content |
|---|---|
| `__init__.py` | `from . import models` |
| `models/__init__.py` | `from . import res_company`, `from . import res_config_settings`, `from . import hr_attendance` |
| `tests/__init__.py` | `from . import test_normalize` |

## Access

No access rules: the module adds fields to existing models only.

## Models

### `res.company` — `models/res_company.py`

`_inherit = "res.company"`

| Field | Type | Attributes |
|---|---|---|
| `attendance_normalize_in_before` | Integer | `string="Early Check-In Window"`, `default=0`, `help="Minutes. A check-in up to this long before the start of the shift it begins is moved to that start. 0: off; 1440: any earlier check-in that day."` (step 2 wording, D18) |
| `attendance_normalize_in_after` | Integer | `string="Late Check-In Window"`, `default=0`, `help="Minutes. A check-in up to this long after the start of the shift it falls in is moved to that start. 0: off."` (step 2) |
| `attendance_normalize_out_before` | Integer | `string="Early Check-Out Window"`, `default=0`, `help="Minutes. A check-out up to this long before the end of the shift it falls in is moved to that end. 0: off."` (step 2) |
| `attendance_normalize_out_after` | Integer | `string="Late Check-Out Window"`, `default=0`, `help="Minutes. A check-out up to this long after the end of the shift it ends is moved to that end; a later one is kept, overtime included. 0: off; 1440: any later check-out that day."` (step 2) |

`_sql_constraints`: `attendance_normalize_windows_positive`,
`CHECK(attendance_normalize_in_before >= 0 AND attendance_normalize_in_after >= 0 AND attendance_normalize_out_before >= 0 AND attendance_normalize_out_after >= 0)`,
*Attendance normalization windows cannot be negative.*

### `res.config.settings` — `models/res_config_settings.py`

`_inherit = "res.config.settings"`. The four fields, each `related="company_id.<same name>"`, `readonly=False`.

### `hr.attendance` — `models/hr_attendance.py`

`_inherit = "hr.attendance"`

| Field | Type | Attributes |
|---|---|---|
| `check_in_original` | Datetime | `string="Original Check In"`, `readonly=True`, `copy=False`, `help="The check-in as recorded, when it was moved to the shift start."` |
| `check_out_original` | Datetime | `string="Original Check Out"`, `readonly=True`, `copy=False`, `help="The check-out as recorded, when it was moved to the shift end."` |

As built in step 2:

| Method | Decorator | Behaviour |
|---|---|---|
| `create` | `@api.model_create_multi` | Unless the context has `attendance_normalize_skip`: `self._normalize_vals_list(vals_list)` (D11). Then `super()` |
| `write` | — | Unless skipped, and only when `vals.get("check_out")`: for each attendance without `check_out` and with an employee, `_normalize_complete(check_in, check_out)` with the check-in from `vals` when given, else the record's (D16); an attendance whose ends change is written on its own with the new `check_in` / `check_out` and the `*_original` of each moved end; the others, and every attendance that already had a check-out, with `vals` unchanged. Otherwise `super()` |
| `_normalize_vals_list` | `@api.model` | For each vals with both `check_in` and `check_out` (D16): the employee (`employee_id`, else `self._default_employee()`); skipped when the company's four windows are 0. Reads the ends with `fields.Datetime.to_datetime`. Collects the shifts with `_normalize_shifts` for every (employee, local day) of the batch in one pass (D11), then `_normalize_pair` with the shifts of both ends' days; sets the moved ends and their `*_original`. Edits the dicts in place |
| `_normalize_complete` | — | `ensure_one`. `(check_in, check_out)` → `(new_in, new_out)` for this attendance's employee: the windows; when all four are 0, the ends unchanged; else the shifts of both ends' local days and `_normalize_pair` |
| `_normalize_shifts` | `@api.model` | Unchanged from step 1: `(employee_days)` → `{(employee_id, day): [(start, end), …]}` in naive UTC. Per day: `_get_calendars(day)` on the day's employees (D4); no calendar or `flexible_hours` → no shifts (D8); the day's lines (D5) as local datetimes in the employee's time zone (D6), converted to UTC; lines overlapping a public holiday dropped (D8), the holidays read in one search for the batch's span |
| `_normalize_pair` | `@api.model` | `(windows, check_in, check_out, shifts)` → `(new_in, new_out)`. Shifts sorted by start. `_normalize_in_shift` and `_normalize_out_shift` give each end's shift; the check-in against its shift's start: earlier by at most `in_before`, or later by at most `in_after` → the start; the check-out against its shift's end: later by at most `out_after`, or earlier by at most `out_before` → the end (D1). When `new_in >= new_out`, both unchanged (D9) |
| `_normalize_in_shift` | `@api.model` | `(check_in, check_out, shifts)` → the check-in's shift or `None` (D15, D17). The shift S with `S.start <= check_in < S.end`: when the next shift T has `T.start == S.end` and `_normalize_overlap(T) > _normalize_overlap(S)`, T; else S. Without such S: the first shift with `start > check_in`, else `None` |
| `_normalize_out_shift` | `@api.model` | `(check_in, check_out, shifts)` → the check-out's shift or `None` (D15, D17). The shift S with `S.start < check_out <= S.end`: when the previous shift P has `P.end == S.start` and `_normalize_overlap(P) > _normalize_overlap(S)`, P; else S. Without such S: the last shift with `end < check_out`, else `None` |
| `_normalize_overlap` | `@api.model` | `(check_in, check_out, shift)` → the overlap of the attendance with the shift, a `timedelta` ≥ 0 |
| `_normalize_in` / `_normalize_out` / `_normalize_check_out` | — | Removed in step 2 (replaced by `_normalize_pair`, `_normalize_complete`) |

The local day of a scan is its date in the employee's time zone (D6). The shifts of an attendance are those of the local
days of both its ends, so an attendance ending after midnight still sees its own day's lines; calendars whose lines cross
midnight are not supported (as in `hr_attendance_day`).

## Views

### `views/res_config_settings_views.xml`

One record, `res_config_settings_view_form`, inheriting `hr_attendance.res_config_settings_view_form`.

| Position | Content |
|---|---|
| `//block[@name='overtime_settings']` after | `<block title="Normalize Attendance Times" name="attendance_normalize_settings">` with one `<setting company_dependent="1" string="Shift Start and End" help="Move a scanned time to the nearest shift start or end of the working schedule when it falls within these windows, as the attendance is recorded. 0 turns a window off.">`; step 2 (D18): `help="Move a scanned time to the start or end of its shift in the working schedule when it falls within these windows, once the attendance has both times. 0 turns a window off."`: the four fields, each on its own line as a label, the field (`class="text-center" style="width: 5ch;"`) and *Minutes*, as the tolerance settings above |

### `views/hr_attendance_views.xml`

| Record | Inherits | Position | Content |
|---|---|---|---|
| `hr_attendance_view_form` | `hr_attendance.hr_attendance_view_form` | `//field[@name='check_out']` after | `check_in_original`, `check_out_original`, each `invisible="not <field>"` |
| `view_attendance_tree` | `hr_attendance.view_attendance_tree` | `//field[@name='check_out']` after | `check_in_original`, `check_out_original`, each `optional="hide"` |

## Tests — `tests/test_normalize.py`

`TransactionCase`, `@tagged("post_install", "-at_install")`: the fixtures create `hr.employee`, which payroll and other
modules extend. `setUpClass` makes everything in a company of its own, so no setting of the instance's companies is
changed (changing a company's overtime tolerances recomputes all its overtime):

- company *Normalize Test Co*, created with `overtime_company_threshold` 48 and `overtime_employee_threshold` 5;
- calendar *Day 7:30* (`tz` Asia/Ho_Chi_Minh, the test company): Monday to Saturday 07:30–11:30 (*morning*),
  11:30–13:00 (*lunch*), 13:00–17:00 (*afternoon*);
- calendar *Two shifts* (same zone): Monday to Saturday 06:00–14:00 and 14:00–22:00;
- employees *Day worker* and *Shift worker*, `tz` Asia/Ho_Chi_Minh, on those calendars, in the test company;
- a helper giving the naive UTC datetime of a local time on Monday 2026-11-02 (or another day).

Each test sets the windows it needs on the test company.

| Test | Asserts |
|---|---|
| `test_off_by_default` | Windows 0: a 07:05 check-in stays 07:05, `check_in_original` empty |
| `test_early_check_in` | `in_before` 1440: 07:05 → 07:30, `check_in_original` 07:05 |
| `test_early_window_limit` | `in_before` 20: 07:05 stays (25 minutes early); 07:15 → 07:30 |
| `test_late_grace` | `in_after` 5: 07:33 → 07:30; 07:40 stays |
| `test_after_lunch` | `in_before` 1440: 12:50 → 13:00; step 2: 11:40 (in the lunch gap) → 13:00, while 11:20 (inside the morning shift) stays (D15). Step 1 had 11:20 → 13:00 (the lunch line is not a shift, D5) |
| `test_second_shift` | `in_before` 1440, shift worker: 13:30 → 14:00, 05:40 → 06:00 (the lines, not the merged interval, D3) |
| `test_check_out_windows` | `out_after` 48: 17:30 → 17:00, 17:50 stays; `out_before` 10: 16:55 → 17:00, 16:40 stays |
| `test_no_inversion` | `in_before` 1440: check-in 06:00, check-out 07:00 stay (D9) |
| `test_rest_day_and_holiday` | `in_before` 1440: a Sunday 07:05 stays; a public holiday of the test company on Tuesday 2026-11-03: 07:05 stays (D8) |
| `test_flexible_calendar` | `in_before` 1440, the day worker's calendar set to `flexible_hours`: 07:05 stays |
| `test_kiosk_check_out` | `out_after` 48: an open attendance from 07:30; `write` check-out 17:20 → 17:00 with `check_out_original` 17:20; a second `write` of check-out 17:25 is kept (D12). Step 2: also `in_before` 1440 and an open attendance from 07:05 on another day: it stays 07:05 while open; the `write` of check-out 17:00 moves the check-in to 07:30 with `check_in_original` 07:05 (D16) |
| `test_hand_edit_kept` | `in_before` 1440: an attendance 07:30–17:00; `write` check-in 07:05 is kept (D12) |
| `test_batch` | `in_before` 1440: one `create` with four vals for both employees on two days, each normalized to its own shift |
| `test_skip_context` | `in_before` 1440: created with `attendance_normalize_skip`: 07:05 stays |
| `test_overtime_once` | `in_before` 1440, check-in 06:30, check-out 17:00: the attendance's `overtime_hours` is 0; the same times created with `attendance_normalize_skip` on another day give `overtime_hours` > 0 (the hour before the shift, beyond the 48-minute tolerance) |
| `test_contract_calendar` | Skipped unless `hr.contract` is in the registry: a contract of the day worker from 2026-11-02 on the two-shift calendar; `in_before` 1440: 05:40 → 06:00 (D4) |
| `test_late_start_two_shifts` | Step 2. `in_before` 1440, shift worker: 10:36–14:02 stays (inside the early shift, which the attendance overlaps longer than the late one, D17) — the 26 November case |
| `test_late_morning_kept` | Step 2. `in_before` 1440: 10:30–17:00 stays (inside the morning shift: late, `in_after` 0, D15) |
| `test_touching_check_out` | Step 2. `out_after` 48, shift worker: 06:00–14:20 → check-out 14:00 (late out of the early shift, D17); 14:00–22:20 → 22:00 |
| `test_open_attendance_waits` | Step 2. `in_before` 1440: an attendance created with a 07:05 check-in and no check-out stays 07:05, `check_in_original` empty (D16) |

Step 2: 20 post-tests.

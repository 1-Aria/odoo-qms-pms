# qms_quality_report_mes

Bridge between `qms_quality_report` and `mes_capture`: an inspection's work centre is the line its order's bundles
were sewn on, when they share one, before the work orders' work centre. Installed automatically with both modules.
Design: `docs/QMS-PMS/QMS Quality Reporting — Design.md` D4 (amended 2026-12-22) and §8.2;
`docs/IE-MES/IE_Technical_Design_v1.0.md` TD-81; IE spec DEC-44.

## Steps

| # | Scope | Status | Result |
|---|---|---|---|
| 1 | The bundles' line in `qms_workcenter_id`; existing inspections recomputed at install. Tests (3) | done | 2026-12-22, `-i` with tests: `exit=0`, 3 post-tests; `-u qms_quality_report` with tests: `exit=0`, 21 post-tests. UI checked by Peter: QC-000598 and QC-001020 (WH/MO/01784) moved from Chuyền Ngọc 1, the work orders' work centre, to Chuyền Đời, the bundles' line, in Inspection Analysis |

## Decisions

| # | Decision |
|---|---|
| D1 | **The line.** `qc.inspection._compute_qms_workcenter_id` is extended: the lines of `production_id.mes_bundle_ids` that are not cancelled; exactly one → that line; more than one → empty, as several work centres are in `qms_quality_report` (its D5); none → `super()`, the work orders' single work centre. Bundles moved to a backorder count on the backorder's inspections. The dependencies add `production_id.mes_bundle_ids.line_id` and `production_id.mes_bundle_ids.state` to `qms_quality_report`'s |
| D2 | **Existing inspections** are recomputed by a `post_init_hook`: the inspections with a production order go through `env.add_to_compute` for `qms_workcenter_id`, then are flushed. A new dependency does not recompute stored values on its own |
| D3 | **No view, field or access** of its own: the report's grouping by work centre (`qms_quality_report`) shows the result |

## Folder structure

```
qms_quality_report_mes/
├── __init__.py              (models, post_init_hook)
├── hooks.py                 (post_init_hook, D2)
├── __manifest__.py
├── models/
│   ├── __init__.py
│   └── qc_inspection.py
├── tests/
│   ├── __init__.py
│   └── test_workcenter.py
└── readme/
    └── DESCRIPTION.md
```

## Manifest

| Key | Value |
|---|---|
| `name` | `QMS Quality Report – MES` |
| `summary` | `The line its bundles were sewn on as the inspected order's work centre` |
| `version` | `18.0.1.0.0` |
| `author`, `website`, `license` | as `qms_quality_report` |
| `category` | `Management System` |
| `depends` | `qms_quality_report`, `mes_capture` |
| `data` | none |
| `post_init_hook` | `post_init_hook` |
| `auto_install` | `True` |
| `installable` | `True` |

## Models

### `qc.inspection` — `models/qc_inspection.py`

`_compute_qms_workcenter_id`, re-declared with D1's dependencies; the field itself is unchanged.

## Tests

`tests/test_workcenter.py`, `@tagged("post_install", "-at_install")`, on `mes_capture`'s fixtures (`MesCaptureFlow`), with a third line and inspections created on the production order:

| Test | Asserts |
|---|---|
| `test_bundles_line_first` | an order whose work orders use one work centre and whose bundles are on another line: the inspection's work centre is the bundles' line; a cancelled bundle on a third line does not count |
| `test_bundles_on_two_lines` | bundles on two lines: empty |
| `test_without_bundles` | no bundles: the work orders' work centre, as in `qms_quality_report` |

`qms_quality_report`'s own tests run unchanged.

## Readme

| File | Content |
|---|---|
| `readme/DESCRIPTION.md` | Inspection Analysis and Defect Analysis group by the line the order's bundles were sewn on, when they share one; otherwise by the work orders' work centre, as before |

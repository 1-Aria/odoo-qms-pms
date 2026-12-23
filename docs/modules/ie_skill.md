# ie_skill

Industrial engineering skill, part 6 of the IE-MES suite:
- the evaluation of every worker's skill-evaluated families at each period close, kept as history;
- the current result per worker and family: *proven*, *below* or *not yet*;
- the monthly record per worker: the approved grade, the profile's grade, the proposal;
- the IE's decisions on grades, each with its reason, user and date;
- inactivity after a long time without work.

Design: `docs/IE-MES/IE_Technical_Design_v1.0.md` §8, §10 (TD-83); business rules:
`docs/IE-MES/IE_Business_Logic_Spec_v1.1.md` §9, §11.2, §11.4 (DEC-29, DEC-12, DEC-28); expected results:
`docs/IE-MES/IE_Acceptance_Test_Cases_v1.1.md` (TC-SK-01 to 14; the family shares of TC-SK-02 to 06 are `ie_time`'s).

## Steps

| # | Scope | Status | Result |
|---|---|---|---|
| 1 | Evaluations, family results, monthly records, proposals, inactivity: the close's skill step, the records made by the worker-day rebuild, the decision history model, the close check on parameters. Access, lists, the skill matrix. `18.0.1.0.0`. Tests (17) | done 2026-12-23 | 17 post-tests; UI checked. Evaluations and proposals on screen wait for the first close (January 2027) |
| 2 | The IE's decisions: *Approve*, *Reject*, *Set Grade*; the *Grade Review* screen with the figures behind each proposal. `18.0.2.0.0`. Tests (9) | done 2026-12-23 | 26 post-tests with step 1; UI checked. *Approve* and *Reject* on a real proposal wait for the first close (January 2027) |

## Points decided (Peter, 2026-12-23)

| # | Point | Decision |
|---|---|---|
| P1 | **A grade set by hand for someone with no credits yet.** A worker graded on 28 April who starts sewing on 3 May has no credits at the April close, which would undo the grade a few days after the test | A grade set by hand counts as activity (D6; spec §9.7) |
| P2 | **Maternity leave.** Six months are 181 to 184 days, so a limit of 180 could send a worker back to G1 for having taken it | `ie.inactive_days` = 365 (spec §9.7, §12; `ie_base` step 3.4). Set on the test instance by Peter |

## Divergences from the design

Agreed and corrected in the technical design on 2026-12-23:
- **The leeway must read the monthly record, not the current family results** (§9.2, `ie_incentive`). §9.2 takes *proven by the
  period's first day* from `ie.skill.family` "as the previous close left it". The close runs `ie_skill`'s step before
  `ie_incentive`'s (§10), so by then those rows already hold the closing period's own results: a family proven at the November
  close would lose its leeway for November, not from December (TC-SK-08). `ie.worker.period.proven_family_ids` of the period
  holds what was proven on its first day.
- **A decision applies to the month it is made in, which may not be the proposal's** (§8.3; TC-SK-13). On 3 December, with
  November still open, a proposal waiting on November's record is decided for December. §8.3 writes the grade on the record that
  holds the proposal (D7).
- **No `skill_evaluated` on evaluations** (§8.1). Only skill-evaluated families are evaluated, so the snapshot would always be
  true. The family's grade is still kept.
- **Records do not go on for ever** (§8.3, §8.4). As written, every worker with a record gets another at each close, leavers
  included. A worker's records stop after the one that says *inactive*, until they work again or are graded by hand (D5).
- **No proposals for archived employees** (§8.4). A leaver's figures stay in the window for two months and would be put forward
  for decisions nobody needs (D5).
- **A missing parameter is reported before the close starts** (D8). `ie.inactive_days` joined the catalogue after the garment
  company started IE, so the company does not have it: a close would fail in the background job. *Start IE*, run again, creates
  missing parameters without changing the others.

## Decisions

| # | Decision |
|---|---|
| D1 | **The close's step.** `ie.period._ie_close_steps` is extended after `super()`: enrichment, runs, bundle minutes and worker-days (`ie_base`, `ie_time`, `ie_quality`) are final by then. It calls `_ie_skill_close()` on the closing period p, which does D2 to D6 in that order. Everything is in the close's savepoint: an error rolls all of it back, reopens the period and shows in `close_message`. |
| D2 | **Evaluation** (spec §9.3). Parameters are read on p's first day. The window is `ie.window_days` days ending on p's last day, both ends included. One grouped SQL query over `ie_worker_day_family` joined to `ie_worker_day`, for the company and the window, by worker and family, on families that are skill-evaluated now:<br>• `volume` = Σ `em_gross`; `nam` = Σ `nam_share`; `em_net` = Σ `em_gross` − Σ `dd`; `pieces` = Σ `qty` (production only); `defective` = Σ `defective_qty`.<br>• Groups without earned minutes are left out.<br>• `efficiency` = `em_net` ÷ `nam` and `defect_rate` = `defective` ÷ `pieces`, as percentages like the worker-days' metrics; 0 when the denominator is 0.<br>• **Result:** `not_evaluated` unless `volume` ≥ `ie.min_volume`, `nam` > 0 and `pieces` > 0; else `proven` when the efficiency is at least `ie.eff_min` and the defect rate at most `ie.dr_max`; else `below`. Compared on the unrounded ratios with `float_compare` at 6 digits, so an exact 80% passes.<br>• One `ie.skill.evaluation` per group, `not_evaluated` included, with the family's grade as it is now. |
| D3 | **Family results** (spec §9.4). One `ie.skill.family` row per worker and family. An evaluated family's row takes the result, the evaluation and p's last day as `result_date`; it is created at the first evaluation. A family not evaluated is not touched. |
| D4 | **The profile's grade** (spec §9.5). The worker's `proven` rows whose family is skill-evaluated now, each with the family grade of its evaluation. `ie.grades` on p's first day is a list of `[grade, families, of which Grade A]`: the highest grade whose two minimums are met, else G1. A value that is not such a list, or a grade outside G2 to G4, raises *The parameter ie.grades is not a list of [grade, families, Grade A families].* |
| D5 | **The next period's records** (spec §9.6, §9.7), for every worker with a record in p or an evaluation of p:<br>• **The record of p + 1** is found or created. `grade` = p's `grade`, unless p + 1 already has an `approve` or `manual` decision, which stands.<br>• `profile_grade` (D4) and `proven_family_ids` are written.<br>• `proposal` = `upgrade` or `downgrade`, `proposal_grade` = `profile_grade`, when the profile's grade differs from `grade`; else both empty. Set again at every close, whatever was decided before. Never for an archived employee.<br>• **Later records** (p + 2, when two months are open) take the grade in turn, each unless it has its own `approve` or `manual` decision.<br>• **A worker inactive in p and still without work** gets no further record. The next one comes from the rebuild (D9) or a grade by hand (D7), starting from the last record's grade. |
| D6 | **Inactivity** (spec §9.7; P1), before D5, for each worker with a record in p that is not already `inactive`. **Active** when, in the `ie.inactive_days` days ending on p's last day, the worker has an active credit of any kind (`credit_date`), or has a `manual` decision made (company-local date) on or after the first of those days, later than p included. Otherwise:<br>• every family row goes back to `not_yet`, without evaluation; the evaluations stay;<br>• the record of p + 1 gets `inactive`, `grade` G1 and no proposal, and an `inactivity` decision from the old grade to G1, without a user.<br>With 365: a last credit 364 days before p's last day is still in the window, so 364 full days without credits are active and 365 are not (TC-SK-10). |
| D7 | **Decisions** (step 2; spec §9.6), by IE engineers. Every decision is made for the **current period**, the one holding today (company-local), whichever record is on screen:<br>• **Approve** (one or many records with a proposal; one refusal refuses all): the current record's `grade` = `proposal_grade`.<br>• **Reject** (one record, reason required): the grade stays.<br>• **Set Grade** (any active employee of the company, reason required): the current record's `grade` = the chosen grade, which must differ. The record is created when the worker has none.<br>• Each clears the worker's proposals in open periods and writes one `ie.grade.decision` on the current record. A rejection's `grade_to` is the grade that was proposed.<br>• **Refused** when the record's period is closed, or when the company has no open period today. |
| D8 | **Decisions and the close.** The close writes the next period's records from a job. A decision therefore takes a share lock on the company's periods that are not closed (`_ie_lock("share")`), and is refused while one is `closing`: *A period is being closed. Try again in a few minutes.* The *Close* button takes the update lock, so it waits for a decision in progress.<br>**The close check** (`_ie_close_checks`): when IE parameters of the catalogue are missing for the company: *IE parameters are missing: %(codes)s. Run Start IE again to create them.* |
| D9 | **Records of the current month** (technical design §8.3). `ie.worker.day._ie_rebuild_worker` is extended after `super()`: for each rebuilt period the worker is in scope for (`_ie_in_scope`), the record is created when missing. `_ie_ensure(employee, period)`: `grade` from the worker's latest earlier record, else G1; `profile_grade` and `proven_family_ids` from the family rows as they are; no proposal, since only a close proposes. An existing record is not touched. |
| D10 | **Nobody writes by access rights.** The four models are read-only for every group; the close, the rebuild and the decisions write with elevated rights after their own checks. So the approved grade changes only through a decision or a close, and decisions are never edited or deleted. |
| D11 | **The skill matrix** (function map 8.11): a pivot of `ie.skill.family`, workers by families. A pivot shows numbers only, so `proven` is a stored Integer: 1 proven, 0 below or not yet; a family never evaluated has no row and shows an empty cell. The second measure is the efficiency of the evaluation behind the result. |

## Folder structure

```
ie_skill/
├── __init__.py, __manifest__.py
├── models/
│   ├── __init__.py
│   ├── ie_skill_evaluation.py
│   ├── ie_skill_family.py
│   ├── ie_worker_period.py
│   ├── ie_grade_decision.py
│   ├── ie_period.py
│   └── ie_worker_day.py
├── wizards/                             (step 2)
│   ├── __init__.py
│   ├── ie_grade_decide.py
│   └── ie_grade_decide_views.xml
├── security/
│   ├── ir.model.access.csv
│   └── ie_skill_security.xml
├── views/
│   ├── ie_skill_evaluation_views.xml
│   ├── ie_skill_family_views.xml
│   ├── ie_grade_decision_views.xml
│   ├── ie_worker_period_views.xml
│   └── ie_skill_menus.xml
├── tests/
│   ├── __init__.py
│   ├── common.py
│   ├── test_skill_close.py
│   └── test_grade_decisions.py          (step 2)
└── readme/
    ├── DESCRIPTION.md
    └── USAGE.md
```

## Manifest

| Key | Value |
|---|---|
| `name` | `IE Skill` |
| `summary` | `Industrial engineering skill: family results from each period close, and worker grades decided by the IE` |
| `version` | `18.0.1.0.0`; step 2 `18.0.2.0.0` |
| `author` | `1-Aria` |
| `website` | `https://github.com/1-Aria/odoo-qms-pms` |
| `license` | `AGPL-3` |
| `category` | `Manufacturing/Manufacturing` |
| `depends` | `ie_quality` |
| `data` | `security/ir.model.access.csv`, `security/ie_skill_security.xml`, `views/ie_skill_evaluation_views.xml`, `views/ie_skill_family_views.xml`, `views/ie_grade_decision_views.xml`, `views/ie_worker_period_views.xml`, `views/ie_skill_menus.xml`; step 2 adds `wizards/ie_grade_decide_views.xml` before `views/ie_worker_period_views.xml` |
| `installable` | `True` |

## Access

| Model | IE user | IE engineer |
|---|---|---|
| `ie.skill.evaluation`, `ie.skill.family`, `ie.worker.period`, `ie.grade.decision` | read | read |
| `ie.grade.decide` (step 2, transient) | – | read, write, create, unlink |

- **Multi-company:** a global rule `[('company_id', 'in', company_ids)]` on the four models.
- **Decisions:** checked in code against `ie_base.group_ie_engineer`, which the IE manager implies. *Only IE engineers decide on grades.*
- Line leaders and grant approvers imply the IE user, and so read grades and results.

## Models

`GRADES` = `G1`, `G2`, `G3`, `G4`, a Selection shared from `ie_worker_period.py`.

### `ie.skill.evaluation` — `models/ie_skill_evaluation.py`

*Skill Evaluation*, `_order` `date_from desc, employee_id, family_id`. Every field `readonly=True`.

| Field | Type | Notes |
|---|---|---|
| `period_id` | Many2one `ie.period` | required, `index=True`, `ondelete="restrict"` |
| `date_from` | Date | *Period Start*, related `period_id.date_from`, stored: `period_id` itself sorts by company |
| `employee_id` | Many2one `hr.employee` | *Worker*, required, `index=True` |
| `family_id` | Many2one `ie.family` | required, `ondelete="restrict"` |
| `family_grade` | Selection `A`, `B`, `C` | the family's grade at the close |
| `window_from`, `window_to` | Date | required |
| `volume`, `nam`, `em_net` | Float `(16, 4)` | *Volume (EM)*, *NAM*, *Earned (Net)* |
| `pieces`, `defective` | Float `(16, 4)` | |
| `efficiency`, `defect_rate` | Float `(16, 4)` | percentages; `aggregator=None`: a group shows no average of ratios |
| `result` | Selection `proven`, `below`, `not_evaluated` | *Proven*, *Below*, *Not Evaluated*; required |
| `company_id` | Many2one `res.company` | required, `index=True` |

SQL constraint: unique (`period_id`, `employee_id`, `family_id`).

Methods: `_ie_evaluate(period)` (D2), the evaluations created; `_compute_display_name` (worker · family · period).

### `ie.skill.family` — `models/ie_skill_family.py`

*Worker Skill*, `_order` `employee_id, family_id`. Every field `readonly=True`.

| Field | Type | Notes |
|---|---|---|
| `employee_id` | Many2one `hr.employee` | *Worker*, required, `index=True` |
| `family_id` | Many2one `ie.family` | required, `index=True`, `ondelete="restrict"` |
| `result` | Selection `proven`, `below`, `not_yet` | *Proven*, *Below*, *Not Yet*; required |
| `proven` | Integer | stored compute from `result`: 1 or 0 (D11) |
| `evaluation_id` | Many2one `ie.skill.evaluation` | the evaluation behind the result; empty when `not_yet` |
| `result_date` | Date | the last day of the period that gave the result |
| `efficiency`, `defect_rate` | Float `(16, 4)` | related to the evaluation, stored; `aggregator="avg"` |
| `company_id` | Many2one `res.company` | required, `index=True` |

SQL constraint: unique (`employee_id`, `family_id`).

Methods: `_ie_apply(evaluations)` (D3); `_ie_reset(employees, period)` (D6); `_ie_profile(employees, date, company)` (D4): `{employee: (grade, proven families)}`; `_ie_grade_rules(date, company)`: the checked `ie.grades`.

### `ie.worker.period` — `models/ie_worker_period.py`

*Worker Month*, `_order` `date_from desc, employee_id`. Every field `readonly=True`.

| Field | Type | Notes |
|---|---|---|
| `employee_id` | Many2one `hr.employee` | *Worker*, required, `index=True` |
| `period_id` | Many2one `ie.period` | required, `index=True`, `ondelete="restrict"` |
| `date_from` | Date | *Period Start*, related `period_id.date_from`, stored: `period_id` itself sorts by company |
| `period_state` | Selection | related `period_id.state`, not stored |
| `grade` | Selection `GRADES` | *Approved Grade*, required, default `G1`; written, never computed |
| `profile_grade` | Selection `GRADES` | *Profile's Grade*, required, default `G1` |
| `proven_family_ids` | Many2many `ie.family` | *Proven Families*: those proven on the period's first day, which the leeway reads |
| `proposal` | Selection `upgrade`, `downgrade` | |
| `proposal_grade` | Selection `GRADES` | |
| `inactive` | Boolean | set by the close: no work in the inactivity time before this period |
| `decision_ids` | One2many `ie.grade.decision` | this month's decisions |
| `history_ids` | Many2many `ie.grade.decision` | compute, not stored: all the worker's decisions |
| `evaluation_ids` | Many2many `ie.skill.evaluation` | compute, not stored: the worker's evaluations of the period before, which the proposal comes from |
| `company_id` | Many2one `res.company` | required, `index=True` |

SQL constraint: unique (`employee_id`, `period_id`).

Methods:
- `_ie_ensure(employee, period)` (D9): the record, created when missing.
- `_ie_close(period, evaluations)`: D6, then D5.
- `_ie_active_workers(employees, period)`: those with a credit or a grade by hand in the inactivity time (D6).
- `_ie_following_period(period)`; `_ie_is_decided()`: the month has an `approve` or `manual` decision; `_ie_carry_grade()`: the grade to later records (D5).
- Step 2: `_ie_check_engineer()`; `_ie_current_period(company)` (D7, D8), locked; `_ie_check_decidable(proposal)`: the period not closed and, for a proposal's decision, a proposal; `_ie_decide(kind, grade, reason)`, on the current record; `_ie_decide_proposals(kind, reason)` and `_ie_reject(reason)`; `_ie_set_grade(employee, company, grade, reason, source)`; `action_ie_approve`; `action_ie_reject` and `action_ie_set_grade`, which open the wizard.

### `ie.grade.decision` — `models/ie_grade_decision.py`

*Grade Decision*, `_order` `id desc`. Every field `readonly=True`.

| Field | Type | Notes |
|---|---|---|
| `worker_period_id` | Many2one `ie.worker.period` | required, `index=True`, `ondelete="restrict"` |
| `employee_id`, `period_id`, `company_id` | Many2one | related to it, stored; `employee_id` and `company_id` indexed |
| `kind` | Selection `approve`, `reject`, `manual`, `inactivity` | *Approved*, *Rejected*, *By Hand*, *Inactivity*; required |
| `grade_from`, `grade_to` | Selection `GRADES` | required; for a rejection, `grade_to` is the grade proposed |
| `reason` | Text | |
| `decided_by_id` | Many2one `res.users` | empty for `inactivity` |
| `decided_at` | Datetime | required |

SQL constraint `reason_required`: `CHECK (kind NOT IN ('reject', 'manual') OR reason IS NOT NULL)`; the wizard refuses a blank reason.

### `ie.period` — `models/ie_period.py`

`_ie_close_steps` (D1), `_ie_close_checks` (D8), `_ie_skill_close()`: evaluate, apply, close the records.

### `ie.worker.day` — `models/ie_worker_day.py`

`_ie_rebuild_worker` (D9).

## Wizard (step 2)

### `ie.grade.decide` — `wizards/ie_grade_decide.py`

| Field | Type | Notes |
|---|---|---|
| `kind` | Selection `reject`, `manual` | required, default `manual` |
| `worker_period_id` | Many2one `ie.worker.period` | the record with the proposal; required for `reject` |
| `employee_id` | Many2one `hr.employee` | *Worker*, required; from the record when opened on one; `check_company` |
| `company_id` | Many2one `res.company` | default the current company |
| `current_grade` | Selection `GRADES` | compute: the grade of the worker's latest record, else G1 |
| `proposal_grade` | Selection `GRADES` | related to the record; shown for `reject` |
| `grade` | Selection `GRADES` | *New Grade*; required for `manual` |
| `reason` | Text | required |

`action_confirm`: calls `_ie_reject` or `_ie_set_grade` (D7) and closes. An archived worker: *Grades are set for active workers only.* A blank reason: *Give the reason for this decision.* The same grade: *The worker already has grade %(grade)s.*

## Views and menus

| File | Content |
|---|---|
| `views/ie_skill_evaluation_views.xml` | List (period, worker, family, its grade, volume, efficiency, defect rate, pieces, result as a badge; NAM, net earned, defective and the window optional), form; search (worker, family, period; *Proven*, *Below*, *Not Evaluated*; group by worker, family, period, result) |
| `views/ie_skill_family_views.xml` | *Skill Matrix*: pivot (rows workers, columns families, measures `proven` and `efficiency`), list (worker, family, result as a badge, efficiency, defect rate, result date), form; search (worker, family; the three results; group by worker, family, result) |
| `views/ie_grade_decision_views.xml` | List and form: worker, period, kind as a badge, from, to, reason, decided by and at; search (worker, period, user; the four kinds; group by worker, kind, user, period) |
| `views/ie_worker_period_views.xml` | List (period, worker, approved grade, profile's grade, proposal as a badge, proposed grade, proven families as tags, inactive); form with the proven families, the evaluations behind them and the history; search (worker, period; *This Month*, *Open Periods*, *Proposals*, *Upgrades*, *Downgrades*, *Inactive*; group by period, grade, proposal). **Step 2:** the form's header *Approve* and *Reject* (engineers, with a proposal, period not closed) and *Set Grade* (engineers, period not closed); *Approve* in the list's header |
| `views/ie_skill_menus.xml` | *Industrial Engineering → Skill* (sequence 18): *Worker Grades* (*This Month* on), *Skill Matrix*, *Evaluations*, *Grade Decisions*. **Step 2:** *Grade Review* first (engineers; records with a proposal in open periods), *Set Grade* last (engineers; the wizard) |

All lists and forms carry `create="0" edit="0" delete="0"`. The wizard's form needs no such limit.

## Tests

All classes are `@tagged("post_install", "-at_install")`.

### `tests/common.py` — `IeSkillCommon(IeQualityCommon)`

IE starts on 1 September 2026. Families on skill-evaluated machine types beside the inherited ones, enough for TC-SK-12 (two of Grade A), and buttonholing on an automatic machine. Helpers:
- `_skill_day(worker, date, {family: (em, nam, qty, dd, defective)})`: a worker-day with family lines, written directly;
- `_skill_close(period)`: `_ie_skill_close()` alone, without the rebuild, which would replace such days;
- `_record(worker, date)`, `_result(worker, family)`, `_prove(worker, *families)`.

### Step 1: `tests/test_skill_close.py`

| Test | Asserts |
|---|---|
| `test_family_efficiency` | TC-SK-01: hemming 80.6% and 0%, *proven*; sleeve setting 59.6% and 2.11%, *below* |
| `test_window` | a day 59 days before the period's last day counts, one 60 days before does not |
| `test_exact_criteria` | exactly 80% and exactly 1.5% are *proven*; 600 minutes of volume are enough |
| `test_not_evaluated` | TC-SK-07: 500 minutes at 40% and at 90%; 900 minutes of repairs alone: `not_evaluated`, a proven family stays proven, one never evaluated gets no row |
| `test_defect_rate_gate` | TC-SK-11: 96% with 2.0% is *below*, also for a family proven before |
| `test_not_skill_evaluated` | TC-SK-04: buttonholing gets no evaluation |
| `test_result_kept` | TC-SK-10: no work in collar setting: still proven, the grade unchanged, with work in hemming only |
| `test_grades` | TC-SK-12: the six profiles |
| `test_upgrade_proposed` | TC-SK-08: sleeve setting proven at the October close: November's record has G1, profile G2, an upgrade to G2, both families; October's record is unchanged. Undecided, G2 is proposed again for December |
| `test_downgrade_proposed` | TC-SK-09: hemming *below*: approved G2 stands, a downgrade to G1; proven again, no proposal |
| `test_inactivity` | TC-SK-10: 364 days active; 365 days: rows `not_yet`, evaluations kept, G1, `inactive`, one decision without a user. The next close adds neither a decision nor a record; new credits bring a record at G1, active at the close after |
| `test_hand_grade_is_activity` | P1: a `manual` decision within the days, no credits: the grade stands and the worker is active |
| `test_carried_grade` | TC-SK-14: the grade carried to the next record and the one after; a `manual` decision in the next period stands, and carries on from there |
| `test_family_regraded` | a family regraded from B to A after its evaluation counts as B until it is evaluated again; closed evaluations do not change |
| `test_archived_worker` | figures and results as for others, no proposal |
| `test_close_end_to_end` | real credits, attendance and *Close*: records made by the rebuild at G1, evaluations and next records after the close. With `ie.grades` malformed: the period is open again with the message, and no evaluation or record is left |
| `test_access_and_check` | an IE user reads the four models and cannot write or create; a missing parameter is among the close's reasons, by code |

### Step 2: `tests/test_grade_decisions.py`

| Test | Asserts |
|---|---|
| `test_approve` | TC-SK-08: approved on 5 November: November G2, the proposal cleared, a decision with user and date; the November close proposes nothing |
| `test_reject_again` | TC-SK-08: rejected with a reason: G1 stays; proposed again at the November close; both decisions in the worker's history |
| `test_downgrade_decided` | TC-SK-09: rejected, the worker stays G2; approved, G1 for the month |
| `test_set_by_hand` | TC-SK-13: G3 by hand, then lower; a worker without a record gets one; a blank reason and the same grade refused; a waiting proposal is cleared |
| `test_two_open_months` | TC-SK-13: on 3 December, November's proposal approved: December G2, November still G1; the November close leaves December at G2 |
| `test_batch_approve` | several proposals at once; one record without a proposal refuses all |
| `test_closed_record` | TC-SK-14: a decision on a closed period's record is refused; its grade does not change |
| `test_while_closing` | refused while a period is `closing`; allowed once it is closed |
| `test_only_engineers` | a line leader and an IE user raise `AccessError` on each action; the engineer succeeds |

**Checked by hand:** the *Skill Matrix*, *Grade Review* and the wizard, as an IE engineer and as an IE user.

## Readme

| File | Content |
|---|---|
| `readme/DESCRIPTION.md` | At each period close, every worker's skill-evaluated families are judged on their efficiency and defect rate over the last weeks: *proven* or *below*. The proven families give a grade, G1 to G4. The grade pay reads changes only by a decision of the IE, on proposals made at every close |
| `readme/USAGE.md` | After each close, open *Skill → Grade Review*: approve a proposal, or reject it with a reason; one not decided is proposed again at the next close. *Set Grade* grades a worker by hand, after a test for example. A decision applies to the whole current month. *Skill Matrix* shows who has proven what. Grades need no setup at the start: everyone begins at G1. When *Close* reports missing parameters, run *Start IE* again |

# IE Module — Function Map

**Version:** v1.1 · 2026-12-11 · **v1 scope**
**Supersedes:** `Archive/IE_Module_Function_Map.md` (v0.8, 2026-10-19), kept as history. From this version the map is saved as versioned files, like the spec and the rationale. It takes the spec's version number so the set reads as one: spec, rationale and map v1.1.
**Aligned with:** `IE_Business_Logic_Spec_v1.1.md` (the rules), `IE_Framework_Rationale_v1.1.md` (the reasoning) and `MES_Specification_v0.1.md` (capture).
**Purpose:** The scope index. Every function of IE v1, with the spec section that holds its rules; what comes later and why; and what was removed. Item numbers from v0.8 are kept for traceability; new items get new numbers.

**Markers**
- *(new)*: not in v0.8.
- *(rev.)*: changed in v1.1.
- *(v1 light)*: in v1 in a reduced form.
- **Built in:** the module that holds the function. Built and checked on the test instance unless marked **To do**. Where a row says *To do (2026-12-26)*, the module still runs the rule from before that day's decisions, and the description gives the new one. State of 2026-12-26; updated with each finished step.

---

## Document set and workflow

### Documents

| Document | Role | Status |
|----------|------|--------|
| `IE_Business_Logic_Spec_v1.1.md` | **The rules of record.** Where documents disagree, the spec wins. | Current |
| `IE_Framework_Rationale_v1.1.md` | Why the rules work, with worked numbers. Paired with the spec. | Current |
| `IE_Module_Function_Map_v1.1.md` (this file) | v1 scope index | Current |
| `MES_Specification_v0.1.md` | Shop-floor capture: terminals, bundles, tickets, scans, offline, review list, security | Current |
| `Bundle Tickets — Design Note v0.1.md` | Bundles, sections and their tickets, coupons, media, printers, scanners, the pilot; how sections relate to timeSSD's groups and QMS object parts | Current |
| `IE_Acceptance_Test_Cases_v1.1.md` and `ie_reference_calc_v1.py` | Expected results. The code is correct when it reproduces them. | Current. v0.3 and `Archive/ie_reference_calc.py` are kept as history |
| `IE_Technical_Design_v1.0.md` | Models, fields, computations, modules and build order, for IE and MES | Current. v0.1–v0.4 kept as history |
| `IE_Handoff_2026-12-26.md` | Working note before Peter's reviews. Its skill part (§1–2) describes the rules before 2026-12-26; its input on self-funding (§3) still waits for that review | Until the self-funding review is written into the documents |
| `IE_Difficulty_Research_v0.2.md`, `IE_Difficulty_Grading_Framework_v0.1.md`, `IE_Difficulty_Change_Proposal_v0.1.md` | Research on difficulty grading and the proposal of 2026-12-25, adopted in part on 2026-12-26 | Input, kept. Where they differ from the spec, the spec holds |
| `IE_Design_Review_v0.1.md` | The ground-up review whose decisions (D1–D12) v1.0 is built on | Input, kept |
| `IE_Research_Brief_v0.1.md`, `IE_Research_Findings_v0.1.md` | Industry practice | Input, kept |
| `Archive/IE_Fit_Gap_v0.3.md`, `Archive/IE_Design_Note_Single_Scan_v0.1.md`, `Archive/IE_Roadmap_to_Development.md` | Earlier steps | History; their findings still hold where the spec cites them |
| Spec v0.6 and v1.0, rationale v0.6, tests v0.3, technical design v0.1–v0.4, fit-gap v0.1–v0.3, function map v0.8 | Earlier versions, all in `Archive/` | History |

### Workflow
1. **Decide, then write:** decide → spec → rationale → this map. A change goes through all three, in that order.
2. **Same day:** every decision gets a dated row in the decision log of the document that owns it (spec §0, MES specification §0, technical design §0). Memory notes only point to documents; the documents hold the decisions.
3. **Spec and rationale are a pair.** Neither is final without the other.
4. **New versions are new files.** Earlier versions are kept.
5. **One document at a time,** with Peter's review in between.
6. **Proposed changes are stated and confirmed** before a document is edited.

---

## Design principles

1. **Two outputs:** an efficiency bonus suggestion and a skill certification, per worker per month. **IE suggests; payroll decides** (DEC-08).
2. **Minutes are the common unit.** Output, time, skill and the bonus are all in standard minutes.
3. **Earned minutes stay pure:** pieces × SAM. The only adjustment is an approved ramp, on the threshold (DEC-10, DEC-13).
4. **Output over the attended clock.** Pay and skill rest on credited output against paid time less approved grants. Scan times never enter pay; they only share time between families and feed analytics (DEC-02, DEC-28).
5. **Robust to bad data.** Missing, late or wrong data makes figures less accurate; it never blocks pay or the close (DEC-33).
6. **Light on the floor.** Workers scan a bundle at the start, and at the finish when they can (DEC-26).
7. **A manual path** for every automatic step.
8. **Calibrate before pay.** The first months can go unpaid; that is payroll's decision, not a setting of IE (spec §14).
9. **Controlled.** What drives the bonus is asked for by one person and decided by another, locked and kept in a history. Nothing lenient is automatic (DEC-47).

---

## 1. Standards: master data

| # | Function | Description | Spec | Built in |
|---|----------|-------------|------|----------|
| 1.1 | **Operation library** *(rev.)* | Library methods: code, name, family, dated SAM versions; TST and allowance for reference. IE's own master data. | §3.1 | `ie_base` |
| 1.2 | **Data entry in timeSSD's shape** *(rev.)* | The IE enters methods as built in timeSSD. Same codes and values, so a file can be loaded with standard import tools. No feed from timeSSD, and nothing derived from it. | §3.1, DEC-09 | `ie_base`; the data itself is to be entered |
| 1.4 | **Grading** *(rev. 2026-12-26)* | Grade A/B/C per skill-evaluated family, derived from the IE's scores, 1 to 3, on quality consequence, handling and judgement, by dated thresholds. Nobody sets a grade directly. Scores are kept with who, when and a note; families without scores are listed. A new grade reaches every worker at the next close. | §3.5, DEC-11 | `ie_base`, `ie_skill`. **To do (2026-12-26)**: the scores and the derived grade; today the IE picks the grade |
| 1.6 | **Operation families** *(rev.)* | Generic classes of methods whose skill carries over, each on one machine type, with a skill-evaluated flag that follows the machine type. A method clearly harder than the rest is another family. Families on automatic machines are not skill-evaluated and have no grade. The list is settled before the IE start date. | §3.1, DEC-12, DEC-38 | `ie_base`. **To do (2026-12-26)**: no grade on automatic families |
| 1.7 | **Machine types** *(restored)* | timeSSD's machines: code, name, purpose, complexity, and a skill-evaluated switch defaulting from the complexity. No machine classes. | §3.1, DEC-38 | `ie_base` |
| 1.8 | **Product types** *(restored)* | timeSSD's products; one per style. For reports, and plateaus later. No part in ramps. | §3.1, DEC-38 | `ie_base` |
| 1.9 | **Sections** *(restored, in capture)* | timeSSD's groups, named on OB operations; one ticket per section. Aligned with QMS object parts by code, never coupled. | §3.1; MES-22; Bundle Tickets note §4–5 | `mes_capture` |

## 2. Operation bulletin and standards control

| # | Function | Description | Spec | Built in |
|---|----------|-------------|------|----------|
| 2.1 | **Operation bulletin (OB)** *(v1 light)* | A style's operations, each pointing to a library method and taking its SAM and family from it. A style-specific difference in time is a method variant. Garment SAM = Σ SAM. Precedence and flow charts come with line engineering. | §2, §3.2 | `ie_base` |
| 2.2 | **SAM versions** *(rev. 2026-12-26)* | Dated per method. The IE enters a version; a second person approves it, the first load in bulk. Only approved versions count, and they are locked. A credit uses the version in force on the day the work was done, also when it arrives late. An approval re-rates open periods only; no version is dated in a closed period. | §3.3, §3.4, DEC-41, DEC-47 | `ie_base`. **To do (2026-12-26)**: approval, locking, the list of waiting versions |
| 2.3 | **SAM amendments** *(v1 light)* | Only for a method or specification change, or a proven standard error. Each version records its reason and a note. Formal dispute records come later. | §3.4 | `ie_base` |

## 3. Costing

*Not in v1 (§15). Finished goods are valued with a conversion cost (BoM minutes × an approved, dated rate) by `mrp_bom_conversion_cost`, live since 2026-11-06. Valuation from IE's SAM comes later.*

## 4. Line engineering

*Not in v1 (§15), except 4.5 for pay.*

| # | Function | Description | Spec | Built in |
|---|----------|-------------|------|----------|
| 4.5 | **Production runs** *(rev. 2026-12-26)* | A run = one style on one line, on the days the work was done, with the production days of each of its operations. Labelled new, return, repeat or start, for information. Plateaus and planning curves come later. | §8.1, DEC-40, DEC-41 | `ie_base`. **To do (2026-12-26)**: production days per operation; the style's ramp class, its default, the lowering by familiarity and the override are taken out |
| 4.8 | **Ramps by approval** *(new 2026-12-26)* | A lower threshold for one operation in one run, for its first production days there. Requested by the IE with a curve and a reason, before or early in the run; approved or refused one by one by production planning, who sees the line's history with the style and the operation, earlier decisions, and an estimate of the minutes given away. No ramp by default; none can be requested within 90 days of the line's last run of the style, and one approved earlier gets a warning. | §8.2–8.4, DEC-13 | **To do (2026-12-26)**: requests and approval in `ie_base`, the threshold in `ie_incentive` (the technical design decides) |

## 5. Shop-floor capture (MES)

Rules in spec §4; the terminal and back office in the MES specification.

| # | Function | Description | Spec | Built in |
|---|----------|-------------|------|----------|
| 5.1 | **Bundles and tickets** *(rev.)* | Bundles are records under the MO, generated at cutting (quantity, shade, line). Each bundle prints one ticket per section, with one coupon per OB operation, in Code 128 or QR. One worker per bundle operation, credited the whole quantity; nobody types quantities. | §4.1, DEC-25; MES §4 | `mes_capture` |
| 5.2 | **Start and finish scans** *(rev.)* | The start scan credits the worker. The finish scan (the same coupon again) is encouraged, never required. No pause or resume. Undo of the last scan within 60 s. A *Repair* card before a coupon makes the scan a repair of the pieces cleared for repair (5.6). | §4.2, DEC-26, DEC-45; MES §5 | `mes_capture`, `mes_terminal`; device checks wait for the hardware |
| 5.3 | **Terminals, offline** *(new)* | One rule for every terminal: a badge holds until another badge, the terminal's idle time or the day change; terminals used by one person or shared. Scans are queued on the device and synced when online, idempotently. Clock offset; a small reference set for confirmation. Manual transfer as a last resort. | MES §5, MES-03 to MES-06, MES-11 to MES-14 | `mes_terminal`; device checks wait for the hardware. **To do:** manual transfer |
| 5.4 | **Judging scans and the review list** *(new)* | Odoo applies the rules on arrival: the earlier scan wins; conflicts, unknown codes and unscanned operations go to a review list. Supervisors move credits, credit by hand or dismiss. It never blocks the close. | §4.3–4.5, DEC-27, DEC-33; MES §6–7 | `mes_capture` |
| 5.5 | **Off-standard grants** *(rev.)* | Minutes per worker and date, with a code and a note. Line leaders request; a grant approver (production management) approves or refuses, with a reason. Only approved grants count, and they are locked. Approval refused beyond the day's paid minutes or a code's cap per worker-day, where the IE has set one. Several workers at once. | §5.2, DEC-31 | `ie_time` |
| 5.6 | **Defects, repair, outcomes** *(rev.)* | Defects are recorded in QC's inspections (QMS). From a failed inspection line, QC attributes pieces to bundle operations by scanning their coupons, with a responsibility; IE reads attributions of inspections with a final result. The deduction goes to the worker who currently holds the credit, on the day the result became final. Limited to the line's failed quantity and the bundle quantity. A repair is scanned like production: the *Repair* card and the coupon of a defect cleared for repair (it names its operation, its inspection is confirmed, pieces are open) give the scanner a repair credit, timed by its scans, which counts for the pieces QC passes; the rest count as a failed repair. QC can correct a result while its month is open. Pieces nobody will repair are closed with a usage decision (accept, scrap, return to supplier, downgrade to seconds), which changes no figure. Every attributed defect keeps a status until it is repaired or closed; QC works in the inspection, line leaders in a follow-up list. | §6, DEC-05, DEC-42, DEC-43, DEC-45 | `ie_quality` |
| 5.7 | **Paid minutes from attendance** *(rev.)* | Normal plus approved overtime minutes per worker-day, the clock payroll pays. Provisional from the calendar until attendance is complete. | §5.1, DEC-32 | `ie_time`; the days with output above paid time: `ie_incentive`, *Paid Time to Check* |

## 6. Figures and skill

| # | Function | Description | Spec | Built in |
|---|----------|-------------|------|----------|
| 6.1 | **Time accounting** *(rev.)* | Per worker-day: paid minutes, approved grants by code, net available minutes, bundle minutes, idle minutes. | §5, §7.1 | `ie_time` |
| 6.2 | **Earned minutes** | Gross = Σ credits × SAM (production and repair). Net = gross − defect deductions. | §2, §6.3 | `ie_base`, `ie_quality` |
| 6.3 | **Metrics** *(rev.)* | Efficiency, overall and line efficiency, off-standard ratio, plus the diagnostics pace, coverage and idle ratio. All are ratios of sums. Incentive efficiency (M2) is retired with the leeway. | §7.3 | `ie_time`. **To do (2026-12-26)**: M2 taken out of `ie_incentive` |
| 6.4 | **Skill: family efficiency and results** *(rev.)* | Family efficiency on the attended clock, with available time shared per worker-day by bundle time, repairs included. Each skill-evaluated family with enough work and credited pieces in the window is *proven* or *below*, as data, with no approval. Not working in a family keeps its result. | §9.2–9.4, DEC-28, DEC-29 | `ie_skill` |
| 6.5 | **Worker grade** *(rev.)* | The profile's grade, G1–G4, from the number of proven families, how many are Grade A, and for G2 at least one of Grade B or A. The approved grade is the IE's decision: an upgrade or downgrade is proposed at every close while the two differ, each rejection gives its reason, and every decision is kept. A grade by hand at any time, with a reason. Inactive after 365 days without credits or a grade by hand: the profile starts again and the grade returns to G1. No grades by hand at the start. Replaces tiers. | §9.5–9.8, DEC-29 | `ie_skill`. **To do (2026-12-26)**: the B or A condition; the family's grade at the close instead of at the worker's last evaluation |
| 6.7 | **Parameters** *(rev. 2026-12-26)* | Every `[P]` configurable and dated, the grading thresholds included. Read on the period's first day (pay, skill), or on an operation's first day in the run (ramp curves). | §12, DEC-21, DEC-21a | `ie_base`. **To do (2026-12-26)**: the grading thresholds and the new form of the grade rules in; the leeway's, the default class and the mode out |
| 6.8 | **Control of what drives the bonus** *(new 2026-12-26)* | Parameters changed by a small management group only, locked once in force, changed by versions dated on the first day of a later month, with a history. SAM versions, ramps and grants are requested and approved by different people. | §12.1, DEC-47 | Grants: `ie_time`. **To do (2026-12-26)**: the rest; today any IE manager edits a parameter |

## 7. Bonus and payroll

| # | Function | Description | Spec | Built in |
|---|----------|-------------|------|----------|
| 7.1 | **Individual scheme and scope** | On the worker's own output. In scope = anyone with a credit or deduction in the period. A line share stays a later option. | DEC-01, DEC-14 | `ie_time`, `ie_quality` |
| 7.3 | **Threshold and excess** *(rev. 2026-12-26)* | Threshold = Σ θ_day × NAM, with θ lowered only by approved ramps. Excess = max(0, EM_n − threshold) over the month. No allowance for learners. | §10.1–10.3 | `ie_incentive`: *Monthly Records*. **To do (2026-12-26)**: the leeway and incentive minutes taken out |
| 7.5 | **Defect deduction** | From the credited worker, at the credit's SAM, on the detection date. | §6.3 | `ie_quality` |
| 7.6 | **Off-standard protection** | Approved grants are excluded from available time. | §5.3 | `ie_time` |
| 7.7 | **Skill certification for payroll** *(rev.)* | The approved grade per worker per period, with the proven families behind it. Payroll decides any skill pay. | §9, §11.4 | `ie_skill` |
| 7.8 | **Payroll feed** *(rev.)* | One closed monthly record per worker: time, earned minutes, threshold, excess, metrics, the approved grade and proven families. No money. Payroll pulls closed periods only, and decides from which month a bonus is paid. | §11.4–11.5, DEC-36 | `ie_incentive`. **To do (2026-12-26)**: the leeway, the mode and the payable flag taken out |

## 8. Analytics (v1 reports)

| # | Function | Description | Spec | Built in |
|---|----------|-------------|------|----------|
| 8.1 | **Pace against standard** | Pace per operation and family from bundle time, to check SAMs and methods. | §7.3 | `ie_time`: *Pace* |
| 8.3 | **Lost-time analysis** | Approved grants by code, line and worker. | §5.2, §7.3 | `ie_time`: *Lost Time* |
| 8.4 | **Quality figures** *(rev.)* | IE: the defect rate per worker and family, shown with skill (8.11); failed repairs by repairer. QC's, in QMS: defects by code, checkpoint, severity and line, DHU and the Pareto in the quality report, with the line the bundles were sewn on; defects by operation, without workers, beside the defect follow-up. No IE line defect rate. | §6.6, DEC-44 | `ie_quality`, `ie_skill`, `qms_quality_report` |
| 8.6 | **Incentive health** *(v1 light)* | Projected bonus volume, the share of graded workers above threshold, efficiency against the threshold on ramp days and on normal days, for the checks before a bonus is paid. | §14.3 | `ie_incentive`: *Incentive Health*, *Ramp Days* |
| 8.8 | **Run and ramp report** *(rev. 2026-12-26)* | Each run labelled new, return, repeat or start; its observed efficiency by day beside the curves of its ramps, with the later days as the line's normal level; ramps requested, approved and refused, with reasons; what each ramp gave away, by operation, run, line and style, against its estimate. | §8.1–8.4 | `ie_base`: *Runs*; `ie_incentive`: *Runs against Curve*, *Ramp Allowance*. **To do (2026-12-26)**: per operation, the requests, the estimate |
| 8.9 | **Grant audit** *(rev.)* | Approved grants by code, requester, approver and line, as a share of paid time; refused requests by requester; days whose approved grants exceed paid minutes. | §5.2 | `ie_time`: *Grant Audit*; the share of paid time is M5 on *Worker-Days* |
| 8.10 | **Idle-time analysis** *(rev.; was a later addition)* | Idle minutes per worker, line and day: paid − granted − bundle time. The evidence for grants and line balancing. | §7.3, DEC-37 | `ie_time`: *Idle Time* |
| 8.11 | **Skill review** *(rev.)* | Grade proposals for the IE to approve or reject, with the family figures behind them (efficiency, defect rate, volume); the history of proposals and decisions with their reasons; inactive workers; the skill matrix of family results. | §9.4–9.7 | `ie_skill`: *Grade Review*, *Skill Matrix*, *Evaluations*, *Grade Decisions* |
| 8.13 | **Line and style efficiency** *(new)* | Efficiency by line, product type, style and month over all production, runs past their ramp included. Product type shows how a line does on a kind of garment before it takes a new style of that kind (Peter, 2026-12-23). The observed half of 8.2, without plans. | §7.3 | `ie_incentive`: *Line and Style Efficiency* |
| 8.14 | **Worker's monthly sheet** *(new)* | One printed page per worker and month: paid time, grants, output, deductions, threshold with any ramps, and excess, so that a worker can check how the figure was reached. | §11.4 | `ie_incentive`: *Worker's Monthly Sheet*. **To do (2026-12-26)**: the leeway and the trial notice taken out |

## 9. Real-time monitoring

*Not in v1 (§15).*

## 10. Periods and close *(new)*

| # | Function | Description | Spec | Built in |
|---|----------|-------------|------|----------|
| 10.1 | **Periods** | Calendar months from the company's IE start date, without gaps; open or closed, all computed the same way. Credits dated before the start are outside IE. | §11.1, DEC-40 | `ie_base`. **To do (2026-12-26)**: the shadow or live mode taken out |
| 10.2 | **Close** | When the month has ended, earlier months are closed, attendance is complete and no request that touches the month (grants, ramps, SAM versions) is waiting. Makes figures final, evaluates the families, proposes grade changes, applies inactivity, locks. Never blocked by review items. | §11.2, DEC-31, DEC-33, DEC-36, DEC-47 | `ie_base`, `ie_time`, `ie_skill`. **To do (2026-12-26)**: waiting ramps and SAM versions |
| 10.3 | **Late items** | Scans, defects and repairs dated in a closed month are booked in the open month. A late credit keeps the SAM and its operation's ramp of the day the work was done. Credits booked in a closed month cannot be moved or removed. No reopening. | §4.3, §4.5, §11.3, DEC-41 | `ie_base` |

---

## Integration

| Partner | Direction | Data |
|---------|-----------|------|
| MES (capture) | → IE | Credits with start and finish times; the review list (spec §4, MES specification) |
| Manufacturing (MRP) | → IE | MOs, styles' OBs, lines; bundles generated from MOs |
| Attendance (`hr_attendance_day`) | → IE | Paid minutes per worker-day; expected minutes for provisional days |
| Quality (QMS) | → IE | Defect codes; attributions on inspections with a final result (spec §6.1) |
| Payroll | ← IE | The closed monthly record: excess minutes, the approved grade, figures |
| Valuation (`mrp_bom_conversion_cost`) | — | Independent in v1; IE's SAM may supply its minutes later |
| Maintenance | — | No link (DEC-35) |

---

## Later additions (not in v1)

| Origin | Function | Why later |
|--------|----------|-----------|
| 1.1 / 1.2 | Extended operation attributes; automated timeSSD import | v1 needs code, family and SAM; entry in timeSSD's shape is enough |
| 2.3 | SAM dispute records with evidence and approval | The version's reason and note suffice to start |
| 2.4 | Alternative machine options | No v1 logic depends on it |
| 3.x | Costing stream: CPM, CM cost, E_plan, order load, machine requisition, actual labour cost | Serves quotation, not execution or pay; conversion cost covers valuation |
| 3.x | Valuation from IE's SAM | `mrp_bom_conversion_cost` values MOs meanwhile |
| 4.1–4.4, 4.6 | Line engineering: layouts, takt and pitch, balance metrics, skill-aware allocation, daily targets and headcount, plateaus, section stages and default precedence (FG-20) | Planning, not pay; comes after the first months. Product types and sections exist from v1 (DEC-38) |
| 4.7 | Changeover checklist | Process tool; setup time is granted under OS-09 |
| 5.x | Off-standard entry, defect entry or worker figures at terminals | v1 keeps terminals to scanning; figures need privacy rules |
| 7.9 | Self-funding check | Needs payroll's labour cost per period, which payroll plans to provide. Before the simulation (Peter, 2026-12-23): management needs it to approve the scheme. Peter will propose the check or an alternative (spec OPEN-19) |
| 8.2 | Line efficiency progression against planning curves | Needs plateaus (line engineering). The observed efficiency is in v1 (8.13) |
| 8.5 | Skill coverage report per line | Easy once skill data runs |
| — | Checks of family grades and ramps against data: learning time to be proven, reach, spread between workers (proposal CP-07) | Too elaborate for now (Peter, 2026-12-26). Values are reviewed by hand from the existing reports |
| 8.12 | Capture monitoring: review list volume and age, coverage and finish-scan share by line, terminals not synced | Low priority (Peter, 2026-12-23). The review list, the terminals' list and coverage on worker-days exist meanwhile |
| 9.x | Real-time: hourly board, alerts, running-long list, operator figures feed, WIP flags, live bottleneck, station pace | Needs line engineering's layouts and settled data |
| — | Re-balancing suggestions | Needs optimisation and mature skill data |
| — | A line share of the bonus (OPEN-10) | Kept as an option |

---

## Removed

| Item | Removed in | Why |
|------|-----------|-----|
| 1.3 Time study tool, 1.5 Style breakdown templates, 2.5 Thread consumption | v0.6 | Outside IE: verification is IE practice; OBs come from timeSSD; thread is purchasing |
| 5.1 "Bundle = MO" | v1.0 | Bundles became records under the MO (DEC-25) |
| Pause channel and approvals of the off-standard bucket | v0.3 TD / v1.0 | Grants replace it (DEC-31) |
| 7.4 Tier multiplier | v1.0 | Skill is certified separately; the multiplier would pay skill twice (DEC-30) |
| ILUO levels (four per family) and tiers by machine class, with machine principles | v1.0 | One result per family and one grade (DEC-29). Machine types stay (DEC-38) |
| IE confirmation of each family's qualification, the two-strike downgrade, the lapse after 180 days without work in a family | v1.1, 2026-12-22 | Families are data; the IE decides the grade, on proposals repeated every month (DEC-29 revised) |
| Repairs recorded on a form | v1.1, 2026-12-22 | Repairs scanned and timed like production (DEC-45) |
| Eligibility flag (minimum attendance) | v1.0 | Payroll reads attendance itself (DEC-39, recorded 2026-12-12) |
| 9.3 Breakdown call to maintenance | TD v0.3 | No maintenance link (DEC-35) |
| Familiarity score, automatic ramp-profile fitting | v1.0 | Ramps are decided one by one (4.8); the approver sees when the line last made the style and did the operation |
| The ramp class on the style with its default R1, the lowering by the line's earlier runs, the 90-day start rule, the override of a run | v1.1, 2026-12-26 | A ramp is an approved exception per operation and run (DEC-13 revised). A style ramp paid every operation and line alike |
| 7.2 Learner leeway, with incentive minutes and M2 | v1.1, 2026-12-26 | Automatic and approved by nobody; the bonus pays output, the grade pays skill (DEC-07 removed) |
| 6.6 Shadow mode as a setting, with the payable flag | v1.1, 2026-12-26 | It changed no figure; whether to pay is payroll's decision (DEC-16 removed) |
| Family grades by four questions, and a grade on automatic families | v1.1, 2026-12-26 | Scores with dated thresholds; automatic families have no grade (DEC-11 revised) |
| Skill from pace | v1.1 | Pace can be gamed by scan timing; it stays a diagnostic |
| Blocking data-quality exceptions | v1.0 | Review list that never blocks (DEC-33) |
| Grants approved by entry, line leaders' 60-minute limit, managers unlimited | v1.1, 2026-12-18 | Request and approval by production management, with the paid-minutes check and caps per code (DEC-31 revised) |
| IE's own defect records, entered by QC, attributed at entry | v1.1, 2026-12-18 | Attributions on QC's inspections, the worker following the credit (DEC-42): one entry, no double keying |

---

## Decisions and open items

- **Decisions:** spec §0 (DEC-xx) and MES specification §0 (MES-xx).
- **Open items:** spec §16.1 (OPEN-01, 07, 10, 12, 16, 17, 19, 20) and MES specification §11.1 (OPEN-M2 to M5).
- **Technical flags:** spec §16.2 (FLAG-TECH-15 to 26) and MES specification §11.2 (FLAG-TECH-M1 to M7).

---

## Change log

| Version | Date | Change |
|---------|------|--------|
| 0.1–0.8 | 2026-10-12 to 2026-10-19 | See `Archive/IE_Module_Function_Map.md`. |
| 1.1 | 2026-12-11 | Rewritten to the v1.1 scope, aligned with spec and rationale v1.1 and the MES specification v0.1. First versioned file of the map.<br>• **Document set and workflow** updated, with the same-day decision-log rule.<br>• **Areas 1, 2, 4.5, 5, 6 and 7** revised.<br>• **New:** area 10 (periods and close); items 5.3, 5.4, 8.11 and 8.12; idle-time analysis (8.10) moved into v1.<br>• **Removed** and **later** tables updated.<br>• **Spec references** on every item. |
| 1.1 | 2026-12-12 | Master data restored (spec DEC-38, DEC-39): items 1.6 revised, 1.7 machine types, 1.8 product types, 1.9 sections; 5.1 tickets per section; later and removed tables corrected. The Bundle Tickets note joins the document set; the technical design's decision log named in the workflow. |
| 1.1 | 2026-12-14 | 5.3: no terminal modes (MES-03, MES-04, MES-11 revised). |
| 1.1 | 2026-12-15 | Spec DEC-13 amended, DEC-40, DEC-41 (Peter, 2026-12-15): 1.8 (product type no longer tied to R3), 2.2 (SAM by the day the work was done), 4.5 (difficulty and familiarity, the start window), 8.8 (run labels), 10.1 (start date, no gaps), 10.3 (late credits, changes refused by booking period); the removed familiarity-score row reworded. |
| 1.1 | 2026-12-18 | Spec DEC-31 revised (Peter, 2026-12-18): 5.5 (request and approval, the paid-minutes check, caps per code), 8.9 (audit by requester and approver), 10.2 (waiting requests hold up the close); 6.1, 7.6, 8.3 and principle 4 count approved grants; the removed table records grants approved by entry with limits by role. |
| 1.1 | 2026-12-18 (QC attributions) | Spec DEC-42 (Peter): 5.6 rewritten (defects recorded in QC's inspections, attributions by coupon, the worker following the credit, two limits, QC passing repairs); the *Integration* row for QMS; the removed table records IE's own defect records. |
| 1.1 | 2026-12-21 | Spec §6.5 completed (Peter): 5.6, repairs only on defects that name an operation, partly passed repairs, correcting a result. |
| 1.1 | 2026-12-21 (outcomes) | Spec DEC-43 (Peter): 5.6, every attributed defect ends repaired or closed with a usage decision. |
| 1.1 | 2026-12-22 | Spec DEC-44 (Peter): 8.4, quality analysis is QC's; IE keeps the worker and family defect rate and failed repairs by repairer. |
| 1.1 | 2026-12-22 (skill and repairs) | Spec DEC-29 revised and DEC-45 (Peter): 5.2 and 5.6 (repairs scanned and timed), 6.4 (family results as data), 6.5 (the approved grade, proposals every close, rejections with reasons, inactivity), 7.2, 7.7, 7.8, 8.6, 8.11 (skill review rebuilt), 10.2, the payroll interface; the removed table records per-family confirmation and lapses, and repairs on a form. |
| 1.1 | 2026-12-23 | Spec §9.7 (Peter): 6.5, inactivity after 365 days; a grade by hand counts as activity. |
| 1.1 | 2026-12-23 (before the bonus) | Spec DEC-46 (Peter). A **Built in** column with the state of every function. New 8.13 (line and style efficiency) and 8.14 (the worker's monthly sheet); 8.12 (capture monitoring) deferred; 7.9 (self-funding) next after the v1 modules. |
| 1.1 | 2026-12-26 | Every v1 module built; the *Built in* column current. 7.9 waits for Peter's proposal (spec OPEN-19). The handoff note joins the document set. |
| 1.1 | 2026-12-26 (difficulty, ramps and control) | Spec DEC-11, DEC-13 and DEC-29 revised, DEC-07 and DEC-16 removed, DEC-47 (Peter).<br>• **Revised:** 1.4, 1.6, 1.8, 2.1, 2.2, 4.5, 6.3, 6.5, 6.7, 7.3, 7.8, 8.6, 8.8, 8.14, 10.1–10.3, principles 3 and 8.<br>• **New:** 4.8 (ramps by approval), 6.8 (control), principle 9.<br>• **Removed:** 6.6 (shadow mode), 7.2 (learner leeway), the ramp class on the style; the validation reports recorded as not in v1.<br>• The *Built in* column marks what the modules still have to change. The difficulty documents join the document set. |
| 1.1 | 2026-12-26 (90-day warning) | 4.8 (Peter): an approved ramp gets a warning under the 90-day rule, not a refusal. |

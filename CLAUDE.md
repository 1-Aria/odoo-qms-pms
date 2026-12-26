# CLAUDE.md

Working context for the custom Odoo modules in this repo: the QMS/PMS suite, the IE-MES suite, the
VN e-invoice modules and the VN payroll modules.

---

## What this is

Custom Odoo 18.0 CE modules, built on top of OCA modules, in two suites, plus the Vietnamese
e-invoice and payroll modules:

- **QMS/PMS**, a unified Quality Management and Plant Maintenance pipeline.
  **Its architecture lives in `docs/QMS-PMS/Odoo-QMS-PMS-Development-Plan.md`.** Read it before
  starting work on any of its modules. It describes the intended models, fields, relationships
  and delivery phases, and §9 records the design decisions with their rationale and
  the alternatives that were rejected.
- **IE-MES**, Industrial Engineering for garment sewing lines: a suggested efficiency bonus and a
  skill certification per worker per month, from bundles scanned on the shop floor (MES). Its
  documents are in `docs/IE-MES/`; see *The IE-MES suite* below.
- **VN e-invoices**, Vietnamese e-invoices read from their XML and checked against the tax
  portal's list. Its documents are in `docs/Accounting/`; see *The VN e-invoice modules* below.
- **VN payroll**, Vietnamese payroll on OCA `payroll`: pay components, SI, OT and PIT, the monthly run,
  posting and statutory data. Its documents are in `docs/HR-Contract-Payroll/`; see *The VN payroll
  modules* below.

**The design documents are a work in progress, not a specification to follow.** They were
written without inspecting the Odoo and OCA source, and they contain errors. Examples found
so far: the QMS plan's §7.6 filter traversed a `product.category.product_tmpl_ids` field that
does not exist, the plan's claim that category scoping matched `quality_control_oca`
was wrong because QC also walks up parent categories, and the `qms_catalog`
dependencies did not fit how the module is meant to be used. Treat every field
name, method, dependency and claim about OCA behaviour in a design document as unverified
until checked against the code. The technical reality in the code comes first.

This file says how to *work* here. The design documents say *what* to build and *why*.
Neither duplicates the other. If something architectural is missing, it belongs
in those documents, not here.

---

## Ground rules

### 1. The reference code is the source of truth

The reference code is the **exact code the instance runs**. It lives next to this repo inside `Odoo-Build/`:

- `../odoo` (`Odoo-Build/odoo`): Odoo core, checked out at the image's pinned `ODOO_REF`.
  Core addons are in `odoo/addons/`; `base` and friends are in `odoo/odoo/addons/`.
- `../oca` (`Odoo-Build/oca`): the OCA repos mounted into the container, including the
  git-aggregated merges in `management-system`.

Reference and runtime are the same files, so they cannot drift. If in doubt, confirm that
`git -C ../odoo rev-parse HEAD` equals `ODOO_REF` in `../revisions/<ODOO_REVISION>`.

**Read the actual source before asserting how any OCA or core model behaves.**
Not from memory, not from the plan, not from an older Odoo version's API.

This is not a nicety. During the design phase, confident assertions about OCA
internals were wrong repeatedly and only caught by reading the source — a
proposed catalog structure that duplicated what OCA already had, a filtering
approach declared impossible that was in fact trivial, a field believed absent
that existed. Every one would have become a bug.

If a claim about OCA behaviour matters to a decision, open the file and quote it.

### 2. Never edit `../odoo` or `../oca`

They are the live code base. An edit there changes what the instance runs,
which is exactly what Peter controls. Read only.

### 3. Never modify OCA or core modules in place

Every change is additive, through `_inherit` from our own modules. The entire
design is built on this constraint — it is what makes OCA upgrades survivable.

If a task seems to require editing an OCA module, stop and raise it. There is
almost always an additive route; the plan's §7.14 is a worked example of finding
one where an override looked unavoidable.

### 4. Claude plans and writes instructions; Peter executes

Follow the ground rules in `Odoo-Build/CLAUDE.md`. Claude does not create or edit files, run upgrades,
tests or git commands unless Peter explicitly asks for that specific action. When Peter asks for a
step's code or a document, Claude writes those files in place (`addons/<module>/`, `docs/`) and gives
the exact commands to install/upgrade/test. Then wait for Peter's results rather than assuming success.

### 5. When a design document and the code disagree

The **code** comes first. It decides what a field is called, what a method does,
what exists and what is possible. A design document records intent, but it is a draft:
its intent can also turn out wrong once the code is read.

Never silently follow a design document over the code, or quietly work around it.
Say the discrepancy out loud, then propose the fix: usually a correction to the
document. When the discrepancy touches intent, the dependencies between modules, or a
recorded decision (the QMS plan's §9; the IE documents' DEC, MES and TD tables), Peter decides.

---

## Where things live

```
Odoo-Build/addons/         ← this repo; our modules live here (mounted at /mnt/extra-addons)
Odoo-Build/addons/docs/    ← QMS-PMS/, IE-MES/, Accounting/ and HR-Contract-Payroll/ design documents; modules/ holds the per-module specs
Odoo-Build/odoo/           ← running Odoo core (read-only reference)
Odoo-Build/oca/            ← running OCA repos (read-only reference)
Odoo-Build/ie-prototype/   ← the IE step 5 prototype harness, outside the repo on purpose
```

---

## The QMS/PMS modules

Full specification in the plan, §8. Phase 1 is the core chain; Phase 2 is
independent and can be built in any order; Phase 3 extends the quality side.

**Phase 1**

| Module | Role |
|---|---|
| `qms_catalog` | Defect and object-part catalogs, catalog profiles, product assignment |
| `qms_nonconformity` | Nonconformity items, disposition, code filtering |
| `qms_determination` | Determination rules, applied-response lines, Suggest Response |
| `qms_quality_control` | Inspection-side defect capture and linkage |
| `qms_maintenance` | Maintenance-side linkage |
| `maintenance_mgmtsystem_action` | Action ↔ Maintenance Request relation (shared) |

**Phase 2** — depends only on core and OCA, contributable upstream

| Module | Role |
|---|---|
| `maintenance_priority_matrix` | Criticality, urgency and priority rules |
| `maintenance_sla` | SLA rules, SLA records, stage-driven clocks, live state, reporting |
| `maintenance_equipment_status_automation` | Equipment state from corrective requests |
| `maintenance_plan_action_template` | Plan-seeded action generation |

The first two replace the plan's `maintenance_request_sla`; their design lives in
`docs/QMS-PMS/Maintenance SLA Engine — Technical Design.md`, which the plan's §7.12 points to.
`maintenance_equipment_status_automation` comes after them, because the SLA design changes
which stages a corrective request passes through and that module keys on the stages.

**Phase 3** — quality enhancements, on `qms_quality_control`

| Module | Role |
|---|---|
| `qms_fabric_inspection` | Roll-level fabric inspection at receipt: rolls as rows of the receipt line's inspection, 4-point scoring, shade, dye lot and band on the lot |
| `qms_quality_report` | Inspection and Defect Analysis — DHU, defective %, FTR, the defect Pareto — and the fabric section |

Their designs are `docs/QMS-PMS/Fabric Inspection — Design.md` and
`docs/QMS-PMS/QMS Quality Reporting — Design.md`. The report's capture fields live in
`qms_quality_control` (its step 7). `zalo_oa` (`docs/QMS-PMS/Zalo ↔ Odoo Integration Design Note.md`)
is a supporting integration outside the phases.

**Supporting modules outside the phases**

| Module | Role |
|---|---|
| `qms_nonconformity_hr` | Fills a nonconformity's department from the reporting user's employee; auto-installs with `mgmtsystem_nonconformity_hr` |
| `maintenance_security_user_menu` | Restores core's maintenance menu visibility for internal users, which `maintenance_security` narrows |
| `maintenance_sla_garment` | A starting SLA configuration for a garment plant: stage flow, targets, priority grid |
| `zalo_oa_garment` | Zalo notification templates and rules for garment maintenance and quality, in Vietnamese |
| `qms_quality_report_mes` | The quality report's work centre from the line the order's bundles were sewn on; auto-installs with `qms_quality_report` and `mes_capture` (IE TD-81) |

---

## The IE-MES suite

Industrial Engineering for garment sewing lines. Per worker per month, IE produces two things:
- a **suggested efficiency bonus**: excess minutes, output above a threshold;
- a **skill certification**: one grade, decided by the IE, from the operation families the worker has proven.

Payroll decides what both are worth. **MES** is the shop-floor capture that feeds IE: bundles under the
MO, terminals where workers scan a bundle when they start it (and finish it), offline first. Claude
decides the implementation, business and technical, with Peter's confirmation.

**State (2026-12-12).** On 2026-12-10 Peter reopened the whole design for a ground-up review:
- **IE comes before payroll,** and payroll plans around it.
- **The design was rebuilt** from the review's decisions into a new document set (below). The earlier
  documents (spec v0.6, fit-gap, technical design v0.4) are history; their findings still hold where the
  new documents cite them.
- **Agreed decisions in the archive still count.** The review's summary had dropped fit-gap FG-16 to FG-20
  (master data in timeSSD's structure) without a decision; they were restored on 2026-12-12 (spec DEC-38,
  technical design TD-69 and §0.3). Before removing anything, look for the agreed decision behind it in
  `docs/IE-MES/Archive/` and put it to Peter by name.
- **2026-12-12 decisions:** the allow-list on the sync endpoint only, server-wide, with nginx restoring the
  client address behind Cloudflare (MES-16, TD-66); two-factor login for all employees (MES-20); the
  *Shop Floor: Supervisor* group (MES-21, TD-68); one ticket per section (MES-22); the coupon symbology as a
  company setting (MES-23); master data restored (DEC-38, DEC-39, TD-69). Every document was brought in line.
- **`mes_capture` step 1 done** (2026-12-14: 40 post-tests, UI checked as administrator and supervisor); TD-53,
  57, 62, 63, 64 agreed 2026-12-12. **Step 1.1** done 2026-12-14 (no terminal modes, MES-03/04/11 revised: one rule
  for every terminal, an idle time per terminal; 41 tests). Step 2 done 2026-12-14 (scans, credits, judging, review
  list, sync endpoint; TD-54, 55, 58 and TD-OPEN-14 agreed; 75 tests, `curl` and UI checked). Step 3 (manual
  transfer, MES-14) is low priority and later. `mes_terminal` step 1 installed 2026-12-14 (MES-12 amended, MES-24,
  MES-25; 5 tests, routes checked); its device checks wait for the hardware. **Order agreed 2026-12-14:** the IE
  modules go next (`ie_base` first) without waiting for hardware; a simulation script outside `addons/` (built
  with `ie_time`) feeds realistic scans through the sync route and carries V5; device checks and a one-line
  pilot run in parallel once the hardware is ready (technical design §1, §14.3). TD-61 and TD-65 agreed
  2026-12-15; TD-59 and TD-60 2026-12-17.
- **2026-12-15 decisions** (review before `ie_base`): the ramp class becomes the style's difficulty (R1–R3),
  lowered by the line's familiarity, with no ramp in the first 90 days after a company's IE start date
  (spec DEC-13 amended); an IE start date per company with periods without gaps (DEC-40); credits booked at
  arrival, late credits keeping the SAM and ramp of their credit date (DEC-41); technical design TD-61, TD-65
  agreed, TD-70 to TD-75 (booking at creation, enrichment flag, start date and periods, fields and access,
  the archive's OB items, runs). TD-59/60 are settled in `ie_time`'s doc. A template is the style; IE
  engineers are MRP administrators. Brought in line the same day, one at a time: spec, rationale, function
  map, test cases (67; calculator 47 passing) and the technical design (decisions and body; the body awaits
  Peter's review). Refined 2026-12-16 from a review: credits dated after today wait unbooked, SAM versions
  frozen across companies, runs rebuilt per line (TD-70, TD-72, TD-75; TC-CO-02). The `ie_base` module doc (`docs/modules/ie_base.md`, 3 steps) written
  2026-12-16. **`ie_base` step 1 done** 2026-12-16 (23 post-tests; UI checked as IE manager, engineer, IE user,
  payroll + IE manager; 18.0.1.0.1 adds the garment SAM to the variant form a template opens). **`mes_capture` step 2.1 done** 2026-12-16 (concurrency failures
  re-raised so syncs are retried; the unscanned job's 10-minute look-back; 100 post-tests with `ie_base`). **`ie_base` step 2 done** 2026-12-16 (booking, enrichment,
  change hook, close; 118 post-tests with `mes_capture`; UI checked). **`ie_base` step 3 done** 2026-12-17 (runs:
  difficulty and familiarity, overrides; 130 post-tests with `mes_capture`; UI checked): Step 3.1 done 2026-12-17 (a run's style class fixed at creation,
  TD-75 amended; style fields tracked; *IE Product Type*; 132 post-tests). **`ie_base` complete;** technical design §5
  aligned with it 2026-12-17. `ie_time` module doc written 2026-12-17
  (`docs/modules/ie_time.md`, 3 steps); TD-59, TD-60 agreed and new TD-76 (bundle minutes and worker-days rebuilt
  for every open period on a timer, no queue or hooks) agreed the same day. **`ie_time` step 1 code done 2026-12-17**
  (grants, leader limit, completeness date; 11 tests; 143 post-tests with `mes_capture` and `ie_base`).
  **2026-12-18 review before step 2** (Peter), in spec, technical design and `ie_time`'s doc the same day: moved credits
  get no bundle minutes (spec §9.2, §4.5; TD-59); worker-days stop at yesterday and the rebuild runs one worker at a
  time in savepoints, committing per worker from the scheduled job (TD-76); step 3 adds the grant's worker-day and line
  (D12) and M6 over credits with bundle minutes only; DEC-21a/TD-51 and TD-48's background close agreed; watch items
  TD-OPEN-16 (shares of credits without bundle minutes) and TD-OPEN-17 (groups at the cap); the simulation creates
  attendance too. **`ie_time` step 1 UI checked 2026-12-18:** a line leader could edit a production manager's grant
  past the limit, so grants became **request and approval** (spec DEC-31 revised, DEC-33; TD-77): leaders request, a
  *Grant Approver* (its own group, production management) approves or refuses; only approved grants count and they
  are locked; approval refused beyond the day's paid minutes or a code's cap; waiting requests block the close; the
  leader limit is gone. Spec, rationale, function map, cases (69; calculator 48), TD and the `ie_time` doc (step
  1.1; `ie_base` step 3.2 drops `ie.leader_grant_limit`) updated the same day. **`ie_time` step 1.1 and `ie_base`
  step 3.2 done** 2026-12-18 (149 post-tests; UI checked). **`ie_time` step 2 code delivered** 2026-12-18 (bundle
  minutes, worker-days, the nightly rebuild with isolation and commits only from the scheduled job, the close
  strict: a failed worker reopens the period; 23 new tests). **`ie_time` step 2 done** 2026-12-18 (172 post-tests with
  `mes_capture` and `ie_base`; UI checked). **`ie_time` step 3 code delivered** 2026-12-18 (`em_net`, ratios as
  ratios of sums, pace, the grant's worker-day and line, *Reporting* screens; 7 tests). **`ie_time` step 3 done**
  2026-12-18 (179 post-tests; UI checked): **`ie_time` complete.** **The order of work from here is
  `docs/Roadmap — Path to Shadow Mode v0.1.md`** (Peter, 2026-12-18; replaces the 2026-12-14 order): nothing reaches
  production or a real line until every workstream is ready, documented and approved; the v1 modules, the pipeline,
  data seeding and MES checks on test hardware run in parallel; extended functions (boards, bonus-return analysis,
  shop-floor screens) follow the v1 modules; the simulation is the stability gate; go-live (shadow mode) comes last.
  **Defects are attributions on QC's inspection lines** (Peter, 2026-12-18; spec DEC-42, TD-78): no separate IE defect
  records, the worker is the credit's current holder. Spec, rationale, function map, cases (70; calculator 49) and
  technical design updated the same day. TD-OPEN-18: `mes_capture`'s plain row lock, to test. **`ie_quality` module doc
  rewritten** 2026-12-21 (`docs/modules/ie_quality.md`; step 0 = `ie_time` step 4 extension points).
  **`ie_time` step 4 and `ie_quality` step 1 done** 2026-12-21 (18 tests; 300 post-tests with `mes_capture` and
  `qms_quality_control`; UI checked). **Repairs specified** 2026-12-21 (Peter's decisions in TD-79 and spec §6.5: only
  defects that name an operation, the repairer always entered, QC decides on the repair itself, partly passed, results
  corrected while the period is open): `ie_quality` step 2 (18 tests), on `ie_time` step 5 (repair minutes in the day's
  and family's earned minutes, shares and line; 3 tests). Spec, function map, cases (70) and technical design updated the
  same day. **`ie_time` step 5 and `ie_quality` step 2 done** 2026-12-21 (50 and 36 tests; 321 post-tests with `mes_capture`
  and `qms_quality_control`; UI checked). **Step 2.1 specified** the same day from the UI check (spec DEC-43, §6.7; TD-80, TD-79
  amended): every defect ends repaired or closed with a usage decision, one list *Defect Follow-up*, QC works in the
  inspection, repair results before the approval, the coupon fix. **Step 2.1 done** 2026-12-22 (44 tests; 329 post-tests; UI
  checked). **Quality analysis is QC's** (Peter, 2026-12-22; spec DEC-44, TD-81): no IE line rate; the worker and family
  defect rate goes to `ie_skill`; `ie_quality` step 3 shrinks to defects by operation (a pivot on the follow-up); a bridge
  `qms_quality_report_mes` gives QMS's report the bundles' line. **`ie_quality` step 3 and `qms_quality_report_mes` done**
  2026-12-22 (45 and 3 tests; 21 with `qms_quality_report`; UI checked): **`ie_quality` complete.**
  **2026-12-22 review before `ie_skill`** (Peter), through spec, rationale, function map, cases (70; calculator 49), MES
  specification and technical design, one at a time: **skill revised** (spec DEC-29 revised, TD-83): families are data,
  *proven* or *below*, with no approval; not working in a family never lowers it; the IE decides the **grade**, proposed
  at every close while the profile differs, each rejection with its reason, every decision kept; inactivity after 180 days
  without credits; a family is evaluated only with credited production pieces; no grades by hand at the start. **Repairs
  scanned** (spec DEC-45, MES-26, TD-82): the *Repair* key or `MES-REPAIR` card, then the coupon; a repair credit for
  the pieces cleared for repair, timed like any bundle, counting once QC passes it; `ie.repair` becomes its allocation to
  defects. Watch items OPEN-17 / TD-OPEN-19 (repair time against the SAM). **Repair rework done** 2026-12-22:
  `mes_capture` step 2.2, `ie_base` 3.3, `ie_time` 6 (bundle time on standard minutes, pieces × SAM), `ie_quality` 4
  (migration deleted the test repairs); 246 post-tests with `mes_capture`, 154 with `qms_quality_control`.
  **`mes_terminal` step 1.1 installed** 2026-12-23 (the *Repair* key and `MES-REPAIR` card; 8 tests; device checks wait for the
  hardware); MES §5.2 corrected: only a plain scan finishes a repair. **`ie_quality` step 5 done** 2026-12-23 (*Passed Pieces*
  and *Kind* on credits; 49 post-tests; UI checked). **`ie_skill`** (`docs/modules/ie_skill.md`, 2 steps) agreed 2026-12-23:
  inactivity after 365 days (`ie_base` step 3.4), a grade by hand counts as activity, decisions on the current period's
  record, the leeway from the monthly record's proven families. Its step 1 code (evaluations, family results, monthly
  records, proposals, inactivity) done 2026-12-23 (17 post-tests; UI checked). Step 2 code (*Approve*, *Reject*, *Set Grade*,
  *Grade Review*) done 2026-12-23 (26 post-tests; UI checked): **`ie_skill`
  complete.** `ie_incentive`'s module doc (`docs/modules/ie_incentive.md`, 4 steps) agreed
  2026-12-23 (spec DEC-46, TD-84): attendance stays the clock (working minutes from scans considered and set aside), days
  with output above paid time listed before the close; the ramp allowance as a report figure; line and style efficiency
  and the worker's monthly sheet added; capture monitoring deferred; the self-funding analysis designed next after this
  module. The function map's *Built in* column shows the state of every function: update it with each finished step.
  Cases: 71 (calculator 49). **`ie_incentive` step 1 done** 2026-12-23 (thresholds, ramp lines, *Paid Time to Check*;
  9 post-tests, 137 with `ie_time`, `ie_quality` and `ie_skill`; UI checked). **Step 2 done** 2026-12-23 (leeway, the monthly
  record, the payroll read; 149 post-tests; UI checked). **Step 3 done** 2026-12-24 (reports, with product type beside
  style at Peter's suggestion; 153 post-tests; UI checked). **Step 4 done** 2026-12-24 (the worker's monthly sheet, one page
  in Vietnamese, no money; 28 post-tests; UI checked): **`ie_incentive` complete, and with it every v1 IE module.**
- **Next (Peter, 2026-12-24): read `docs/IE-MES/IE_Handoff_2026-12-26.md` first.** Peter brings two proposals, one after the
  other: (1) changes and enhancements to **skill evaluation** and other IE aspects (spec OPEN-18); (2) the **self-funding
  check or an alternative** (spec OPEN-19). The note holds skill as built, what a change touches, the decisions a proposal
  may reverse, and input on self-funding that is not agreed. No code before the decisions are in the documents.
- **Docs before work:** bring every affected document, this file and memory up to date before resuming
  building (Peter, 2026-12-12).

**Documents** (`docs/IE-MES/`). Each is a versioned file. Superseded versions and earlier steps
(spec v0.6, fit-gap, roadmap, technical design v0.4, …) are kept in `docs/IE-MES/Archive/`.

| Document | Role |
|---|---|
| `IE_Business_Logic_Spec_v1.1.md` | The business rules of record (DEC, OPEN, FLAG-TECH) |
| `IE_Framework_Rationale_v1.1.md` | The reasoning, with worked numbers; paired with the spec |
| `IE_Module_Function_Map_v1.1.md` | The v1 scope, the document set and the workflow for changing it |
| `MES_Specification_v0.1.md` | Shop-floor capture: terminals, bundles and tickets, scans, offline sync, the review list, security (MES decisions) |
| `Bundle Tickets — Design Note v0.1.md` | Bundles, sections and one ticket per section, coupons and symbology, media, printers, scanners, the pilot; how sections relate to timeSSD's groups and QMS object parts |
| `IE_Acceptance_Test_Cases_v1.1.md`, `ie_reference_calc_v1.py` | Expected results; the code is correct when it reproduces them. Run `python3 ie_reference_calc_v1.py --doc IE_Acceptance_Test_Cases_v1.1.md` |
| `IE_Technical_Design_v1.0.md` | Models, fields and computations per module, the build order, security, tests and setup (TD decisions) |
| `IE_Handoff_2026-12-26.md` | Working note for the next reviews (skill evaluation, self-funding): state, skill as built, what a change touches. Archived once they are written into the documents |
| `IE_Design_Review_v0.1.md`, `IE_Research_Brief_v0.1.md`, `IE_Research_Findings_v0.1.md` | The ground-up review (decisions D1–D12) and the industry research behind it |

- **Changing the business documents** (spec, rationale, function map, cases) follows the function map's
  workflow: decide → spec → rationale → map, one document at a time with Peter's review in between.
- **Decisions are recorded the same day** as a dated row in the decision log of the document that owns
  them (spec §0, MES specification §0, technical design §0). Memory only points to the documents.
- **The calculator is a `.py` under `addons/`:** saving it restarts the server through auto-reload. Write
  and test it in the scratchpad, then copy it once.
- **Modules,** in build order for shadow mode (technical design §1). Each step must pass its acceptance
  cases before the next:
  1. `mes_capture`: bundles, sections and tickets, terminals and their tokens, the supervisor group and settings (step 1); scans, credits, judging, review list, the sync endpoint (step 2);
  2. `mes_terminal`: the offline web app at `/mes`;
  3. `ie_base`: master data (machine types, families on one machine type, methods, product types), SAM versions, IE fields on credits, production runs, periods, parameters;
  4. `ie_time`: grants, bundle minutes, worker-days;
  5. `ie_quality`: defects, clearance for repair, repair results;
  6. `ie_skill`: family results and grade decisions;
  7. `ie_incentive`: threshold, leeway, excess, the monthly record, the payroll read.

  Later: `ie_line`, `ie_valuation`, `ie_realtime`.
- **Payroll's design** still reads IE units and an attainment from IE. IE v1 provides excess minutes
  and the grade instead, so payroll's design is to be updated through payroll's own workflow (technical
  design §16).
- `mrp_bom_conversion_cost` comes before the suite and sits outside it (technical design v0.4 TD-52, kept in
  v1.0). When an MO is done, it sets the MO's *Extra Unit Cost* to the BoM's conversion minutes × the
  company's approved conversion cost rate in force on the valuation date, and the MO keeps the rate and
  minutes it used. Finished goods therefore carry a conversion cost before `ie_valuation` exists.
  - Rates (`mrp.conversion.cost.rate`) are dated, approved by accounting administrators and locked once
    approved.
  - `ie_valuation` (deferred) will depend on it and read the same rates. For products with an IE standard
    it supplies the minutes from IE's SAM; the BoM's minutes stay for the rest.
  - Spec: `docs/modules/mrp_bom_conversion_cost.md`.

---

## The VN e-invoice modules

Vietnamese e-invoices as records in Odoo, and their reconciliation with the tax authority's portal.
Outside the QMS-PMS and IE-MES suites.

| Module | Role | Design |
|---|---|---|
| `l10n_vn_einvoice` | The e-invoice record (one per legal invoice per company) read from its XML; attaching an XML to a bill or invoice; draft vendor bills from XML; VAT codes mapped to taxes | `docs/Accounting/VN E-Invoice — Design.md` |
| `l10n_vn_einvoice_reconcile` | The portal's Excel lists imported through `excel_import_export`, grouped per invoice and matched to e-invoices | `docs/Accounting/VN E-Invoice Reconciliation — Design.md` |

- The XML format reference is `docs/Accounting/vn_einvoice_field_dictionary.json` (Peter's, from
  QĐ 1233/QĐ-CT, also in that folder). The design documents decide what Odoo stores and names.
- Samples live **outside the repo**, in `Odoo-Build/accounting-samples/`: `old/` the first XML invoices
  and the recreated cash-register list, `new/` the official portal exports and per-invoice ZIPs. They
  hold lookup codes (*Mã số bí mật*, *Số bảo mật*) and private buyers' names, addresses and citizen IDs,
  so they are never committed. A test fixture made from one goes into the module's `tests/data/` with
  its lookup codes replaced by `REDACTED` and any private buyer's data replaced by made-up values.
- The portal delivers each invoice as a ZIP (`invoice.xml` with a viewer). The modules do not read ZIPs;
  they are unzipped outside Odoo (Peter, 2026-10-31).
- `l10n_vn_edi_viettel` (core, installed) issues sales invoices through Viettel SInvoice. A bridge to it
  is planned, not built.

---

## The VN voucher modules

Printed Vietnamese vouchers and purchase forms, signed by hand. Design:
`docs/Accounting/VN Vouchers — Design.md`. All steps done (2026-11-17): `l10n_vn_voucher` steps 1–3 (shared layout,
order-form blocks, cash vouchers; 19 tests), `l10n_vn_voucher_stock` steps 1–2 (stock vouchers and *Biên bản giao nhận*, 16 tests),
`l10n_vn_purchase_report` steps 1–2 (17 tests), `l10n_vn_sale_report` step 1 (7 tests).

| Module | Role |
|---|---|
| `l10n_vn_voucher` | Shared A4 layout (header, Số/Nợ/Có box, signatures, copies, amount in words); *Phiếu thu* and *Phiếu chi* from cash journal entries, with their own PT/PC series |
| `l10n_vn_voucher_stock` | *Phiếu nhập kho* and *Phiếu xuất kho* from transfers, configured per operation type; *Biên bản giao nhận hàng hóa* |
| `l10n_vn_purchase_report` | Purchase order (titled *đơn đặt hàng gia công* for subcontracting), compact purchase order (one row per style), blanket order (*hợp đồng nguyên tắc*, or *hợp đồng gia công* with material norms) |
| `l10n_vn_sale_report` | Sales order (*báo giá* / *xác nhận đơn hàng*) and compact sales order |

- Cash vouchers belong to posted entries in cash journals, never to `account.payment`: the Pay button is
  not used (Peter, 2026-11-13). In Odoo 18 those entries come from the cash journal's transactions (statement
  lines); a hand-keyed entry can only use a *Miscellaneous* journal.
- Vouchers print accounts, prices and amounts as posted, never typed into the form.
- `stock_picking_type_partner_owner` (generic, OCA-style, depends on `stock` only) goes with the customer-material
  flow: *Partner Owns the Goods* on an operation type makes its transfers assign the goods to their partner, or
  their sales order's customer, as owner, keeping customer material out of valuation. Done 2026-11-17, 6 tests;
  spec `docs/modules/stock_picking_type_partner_owner.md`.

---

## The VN payroll modules

Vietnamese payroll for the garment company on OCA `payroll` and `payroll_account`, which stay the engine
and the records: our modules compute each payslip's figures in Python (the *pay context*) from
configuration, and the salary rules only read them. **The modules enforce no pay policy:** how a
component counts for SI, OT and PIT is configuration, and legal checks report at a configurable level.
The company's current pay scheme and its target policy are both configurations (Pay Policy §2).

**Documents** (`docs/HR-Contract-Payroll/`), versioned like IE's; read the latest:

| Document | Role |
|---|---|
| `Vietnam Payroll Regulation Reference v*.md` | The legal limits, rates and caps |
| `Pay Policy v*.md` | The current scheme (what goes live) and the target policy |
| `Payroll Requirements Specification v*.md` | What the modules must do (FR-xx) |
| `Attendance Specification v*.md` | The time input, shared with IE; its own module, not built |
| `Payroll Acceptance Test Cases v*.md`, `payroll_reference_calc.py`, `payroll_test_cases_template.md` | Expected payslips to the dong. The script generates every figure from the template; change a case there and regenerate, never edit figures by hand |
| `Payroll Fit-Gap v*.md` | Against OCA payroll and core (PFG decisions) |
| `Payroll Technical Design v*.md` | Models, fields and computations (PTD decisions) |

**Modules**, in build order:

| Module | Role |
|---|---|
| `base_time_parameter_strict` | Reads OCA time parameters strictly: 0 and False are values, a missing value raises (done) |
| `l10n_vn_payroll` | Components, scales, pay lines, people data, monthly inputs, the pay context, checks, runs and lock, payslip, statements, opening data; time from `hr_attendance_day` (step 10); contract types, participant types `TRAINING`/`CASUAL`, ID and contract-term checks (step 11); the pay group on the contract (step 12); the trial end on the contract form (step 12.1); PIT method *No withholding* with the check `pit_not_withheld` at *note* (step 13). Done: steps 1–13, 247 tests |
| `hr_attendance_day` | Each day's figures from Odoo's attendance (normal and night hours, OT and its night part, days worked, late, absent, correction reason); hours per paid day and night window on calendars. Done: steps 1–3, 20 tests |
| `hr_attendance_normalize` | Generic, OCA-style. Scanned times moved to the start or end of their shift within four windows per company (early/late check-in and check-out, minutes, 0 off, 1440 the whole day), before the attendance is saved, so overtime is computed once; each end's shift by where it falls, touching shifts by overlap; normalized once complete (import at creation, kiosk at check-out); original times kept. Replaces the hand-run *Normalize Attendance* action (attendance design note v0.3, AD-05). Done: steps 1–2, 20 tests |
| `l10n_vn_payroll_garment` | The current scheme as configuration, loaded per company from Settings: components, scales (`BASE` by group, `PROD` totals, `GRADE`), structure, policy parameters, check levels, contract types, the advance limit and eligible pay groups (steps 7, 8), the account mapping by code (step 4), probation at 100% (step 9), base 3,700,000 kept, union dues on 338212, entered `PIECE` (step 10). Done: steps 1, 4–10 (31 tests); steps 2 (`auditlog`), 3 (pay-line proposal) to do |
| `l10n_vn_payroll_payment` | Salary advances and each run's payment list (bank file, cash list), without accounting (PTD-24). Done: steps 1–2 (advances: earned-pay limit, pay-group eligibility from the month's contract, settlement on payslips; payment lists for payday and advances with the bank file, cash list and *Mark as Paid*; 47 tests) |
| `l10n_vn_payroll_account` | Posting per run of payslips whose participant type is *posted*; payment entries from *Mark as Paid*; 3341 reconciled per employee; department cost groups and component accounts; posting switched on per company. Done: step 1 (14 tests) |
| `l10n_vn_hr_contract_document` | The labour, probation and training contracts printed from the Odoo contract: the form from the contract type, salary terms from the pay lines by each component's print mode, the company's own clauses as a wording record per company, the data a form needs (company representative, ID issue date and place, permanent address) with a missing-data warning; approve-and-lock, versions, and amendments printed as annexes. Done: steps 1–3.2 (69 tests; 1.1: extra articles per company and form, individual terms per contract; 2: approval with numbers per form and year, versions with term snapshots, the lock on printed terms and pay lines, the per-company switch for running only when approved; 3: amendments with an effective date approved as numbered annexes, *Annexes for a Date*, *Next Contract*). Design: `docs/HR-Contract-Payroll/Contract Documents — Design Note v0.2.md`; wording: `Contract Forms — Research and Drafts v0.1.md` |

- Statutory parameters (`vn.*`) are created per Vietnamese company by `l10n_vn_payroll` at every install
  and upgrade, never overwriting edited values: OCA's company rule hides parameters without a company.
- **Live since November 2026 (paid 2026-12-03 on production):** go-live done with `Odoo-Build/payroll-golive/` (corrections, setup, month inputs; runbook and results there). Since go-live: engine steps 14 (paid leave per participant type) and 15 (personal ID required per participant type), garment step 11 (variable pay and training allowance by days worked: leave pays the base only); full `-u l10n_vn_payroll` = 414 post-tests. Pay Policy v0.8 is current. Staff guides: `docs/Procedures/HR-Payroll/` (English drafts and Vietnamese translations, menu paths as on the Vietnamese screen), pasted into Knowledge (OCA `document_page`) for staff; `document_page_report_plain` (generic, done: step 1, 2 tests) prints knowledge pages without the company letterhead, in DejaVu Sans for Vietnamese. Open: contracts approval and wording, SI/PIT statements and workflows, the December cycle; details in the payroll memory's latest handoff.
- The old payroll rules on the instance (`MINW`, `PALV` …) and the old October batch are still to be archived and cancelled on production (Technical Design §29).

---

## Module docs

`docs/modules/<module>.md` is the technical specification of one module: folder tree,
manifest, models with every field and constraint, access rules, views, menus, and a
steps table that doubles as the progress log.

It contains **no commands and no instructions** — no install, upgrade, test or
troubleshooting steps — and no explanation of how things work. Reasoning belongs in
the design documents; commands belong in the chat reply beside the doc. Written out, the doc
should be enough to rebuild the module's code.

One step per cycle: spec the step in the doc → inspect it, flag uncertainties → Claude
delivers the files, Peter installs and tests → both inspect the result → correct the
doc → next step. Before the code exists the doc leads; once a step passes, the doc is
corrected against the code that actually runs. A gap between the two is a bug in the doc.

---

## Odoo 18 conventions

Verify any of these against `../odoo` and `../oca` if a detail matters — this list is
a starting point, not an authority.

### Module skeleton

```
module_name/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   └── model_name.py
├── views/
│   └── model_name_views.xml
├── security/
│   └── ir.model.access.csv
├── data/
└── readme/               ← OCA-style fragments: DESCRIPTION.md, USAGE.md, etc.
```

### Manifest

```python
{
    "name": "Module Title",
    "version": "18.0.1.0.0",        # OCA format: <odoo>.<major>.<minor>.<patch>
    "license": "AGPL-3",
    "category": "...",
    "depends": [...],
    "data": [
        "security/ir.model.access.csv",
        "views/...xml",
    ],
    "installable": True,
}
```

### Version-specific gotchas

These changed in Odoo 17 and catch code written against older versions:

- **`<tree>` is now `<list>`** in view XML.
- **`attrs` and `states` are gone.** Conditional display is a direct attribute
  holding a Python expression: `invisible="state == 'draft'"`,
  `readonly="not can_edit_priority"`, `required="nc_type == 'supplier'"`.
- Computed fields need `@api.depends`; the method is `_compute_<field_name>`.
- A stored computed field needs `store=True` explicitly.

### Tests that create core records

**A test whose fixtures create a record of a core model other modules extend —
`product.template`, `product.product`, `res.partner`, `res.users` — must be
`@tagged("post_install", "-at_install")`.**

`at_install` tests run the moment their own module loads, while modules further down
the graph are still unloaded. Columns those modules added are NOT NULL in the database
but absent from the registry, so no default applies and the INSERT fails. Seen twice:
`res_partner.autopost_bills` (from `account`) and `product_template.sale_line_warn`
(from `sale`). OCA documents the same trap in
`maintenance_plan/tests/common.py:10-14`.

Everything else stays `at_install`, where a test runs closest to the change it guards.

### Security

**Every new model needs an `ir.model.access.csv` entry** or it is inaccessible,
including to admin. This is the most common cause of a module that installs
cleanly and then appears broken.

### Naming

- Custom models are prefixed `qms.` — e.g. `qms.defect.code`.
- Fields added to OCA or core models are prefixed `qms_` when they are declared by a
  `qms_*` module, so they cannot collide with a future upstream field. Modules named in
  OCA's `<base_module>_<feature>` form and intended for contribution use unprefixed
  names, since the prefix would carry this system's name upstream —
  `mgmtsystem.action.maintenance_request_id` in `maintenance_mgmtsystem_action` is
  unprefixed for that reason, while `mgmtsystem.nonconformity.qms_maintenance_request_id`
  is not. This supersedes the plan's earlier exemption for the link fields §7.10 names
  without a prefix.
- Modules use `qms_` when they belong to this system, or OCA's
  `<base_module>_<feature>` form when generic enough to contribute upstream.
- The IE-MES suite uses `ie_` / `ie.` for IE modules, models and fields added to core or OCA models,
  and `mes_` / `mes.` for MES. The capture layer both share is `mes_capture` (technical design TD-01).
- The VN e-invoice and payroll modules follow core's localisation conventions: modules `l10n_vn_<feature>`; models
  `l10n_vn.<name>`, like core's `l10n_ke.item.code` or `l10n_latam.document.type`; and the `l10n_vn_`
  prefix on fields added to core or OCA models, as `l10n_vn_edi_viettel` does.

---

## Lessons from building

Each was found by running code, not by reading it. Details and source references are in
the module doc named.

**Tests**
- Tests creating core records are `post_install` — see *Tests that create core records* above.
- Test methods inherited from a shared base class are collected only with
  `allow_inherited_tests_method = True`; without it the run passes with zero tests. Check
  the test count, never just `exit=0`. (`qms_catalog`)
- Build fixture codes from `unique_code_prefix()` — `ref_code` is unique per table and the
  instance holds real data. (`qms_catalog`)
- Tests that look records up by a business key, such as a partner's tax code, meet the instance's
  real records, including ones made during UI checks — partners are shared across companies, so a
  test company of its own does not hide them. Clear or neutralise them in `setUpClass`; the test
  transaction rolls it back. (`l10n_vn_einvoice`, step 3)
- Asserting on tracking takes two `self.env.cr.precommit.run()` calls, one **before** the write and one after:
  `create()` parks a "no tracking" marker for the record until precommit runs (`mail/models/mail_thread.py:335, 523-531`),
  so a write before that tracks nothing; messages post only at the second run. A savepoint (as in `assertRaises`)
  also runs precommit, which hides the need. (`qms_nonconformity`; `ie_base`, step 3.1)
- A dependency or constraint trigger that no test exercises is decoration. Write the test
  that changes that field on an existing record. (`qms_catalog`, `qms_nonconformity`, `qms_determination`)
- An access test needs a positive control — the same user succeeding at an ordinary write —
  or it passes for the wrong reason. (`qms_catalog`, dropped step 6)
- Act as a test user through an environment limited to that user's companies —
  `self.env(user=user, context=dict(self.env.context, allowed_company_ids=[company.id]))` — not
  `with_user` alone. When the fixtures widen `allowed_company_ids` (to work in a test company beside the
  superuser's), `with_user` keeps that list, and Odoo refuses a user who does not belong to every company
  in it: *Access to unauthorized or invalid companies*, raised before the test checks anything.
  (`l10n_vn_payroll`, step 1)
- Tests and UI checks run as admin hide access bugs: the inspection's Nonconformities button had
  failed for every non-administrator since the OCA bridge was installed, and only a UI check as a
  role-matrix user found it. Check the UI as the users who will use it, and give each access path
  a test as such a user. (`qms_quality_control`, step 6)
- In a `TransactionCase`, start `patch.dict` per test — `self.startPatcher` in `setUp`, or a `with`
  block — never with `startClassPatcher`: after every test Odoo reads `.target` from each active
  patch, which `patch.dict` lacks, and every test errors (`odoo/odoo/tests/common.py:1117-1122`).
  (`zalo_oa`, step 1)
- A test that creates a `base.automation` must call `self.env["base.automation"]._unregister_hook()`
  in `tearDown`: the rule patches `create`, `write` and `_compute_field_value` onto the model class,
  the rollback does not undo it, and Odoo's after-test attribute check fails every later test
  (`base_automation/tests/test_automation.py:12-14`). (`zalo_oa`, step 3)
- No `HttpCase` or tour can run on this image. Before a post-install suite that holds an `HttpCase`,
  Odoo pregenerates every asset bundle (`odoo/odoo/service/server.py:1437-1440`), and the image's build
  deletes every subfolder of each `tests/` folder (`images/odoo/Dockerfile:49`), so core's test bundles
  name missing files and the whole post-install run aborts. The at-install tests have passed by then, so
  their count alone looks green: check the post-install count too. Core runs from the image's
  `/opt/odoo`, so `../odoo` still holds the deleted files. Put route logic in a model method tested by a
  `TransactionCase`, keep the route thin, and check its HTTP wiring with `curl`. (`zalo_oa`, step 4)
- A test that renders a report (`_render_qweb_html`, `_render_qweb_pdf`) must be `post_install`. Rendering loads
  `web.report_assets_common`, which includes `web._assets_primary_variables`, where `website` adds its snippet
  variables (`website/__manifest__.py:238`). At install time `website` is not loaded yet and the bundle refuses its
  files (*Unallowed to fetch files from addon website … Addon website is not installed*). (`document_page_report_plain`,
  step 1)
- Never import from a core module's `tests` package (`odoo.addons.account.tests.common` and its
  `AccountTestInvoicingCommon`, and the like). On this image that package's `__init__` reaches
  `mail/tests/__init__.py`, which imports its `discuss` subfolder, deleted by the same build step, and the
  whole `-i`/`-u` run fails before any test (`No module named 'odoo.addons.mail.tests.discuss'`). Build
  fixtures on `TransactionCase`: create a company, link it to the test user, load its chart with
  `account.chart.template.try_loading`. The failed run still commits the module's tables, menus and
  views while its state stays *uninstalled*; running `-i` again completes it. (`l10n_vn_einvoice`, step 1)
- Loading a chart with `account.chart.template.try_loading` into a company without accounting first deletes
  that company's journals, accounts and taxes (`account/models/chart_template.py:205-217`), including ones the
  fixtures made before. Create journals after loading the chart. (`l10n_vn_payroll_account`, step 1)
- An `-u` test run can exit 0 with failing tests: 40 failed with no summary line and `exit=0`. Judge a run by its
  `FAIL:` / `ERROR:` test lines and the post-tests count, never the exit code. (`l10n_vn_payroll_account`, step 1)
- A module that adds behaviour to every company (posting, a check) runs inside the tests of the modules it
  extends, which never configured it: make it a per-company switch, off by default, or their tests fail.
  (`l10n_vn_payroll_account`, step 1)
- Products created in tests get an internal reference from OCA `product_sequence` (`PR/00141`), so their
  `display_name` reads `[PR/00141] name`. Compare printed names with the name read under
  `with_context(display_default_code=False)`, and never assert a coded name absent: it passes for the wrong
  reason. (`l10n_vn_purchase_report`, step 1)
- A transfer's `group_id` is a read-only copy of its moves' group (`stock/models/stock_picking.py:582-584`):
  passed to `stock.picking.create` it is dropped without error. Set the group on the moves.
  (`l10n_vn_voucher_stock`, step 2)
- A new company's calendar copies the attendance of the environment's company
  (`resource/models/resource_calendar.py:45-60`), so a test company's calendar here is the garment company's:
  Monday to Saturday, with lunch-only lines on Sunday. Derive expected working days from the calendar's
  non-lunch attendance, never from a Monday–Friday assumption. (`l10n_vn_hr_contract_document`, step 1)
- A module that extends another module's model must name its private helpers apart: a method of the same name
  silently replaces the original for every caller. Contract documents gave the pay-line model a
  `_l10n_vn_refuse(contract, component)`, which replaced the engine's `_l10n_vn_refuse()`, so the engine's lock
  crashed with a `TypeError`; its own tests passed. Prefix helpers with the module's word, and after a step that
  extends another module's models, run that module's full suite too. (`l10n_vn_hr_contract_document`, step 3.2)
- A record's chatter note from code uses `_message_log`, not `message_post`, when the acting user may have no
  email address: `message_post` raises *Unable to send message, please configure the sender's email address*
  (`mail/models/mail_thread.py:2928`), `_message_log` does not. Test users without an email catch it.
  (`mes_capture`, step 1)
- A work centre created for another company in a test takes the current company's calendar, and the create is
  refused (*Incompatible companies*): pass that company's `resource_calendar_id`. (`mes_capture`, step 1)
- Approving overtime in a test (`validated_overtime_hours`) under *by manager* validation must come after all of the
  worker's attendances are created: creating one makes Odoo recompute the validated overtime of the worker's
  attendances still awaiting approval back to their full overtime (`odoo/addons/hr_attendance/models/hr_attendance.py:498-510`).
  (`ie_time`, step 2)
- `assertRaisesRegex` does not roll back: Odoo wraps only `assertRaises` in a savepoint
  (`odoo/odoo/tests/common.py:485-513`), so records a refused block had already written stay for the rest of the
  test. Use `assertRaises` and check the message on `caught.exception`. (`ie_quality`, step 1)
- A field that a constraint or check requires must be on a form the user can reach. Tests that set it in
  code pass regardless: `l10n_vn_payroll` required `trial_date_end` for a probation clause from step 2,
  no view on the instance showed it, and a clause could not be saved from the form until step 12.1. A UI
  check must walk each such path. (`l10n_vn_payroll`, step 12.1)

**Scripts**
- Scripts run through `odoo shell`, such as the IE prototype harness, live outside `addons/`:
  auto-reload watches every `.py` under the addons path, so a script there restarts the server.
  (`ie-prototype`)

**ORM**
- Setting a value by SQL in a test after an ORM write: call `self.env.flush_all()` before the SQL. Otherwise the
  pending ORM write is flushed later (by `invalidate_recordset()`, which flushes first, or by the next search) and
  overwrites the SQL value. (`mes_capture`, step 2)
- `@api.constrains` runs only when its fields are in the create/write values, so it cannot
  catch an absent value; use a SQL CHECK. (`qms_determination`)
- A non-stored recursive compute must read through the same path its `@api.depends` names:
  invalidation cascades only through cached records. (`qms_catalog`, step 5)
- An editable stored compute keeps a record's value when the method does not assign it.
  (`qms_nonconformity`)
- Read ancestors from `parent_path`, not a `parent_of` search, which drops archived
  records. (`qms_determination`)
- `related_sudo=False` applies the user's record rules; a model ACL still raises, so gate
  the column with `groups`. (`qms_determination`)
- Anything reaching `hr` fields (`employee_id`) needs `hr` declared — put it in a bridge
  module. (`qms_nonconformity_hr`)
- A field left out of `create()` is cached as its empty value (`0.0` for a Float) while its
  column stays NULL, and a write equal to the cached value is skipped: writing `0` over a NULL
  in the transaction that created the record can silently do nothing. A fetch in a later
  transaction caches NULL as `None`, so the bug hides outside it. Invalidate the field first,
  and assert stored values through SQL, not the ORM. (`maintenance_sla`)
- A stored compute does not run when its dependency is written: it is marked pending and runs
  at the next read or flush, reading its sources as they are then. A snapshot that copies a
  source it does not depend on therefore copies that source's value at the first read, not at
  the write — so a test that edits the source before reading the snapshot sees the edit copied.
  Read the field before changing the source. (`qms_fabric_inspection`)
- A required stored compute needs `precompute=True`. Without it the value is computed after the
  INSERT, and the column's NOT NULL refuses the row on every `create()` — the batch's template, computed
  from its list kind, failed all 13 tests this way. Core does it for the move's `date`
  (`account/models/account_move.py:145`). (`l10n_vn_einvoice_reconcile`, step 1)
- Odoo 18 lets only *Settings* read `ir.actions.act_window` records, so `env.ref(action).read()`
  raises for everyone else — some OCA 18 ports still do it. Read an action with
  `self.env["ir.actions.act_window"]._for_xml_id(xmlid)`, which reads it as superuser.
  (`qms_quality_control`, step 6)

**OCA modules**
- `mrp_bom_attribute_match` is installed: a bill-of-materials line may leave *Component* (`product_id`) empty and
  name a *Component (product template)* (`component_template_id`), the variant being chosen from the finished
  product's attributes when an order is built. Such lines are intentional, not damage. Code that lists BoM
  components resolves them with `mrp.bom._get_component_template_product(line, product, line.product_id)`
  (`oca/manufacture/mrp_bom_attribute_match/models/mrp_bom.py:327-364`). (`l10n_vn_purchase_report`, step 2.1)
- `excel_import_export` cannot read a template's `_HEAD_` cells from an `.xlsx`: for a head cell it
  passes the cell's value to its converter (`oca/server-tools/excel_import_export/models/xlsx_import.py:209`),
  which reads `.value` from it (`models/common.py:301`); the error is swallowed and every head cell
  arrives empty. Row columns get the cell itself and work. It also never checks a file's title or
  headers: it reads by position. Read single cells with `openpyxl` and check the layout yourself.
  (`l10n_vn_einvoice_reconcile`, step 1)

**Views**
- View inheritance may not select on a translated attribute such as `@string`; select
  positionally. (`qms_nonconformity`)
- A button's `confirm=` is fixed text; report anything dynamic after the click with a
  `display_notification`. (`qms_determination`)
- A field `domain` may be a bare field name or a domain expression, not an attribute access:
  `domain="parent.x"` fails view validation on install. Write `domain="parent.x or []"`.
  (`qms_fabric_inspection`, step 1)
- A form saves only the fields it may write: a field shown `readonly` is left out of the values sent, also on
  one2many lines computed in the form, unless it carries `force_save="1"`. A wizard whose lines were computed
  in the form then created them without their read-only required field ("a mandatory field is not set");
  tests that build the wizard in code pass regardless. (`mrp_production_owner_invoice`, step 1)
- A date filter's `default_period` accepts only `year`, `month` (with offsets such as `month-1`) and the
  quarters (`odoo/odoo/addons/base/models/ir_ui_view.py:1640-1648`); `today` fails view validation and stops the
  whole `-u` before any test. Leave `default_period` out, or use a domain filter. (`mes_capture`, step 2)
- `report_action()` sends an administrator to the document layout wizard instead of the report when the
  company has no layout (`odoo/addons/base/models/ir_actions_report.py:1166-1167`). A report that does not
  use the company layout returns `report_action(records, config=False)`. (`l10n_vn_hr_contract_document`,
  step 1)

---

## Working style

**Ask rather than assume** when a choice would change the architecture, add a
dependency between modules, or alter a recorded decision (the QMS plan's §9; the IE
documents' DEC, MES and TD tables).

**Decide alone** on ordinary implementation: method names, file organisation,
view layout, helper structure.

**Prefer** reusing an OCA model over defining a new one; adding a field over
overriding a method; suggesting over enforcing. This is the governing constraint of
both suites — maintenance cost, not feature count, is the thing being optimised.

**When something doesn't work**, report what actually happened rather than
describing what should have. Real behaviour comes from the instance's logs and
test output, and from Peter. Treat those as authoritative and do not paper over a
failure with a plausible explanation.

# Roadmap — Path to Shadow Mode

**Version:** v0.1 · 2026-12-18
**Purpose:** The general order of work from today to the start of IE-MES shadow mode: the workstreams, how they
depend on each other, and where each one's details live. A reference to point to, not a design. Each item names the
document that owns it, or says that none exists yet.
**Basis:** Peter's direction of 2026-12-18; the IE-MES documents (`docs/IE-MES/`), the module docs (`docs/modules/`)
and `addons/CLAUDE.md`.

---

## 1. Principle

- **Nothing reaches production, and no real data is collected, until every workstream below is ready, documented
  and approved.** This is a real company. Mistakes made in production are hard to clean up.
- **Go-live is the start of shadow mode** (spec DEC-16, §14). It is one decision, taken at the end (§3, item 7).
- **Stable before live.** A production simulation on the test instance is the gate (item 6). Everything is made
  functional, viable and stable there first.

## 2. Where things stand (2026-12-26)

- **MES:** `mes_capture` steps 1 to 2.2 done. `mes_terminal` steps 1 and 1.1 installed, checked with `curl`; its
  device checks wait on the hardware.
- **IE:** `ie_base`, `ie_time`, `ie_quality`, `ie_skill` and `ie_incentive` complete: every v1 IE module is built.
- **Function by function:** the *Built in* column of `docs/IE-MES/IE_Module_Function_Map_v1.1.md`.
- **Next:** two proposals by Peter, first on skill evaluation and other IE aspects, then on the self-funding check or an
  alternative (`docs/IE-MES/IE_Handoff_2026-12-26.md`).
- **Everything runs on the test instance only.** Nothing of IE-MES is on production.

## 3. Workstreams

### 1. Code base: the v1 modules
- **Built** (2026-12-24), each with its module doc; readiness in the technical design §1. Peter's proposals on skill
  evaluation and other IE aspects may change them.
- The remaining MES steps: `mes_capture` step 3 (manual transfer, MES-14), `mes_terminal` step 3 (queue export).
- Payroll's design is updated to read excess minutes and the grade (technical design §16, TD-OPEN-12).

### 2. Code base: extended functions brought forward
Deferred from v1 (spec DEC-34, §15) and now wanted before shadow mode. Each needs its own design, and bringing them
into scope revises DEC-34 through the spec workflow.
- **Live diagnostics and boards** (real-time, spec §15; DEC-19: same definitions as the period figures, diagnostic
  only).
- **Self-funding and bonus-return analysis:** whether the scheme earns more than the bonus costs. Management needs
  this to decide on implementation. It was the self-funding check of v0.6 §11.8; payroll plans to supply labour cost
  per period.
- **Shop-floor screens:** a performance board and ranking, SOP instructions at the station, and others still to be
  named. These are projections today.
- Open: which of these are needed before shadow mode and which can follow; privacy rules for figures shown on the
  floor (function map, *Later additions*, 5.x).

### 3. The full pipeline, A to Z
Every flow IE depends on, or that touches it, works as a procedure and is documented for the whole cycle:
- **Production planning:** MOs per variant and order or cut lot (DEC-25).
- **Cutting and bundling:** bundles generated from MOs, tickets printed. This is the direct prerequisite of IE.
- **Warehouse, quality** (QMS modules), **maintenance** (PMS modules), **supporting hardware** (terminals, scanners,
  printers, network).
- Each flow gets a staff procedure, like `docs/Procedures/`.
- Open: the list of flows and who owns each. Peter holds the full picture; not detailed here.

### 4. Functional data seeding
- **QMS/PMS:** catalogues (defect codes, object parts, profiles) and master data.
- **IE master data** for the company's existing products, entered in timeSSD's shape, never derived from timeSSD
  values (spec DEC-09, DEC-38):
  - machine types, operation families on them, with grades;
  - methods with SAM versions (PTMS);
  - BoM operations pointing to methods and naming their sections;
  - product types and ramp classes (difficulty) on styles;
  - skill benchmarks.
- Setup list: technical design §15.
- Open: the extent of the existing product base to cover, and the benchmark source for skill levels.

### 5. MES on test hardware
On the test instance, with test data only: no real line and no real data collection.
- **Device checks:** TC-CAP-04, 09 and 10, and the manual checks of technical design §14.3 (online and offline,
  undo, the identity idle time, clock offset, unknown codes).
- **V5** (`mes_terminal` step 2): one synthetic day of 4,000 scans from several terminals at once, with
  `workers = 2`, timed and compared with the same scans sent in order.
- **Ticket trials:** media, symbology and printer on test bundles (Bundle Tickets note §9, without the real-line
  week). Decisions: MES-23, OPEN-M3.
- Hardware preparation on Peter's side.

### 6. Production simulation: the stability gate
- Two months or more through the real routes on the test instance: workers, attendance, bundles and scans with
  realistic behaviour (late batches, conflicts, undos, missing finishes), grants, defects and repairs.
- It closes the periods and runs the payroll read and the bonus-return analysis.
- It measures the nightly rebuild's duration (to decide whether it can run hourly) and the share of bundles that end
  at the cap (TD-OPEN-17). It also feeds the shadow-mode watch items (TD-OPEN-16).
- Inputs: the seeded data (item 4) and the behaviour seen on test hardware (item 5).
- A script outside `addons/` (technical design §14.3), with its own plan first.

### 7. Approvals and go-live preparation
- Management sign-off on the scheme and its economics (item 2's analysis, item 6's results).
- Staff procedures and training. Odoo users for line leaders, grant approvers and supervisors, with two-factor login
  (MES-20). Badges. Terminals registered with their tokens. The factory's network in the allow-list.
- The production install, the IE start date (DEC-40), and parameters in shadow mode. Then shadow mode starts.

## 4. Order and parallel work

- Items 1, 3, 4 and 5 run in parallel.
- Item 2 is designed once the v1 modules (item 1) are built; its analysis needs their figures. The self-funding
  analysis, or the alternative Peter proposes, comes first and before the simulation.
- Item 6 follows items 1, 2 and 4, and uses what item 5 shows.
- Item 7 comes last.

**This replaces the order agreed on 2026-12-14,** under which the simulation and V5 came with `ie_time` and a
one-line pilot ran alongside: V5 now belongs to item 5, the simulation is item 6, and no pilot runs on a real line
before item 7.

---

## Change log

| Version | Date | Change |
|---------|------|--------|
| 0.1 | 2026-12-18 | First version, from Peter's direction of 2026-12-18 and the state of the IE-MES modules. |
| 0.1 | 2026-12-23 | §2 brought up to date; §4: the self-funding analysis first among the extended functions (Peter). |
| 0.1 | 2026-12-26 | §2 and §3 item 1: the v1 modules built; Peter's two proposals come next. |

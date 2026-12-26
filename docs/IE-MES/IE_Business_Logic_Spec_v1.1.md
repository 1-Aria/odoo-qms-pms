# IE Module — Business Logic Specification

**Version:** v1.1 (draft) · 2026-12-11
**Supersedes:** v1.0, kept as history; v1.0 replaced v0.6. v1.0 also closed the change proposals that were still pending against v0.6: fit-gap v0.3 §14, the single-scan note §6 and technical design v0.4 §17. What survives of them is folded in here; the rest is dropped (Appendix A).
**Basis:**
- `IE_Design_Review_v0.1.md`. Peter agreed its decisions D1–D12 on 2026-12-10; D4 was amended (no expert level, no machine-class count).
- `IE_Research_Findings_v0.1.md`.
- The decisions of the fit-gap and technical design that still stand (§0).
- Peter's decisions of 2026-12-11 on finish scans, the skill measure and confirmed upgrades (DEC-26, DEC-28, DEC-29, DEC-37).

**Scope:** The business rules of IE v1: definitions, formulas, rules and parameters. Technical implementation is out of scope and only flagged (`FLAG-TECH`, §16). The shop-floor capture interface (MES) has its own specification; this one states what IE needs from it.

**Companion documents:**
- **Rationale v1.1** (`IE_Framework_Rationale_v1.1.md`): the reasoning, with worked numbers.
- **Function map v1.1** (`IE_Module_Function_Map_v1.1.md`): the v1 scope index.
- **Acceptance cases v1.1 and reference calculator** (`IE_Acceptance_Test_Cases_v1.1.md`, `ie_reference_calc_v1.py`).
- **MES specification** (`MES_Specification_v0.1.md`).
- **Technical design v1.0** (`IE_Technical_Design_v1.0.md`).

**Status:** Business baseline v1.1, draft for Peter's review.
- A change follows the document workflow: decide → spec → rationale → scope.
- Each decision gets a dated row in §0 on the day it is made, and each version a change-log entry.

**Conventions**
- `[P]` is a configurable parameter. The values shown are starting values for shadow mode (§12).
- `[OPEN]` is an undecided item (§16). `FLAG-TECH` is a technical concern for the technical design (§16).
- **Minutes** are the common unit. **Dates** are local factory dates (UTC+7).
- **Precision:** calculations run at full precision. Rounding is for display; figures handed to payroll carry 2 decimals.
- **"Worker"** means anyone doing SAM-measured work (v0.6 said "operator").

---

## 0. Decision log

### 0.1 Decisions in force

| ID | Decision | Status |
|----|----------|--------|
| DEC-01 | **Individual scheme.** The bonus rests on each worker's own output. A line share stays a later option (OPEN-10). | Agreed 2026-10-12; reconfirmed 2026-12-10 (D11) |
| DEC-02 | **The time base for the bonus and for skill is paid time less off-standard time.** Scan times never enter the bonus. They only share a worker's available time between operation families (skill, §9) and feed the analytics (§7.3). | Agreed 2026-10-16; revised 2026-12-11 |
| DEC-03 | **Waiting for work is protected** by an off-standard grant (OS-03). | Agreed 2026-10-12; form per DEC-31 |
| DEC-04 | **One worker per operation per bundle,** credited with the whole bundle quantity. Workers never type quantities. | Agreed 2026-10-12; "bundle = MO" replaced by DEC-25 |
| DEC-05 | **Only good output counts.** A defect is deducted from the worker credited with that operation, at its SAM, on the detection date. A repair is a credit like any other, scanned and timed, that counts once QC passes it (§6.5). | Agreed 2026-10-12; repair credit 2026-10-21; confirmed 2026-12-10 (D9); defects as attributions on QC's inspections, the worker the credit's current holder, 2026-12-18 (DEC-42); repair rules completed 2026-12-21 (§6.5); repairs scanned as credits 2026-12-22 (DEC-45) |
| DEC-07 | **Learner leeway:** one factor on earned minutes in skill-evaluated families the worker has not proven (§9.4), up to a cap per family over the worker's whole history. No manual tags. | Agreed 2026-10-16; simplified 2026-12-10 (D8); proven families instead of qualifications 2026-12-22 (DEC-29 revised) |
| DEC-08 | **IE outputs quantities only.** Payroll holds rates, money, allowances and their legal form. IE suggests; payroll decides. | Agreed 2026-10-12; restated 2026-12-10 |
| DEC-09 | **Standards are IE's own master data,** entered by the IE in timeSSD's shape. SAM versions are dated per method. A SAM changes only for a method or specification change, or a proven standard error. | Agreed 2026-10-12; revised 2026-10-22 (TD-37) |
| DEC-10 | **Earned minutes stay pure** (pieces × SAM). Pay adjustments live only in the leeway and the threshold. | Agreed 2026-10-12 |
| DEC-11 | **Families are graded A/B/C** by the rubric (§3.5). | Agreed 2026-10-16 |
| DEC-12 | **Families on automatic or programmable machines are not skill-evaluated.** They earn and take deductions, but are never proven, get no leeway, and do not count towards the grade. The flag defaults from the family's machine type: not skill-evaluated for automatic and semi-automatic machines; the IE can override it (DEC-38). | Agreed 2026-10-16; default from the machine type 2026-10-20 (FG-18), restored 2026-12-12 |
| DEC-13 | **Ramp-up on new styles:** a lower threshold on a run's first production days, following a curve (§8.2).<br>• **Difficulty:** the class R1–R3 the IE sets on the style; a style without one takes the default `[P R1]`.<br>• **Familiarity:** worked out from the line's runs. A line that made the style within `[P 90]` days gets no ramp. Otherwise each earlier run of the style on that line within `[P 365]` days lowers the class by one (R3 → R2 → R1 → none). A line relearns a style faster than it learned it.<br>• **The start:** runs that start within `[P 90]` days of the company's IE start date get no ramp, since the line's earlier production is unknown. The IE overrides runs of new styles by hand.<br>• **Override:** the IE may set any curve on one run, none included, with a reason.<br>• The curves are fixed parameters. No familiarity score and no automatic fitting in v1. | Agreed 2026-10-16; simplified 2026-12-10 (D7); difficulty and familiarity, the start rule 2026-12-15 |
| DEC-14 | **Scope:** all SAM-measured work, by whoever does it. A worker is in scope for a period when they have at least one credit or defect deduction in it; there is no employee flag. | Agreed 2026-10-16; scope rule 2026-12-10 (review) |
| DEC-15 | **Floaters and other special cases** get no scheme adjustment. Payroll decides, using IE's skill data. | Agreed 2026-10-16 |
| DEC-16 | **Shadow mode before pay** (§14). | Agreed 2026-10-16 |
| DEC-19 | **Real-time figures,** when built, use the same definitions as the period figures and are diagnostic only. | Agreed 2026-10-17; real-time deferred (DEC-34) |
| DEC-21 | **All `[P]` parameters are configurable and dated.** Every figure uses the values in force for its date (§12). Capture settings (the repeat and undo windows, identity timeouts) are MES company settings instead, since they govern capture, not pay figures (technical design TD-62). | Agreed 2026-10-18; capture settings 2026-12-12 |
| DEC-21a | **Which date a figure reads parameters on:** a period's pay and skill figures use the values in force on the period's first day; a run uses those in force on its first day. | Agreed 2026-12-18 (TD-51) |
| DEC-25 | **Bundles are capture records under the MO.** At cutting they are generated from the MO, each with a quantity, shade and line, and a ticket with one coupon per operation. The MO stays per product variant and order (or cut lot), for stock and valuation. | Agreed 2026-12-10 (D1) |
| DEC-26 | **Start scan, and a finish scan when the bundle is done.** The first scan of a coupon credits the worker, dated by the scan's local date, and starts that bundle's time. Scanning the same coupon again finishes it. The finish is encouraged, never required: without it, the bundle's time runs to the worker's next start. There is no pause or resume, and nothing to do at breaks or shift end. | Agreed 2026-10-21 (TD-27, TD-11); finish scan 2026-12-11 |
| DEC-27 | **Capture works offline.** A scan's time is the terminal's clock. The rules apply when scans reach Odoo: the earlier scan of a coupon keeps the credit, and doubtful scans go to a review list. | Agreed 2026-12-10 (D2) |
| DEC-28 | **Skill is measured on the attended clock.** A family's efficiency = its net earned minutes ÷ the worker's net available minutes, shared between families each day by bundle time. Scan timing can only move time between families; it can never create or hide time. A grade set by hand by the IE, after a test for example, is the manual path. | Agreed 2026-12-10 (D3, pace); revised 2026-12-11 |
| DEC-29 | **The skill certificate is the worker's grade, approved by the IE** (§9.4–9.7).<br>• **Families are data:** each skill-evaluated family the worker has enough recent work in is *proven* or *below* by the criteria, with no approval. Not working in a family does not change its result; performing below the criteria does.<br>• **The grade** (G1–G4) follows from the proven families and how many are Grade A. Pay reads only the **approved** grade.<br>• **Proposals:** when the grade from the profile differs from the approved grade, an upgrade or downgrade is proposed, at every close while it differs. The IE approves or rejects it; a rejection gives a reason; every decision is kept.<br>• **Inactivity:** no work at all for `[P 365]` days makes the profile inactive: it starts again like a new worker's, and the grade returns to G1.<br>• No expert level and no machine-class count. | Agreed 2026-12-10 (D4 amended); IE confirmation 2026-12-11; **revised 2026-12-22 (Peter):** approval moves from each family to the grade; no per-family lapse or two-strike rule |
| DEC-30 | **IE reports excess minutes without a skill multiplier.** Payroll combines the bonus with any skill pay. | Agreed 2026-12-10 (D5) |
| DEC-31 | **Off-standard time is a grant of minutes** per worker and date, with a code and a note. It has no clock time.<br>• **Request and approval:** line leaders request grants; a grant approver (production management) approves or refuses them. Only approved grants count, and they are locked.<br>• **Controls at approval:** a day's approved grants may not exceed the worker's paid minutes, nor a code's cap per worker-day where the IE has set one.<br>• **Audit:** grants are audited monthly by code, requester, approver and line. | Grants agreed 2026-10-21 (TD-31); control revised 2026-12-10 (D6); request and approval, the paid-minutes check and caps per code instead of limits by role 2026-12-18 |
| DEC-32 | **Paid minutes come from attendance's paid figures** (normal plus approved overtime minutes), the clock payroll pays from. | Agreed 2026-12-10 (review §8) |
| DEC-33 | **Data problems never block pay or the close.** Unresolved review items stay uncredited and are reported. A scan that reaches Odoo after its period closed is credited in the first open period. A closed period is never recomputed. Waiting grant requests are management's own decisions, not data problems: they do block the close (DEC-31, §11.2). | Agreed 2026-12-10 (D10); grant requests 2026-12-18 |
| DEC-34 | **v1 scope:** capture, standards, time, grants, quality, runs and ramp-up, skill, the bonus, periods and the payroll read. Line engineering, targets and plateaus, real-time, valuation from IE's SAM, SAM dispute records and costing come later (§15). | Agreed 2026-12-10 (D12) |
| DEC-35 | **No maintenance link.** Line leaders raise maintenance requests themselves. | Agreed 2026-10-21 (TD-35) |
| DEC-36 | **Monthly periods, closed in order.** The close evaluates skill for the next period. Payroll reads only closed records. | Agreed 2026-10-22 (TD-48 checks and order, TD-49) |
| DEC-38 | **IE's master data keeps timeSSD's structure** (fit-gap FG-16 to FG-19, agreed 2026-10-20). The design review's summary had dropped it without a decision; it is restored:<br>• **Machine types** (timeSSD's Machine): code, name, purpose, complexity, and a skill-evaluated switch that defaults from the complexity. There are no machine classes or principles: the grade counts no machines (DEC-29).<br>• **Each family belongs to one machine type,** and its methods share it (FG-17). Families on different machines are different families, so a worker proven in more families has covered more machines.<br>• **Product types** (timeSSD's Product), one per style. Reports group by it; a line's first garment of a new product type is a reason for the IE to override a run's ramp (§8.2; until 2026-12-15 it defined class R3); plateaus will key on it when they come (§15).<br>• **Sections** (timeSSD's Group) belong to capture: each OB operation may name one, and a bundle prints one ticket per section (MES specification MES-22).<br>• **Deferred,** with line engineering: section stages and the default precedence built from them (FG-20). | Agreed 2026-12-12; product type no longer defines R3 2026-12-15 (DEC-13); what a family groups written into §3.1 from fit-gap FG-17 2026-12-16 |
| DEC-39 | **IE has no bonus eligibility flag.** The attendance-based eligibility of technical design v0.4 (TD-50) stays dropped: payroll reads attendance itself and decides who is paid a bonus (DEC-08). | Agreed 2026-12-12 |
| DEC-40 | **IE start date.** Each company using IE has a start date, the first day of a month, set when its IE parameters are created (§12).<br>• Periods run month by month from it, with no gaps (§11.1).<br>• Credits dated before it are outside IE.<br>• Runs starting within `[P 90]` days of it get no ramp (DEC-13). | Agreed 2026-12-15 |
| DEC-41 | **Booking credits, and late credits.**<br>• **Booking:** a credit is booked when it reaches Odoo, on its credit date. When that date falls in a closed period, it is booked on the first day of the first open period (DEC-33). While its booking period is open, the booking follows changes to its credit date.<br>• **A late credit** counts in the period it is booked in. It keeps the SAM version in force on its credit date (§3.3), and the ramp of its run on that date, if any. It never adds a production day to a run (§8.1).<br>• **Changes:** a credit booked in a closed period cannot be moved, removed or re-dated. A late credit is booked in the open period, so it can be (§4.5).<br>• **SAM versions** cannot be dated in a closed period (§3.4). | Agreed 2026-12-15 |
| DEC-42 | **Defects are attributions on QC's inspections** (§6.1, §6.2).<br>• **Entry:** QC records defects in its QMS inspections; from a failed inspection line it attributes pieces to bundle operations (bundle by coupon, operation, quantity, responsibility). Attribution is optional. One place of entry; IE only reads.<br>• **Counting:** attributions of inspections with a final result (success or failed), booked on the day the result became final. Locked once the inspection is confirmed; corrected by resetting it, which is refused when the attributions are booked in a closed period.<br>• **The worker is derived:** the current holder of the bundle operation's credit, recomputed while the period is open and frozen at the close. A moved credit takes its defects with it (amends §6.2 "as at entry").<br>• **Limits:** a line's attributions ≤ its failed quantity; a bundle operation's ≤ the bundle quantity. | Agreed 2026-12-18 (Peter); replaces IE's own defect records |
| DEC-43 | **Every attributed defect ends in an outcome** (§6.7): its pieces are repaired, or closed without repair with QC's usage decision (accept, scrap, return to supplier, downgrade to seconds). A decision changes no IE figure and moves no stock. | Agreed 2026-12-21 (Peter) |
| DEC-44 | **Quality analysis is QC's; IE keeps the worker's figures** (§6.6). Defects by code, checkpoint, severity and line, DHU and the Pareto are QMS's quality report, which takes each order's line from its bundles. Defects by operation are QC's, from the attributions, without workers. IE keeps what pay and skill read: deductions, repair credits, and the defect rate per worker and family, shown with skill. IE has no line defect rate of its own. | Agreed 2026-12-22 (Peter) |
| DEC-45 | **Repairs are scanned like production** (§4.2, §6.5). A defect that names its operation, on a confirmed inspection, with pieces open, is cleared for repair. The worker scans the *Repair* card, then the bundle's coupon: a repair credit for the open pieces, timed by its scans like any bundle, counting once QC passes it. No repair SAM: the operation's SAM; shadow mode measures repair time against it (OPEN-17). | Agreed 2026-12-22 (Peter); replaces repairs recorded on a form (2026-12-21) |
| DEC-46 | **Attendance stays the clock; days whose output exceeds their paid minutes are shown before the close** (§5.1, §11.2).<br>• **Considered:** working minutes derived from the day's first and last scan. Not adopted: the worker controls when they scan, while a late arrival, an early departure or a missing attendance record already costs them more pay than a bonus could return.<br>• **What remains** is an attendance record to correct: IE lists the days, figures follow the corrected attendance while the period is open, and nothing is blocked. | Agreed 2026-12-23 (Peter); confirms DEC-02 and DEC-32 |
| DEC-37 | **Bundle time and idle time are analytics.** Idle time per worker-day = paid − granted − bundle minutes. It is reported per worker, line and day, and is the evidence leaders use when granting off-standard time. Neither enters pay. | Agreed 2026-12-11 |

### 0.2 Decisions of v0.6 no longer in force

| ID | Was | Now |
|----|-----|-----|
| DEC-06 | Skill rewarded through a tier multiplier on the incentive, plus metrics for a special allowance | Superseded by DEC-29 and DEC-30 (2026-12-10) |
| DEC-17 | One off-standard bucket with three channels (pause, leader entry, repair), each approved, with no overlaps | Superseded by DEC-31 (2026-10-21, 2026-12-10) |
| DEC-18 | Attendance as master clock with pausing at breaks, a nightly pause job, server timestamps and a blocking exception list | Superseded by DEC-26, DEC-27, DEC-32 and DEC-33 |
| DEC-20 | Real-time v1 scope RT-1 to RT-7 | Deferred (DEC-34) |
| DEC-22 | Level O, purely data-based | Withdrawn (DEC-29) |
| DEC-23 | PF_cap cumulative, no reset, per grade | Superseded by DEC-07 as simplified (one cap) |
| DEC-24 | Product type on the product category, for plateaus | Deferred with plateaus (DEC-34) |

---

## 1. Purpose and principles

### 1.1 Outputs
IE produces two things per worker per month:

| Output | Meaning | Used by |
|--------|---------|---------|
| **Efficiency bonus suggestion** | Excess minutes: output above a threshold, in standard minutes | Payroll, which decides what it pays (DEC-08) |
| **Skill certification** | The worker's grade, approved by the IE, and the families they have proven | Payroll (skill pay), production (allocation), HR (training) |

**By-products,** from the same data:
- worker and line efficiency;
- lost time by reason;
- defects by operation, worker and code;
- idle time per worker, line and day;
- pace against standard per family and operation.

### 1.2 What IE is not
- Not pay: payroll holds money (DEC-08).
- Not attendance: IE reads paid minutes (DEC-32).
- Not quality inspection: formal inspections stay in the QMS suite. IE reads the attributions QC adds to them (§6.1).
- Not planning, in v1 (DEC-34).

### 1.3 Design goals

| # | Goal |
|---|------|
| G1 | **Explainable:** a worker can follow their own figures on one page. |
| G2 | **Fair:** no penalty for causes outside the worker's control. |
| G3 | **Robust:** missing, late or wrong data makes a figure less accurate. It never blocks pay or the close. |
| G4 | **Light on the floor:** workers scan a bundle when they start it, and again when they finish it if they can; nothing else is asked of them. |
| G5 | **Manual path:** every automatic step can also be done by hand. |
| G6 | **IE suggests, payroll decides.** |
| G7 | **Calibrate before pay:** a shadow period comes first. |

---

## 2. Definitions

| Term | Definition |
|------|------------|
| **Library method** | IE's standard operation, shaped like a timeSSD method: code, name, family (and through it the machine type), and dated SAM versions. Its code is the *library operation code*. |
| **Operation family** | A style-independent class of methods on one machine type whose skill carries over: a worker who does one of them to standard does the others to standard. For example "Collar setting" on a single-needle lockstitch. It has a grade (A/B/C) and a *skill-evaluated* flag. Every method belongs to one family (§3.1). |
| **Machine type** | A kind of machine or work station, shaped like a timeSSD machine: code, name, purpose and complexity (automatic, semi-automatic, mechanic, manual). |
| **Product type** | A kind of garment, shaped like a timeSSD product (shirt, trouser …). Each style has one. |
| **Section** | A stage of sewing on one component of the garment, or on the joined garment, shaped like a timeSSD group. OB operations name their section, and each section prints as one ticket of a bundle (MES specification MES-22). |
| **SAM** | Standard allowed minutes per piece of a method, from the version in force on a date. |
| **OB (operation bulletin)** | A style's list of operations, each pointing to a library method. Garment SAM = Σ SAM of its operations. |
| **Style** | A garment model with its OB and its product type. Colour and size variants share their style's OB. |
| **MO** | The production order for one product variant (per order, or per cut lot), used for stock and valuation. |
| **Line** | A sewing line. |
| **Bundle** | A physical group of cut pieces of one MO and one shade, with a quantity and a line fixed when it is generated, and a ticket. |
| **Coupon** | One code on a bundle's ticket per OB operation. It identifies bundle × operation. |
| **Terminal** | A scanning station, used by one person or shared by several; it works the same way either way. |
| **Scan** | A worker's record of one coupon, with the terminal's time. |
| **Start scan, finish scan** | The first scan of a coupon is its start. The same worker scanning it again is its finish (§4.2). |
| **Credit** | One bundle operation credited to one worker: the bundle quantity × the SAM, on a date. A *production credit* comes from a start scan or is set by hand; a *repair credit* comes from a repair scan of a defect cleared for repair, or is set by hand, and counts once QC passes it (§6.5). |
| **Credit date, booking date** | A production credit's *credit date* is the local date of its start scan, or the day it was set by hand: the day the work was done. Its *booking date* is the day its figures count on: the credit date, or the first day of the first open period for a late credit (§4.3, DEC-41). |
| **Bundle time** | The minutes a worker spent on a credited bundle operation: from its start scan to its finish, or to the worker's next start when there is no finish; less calendar breaks; capped (§9.2). |
| **Idle time** | Paid minutes not covered by grants or bundle time (§7.3). |
| **Review list** | Scans and bundle operations that need a supervisor's decision (§4.4). |
| **Paid minutes (A)** | The worker's paid time on a day: normal plus approved overtime minutes, from attendance (§5.1). |
| **Off-standard minutes (OS)** | Minutes of approved grants, for time the worker could not spend on SAM work (§5.2). |
| **Net available minutes (NAM)** | max(0, A − OS) for a day. |
| **Gross earned minutes (EM_g)** | Σ quantity × SAM of the worker's credits. |
| **Defect deduction (DD)** | Σ defective quantity × SAM × k_def, attributed to the worker (§6.3). |
| **Net earned minutes (EM_n)** | EM_g − DD. |
| **Leeway (LW)** | The learner leeway in minutes (§10.1). |
| **Incentive minutes (IM)** | EM_n + LW. |
| **Threshold minutes (TM)** | Σ over days of θ_day × NAM (§10.2). |
| **Excess minutes (X)** | max(0, IM − TM) over the period: the bonus suggestion. |
| **Family efficiency** | A family's net earned minutes ÷ the share of net available minutes that bundle time gives it (§9.2). |
| **Pace** | Earned minutes ÷ bundle minutes: a diagnostic, never used for pay or skill (§7.3). |
| **Proven family** | A skill-evaluated family whose latest evaluation met the criteria (§9.4). It is data, not a decision. |
| **Grade** | One grade per worker, G1 to G4. The profile's grade follows from the proven families (§9.5); the approved grade, which pay reads, is the IE's decision (§9.6). |
| **Production run** | One style on one line, from its first production day (§8.1). |
| **Ramp class, ramp curve** | The ramp class is the style's difficulty, R1 to R3, set by the IE. A run's curve comes from that class and the line's familiarity with the style; R0 means no ramp (§8.2). The curve r(d) is the share of the normal threshold on production day d of a run (§8.3). |
| **Period** | A calendar month from the company's IE start date: open or closed, in shadow or live mode (§11). |
| **Worker-day** | One worker's figures for one date (§7.1). |

---

## 3. Standards

### 3.1 Master data
- **Machine types, families, methods and product types** are IE's own master data, entered by the IE (DEC-09, DEC-38). Their shape follows timeSSD's, so codes and values line up and a file can be loaded with standard import tools. Nothing in IE reads timeSSD or derives a value from it.
- **A machine type** has a code, name, purpose, complexity and a skill-evaluated switch, which defaults from the complexity (yes for mechanic and manual, no for automatic and semi-automatic) and stays editable.
- **A family** has a code, a name, one machine type, a grade (§3.5) and a skill-evaluated flag that follows its machine type (DEC-12).
- **What a family groups:** the methods on one machine type whose skill carries over. A worker who does one of them to standard does the others to standard after a day or two of practice. A family is style-independent: it serves every style that uses its methods. Skill is measured, proven and given leeway per family, and the grade counts families (§9, §10.1), so the family list decides what IE's skill certificate says.
  - **Not by difficulty.** Difficulty and criticality are the family's grade (§3.5). Methods of different difficulty that use the same skill stay in one family, which carries one grade.
  - **One machine type.** The same kind of work on another machine type is another family (DEC-38): *Seam join* on a lockstitch and on an overlock are two families.
  - **A short list:** a few dozen families for the plant, not one per method. A worker must reach the minimum volume in a family within the window to be evaluated (§9.3), the leeway runs per family (§10.1) and the grade counts families (§9.5). Families as fine as methods would rarely be evaluated and would inflate grades.
  - **Not timeSSD's sections,** which mix hard, easy and automatic work in one group.
  - *Examples* (fixture F1 of the acceptance cases): shoulder join and side seam are *Seam join*; sleeve hem and bottom hem are *Hemming*; placket, collar and sleeve setting are three families.
- **A method** has a code, name, family and SAM versions; optionally TST and allowance, for reference. Its machine type is its family's.
- **A product type** has a code and name. Each style names its product type.
- **Sections** are capture's master data (MES specification MES-22): each OB operation may name one. They are aligned with timeSSD's groups by code; QMS object parts, which say where a defect is, are a separate list aligned with timeSSD's parts by code.

### 3.2 The OB
Each operation of a style's OB points to one library method. A style's garment SAM on a date = Σ the SAM of its operations on that date.

### 3.3 SAM versions
- **Each method's SAM is versioned** with an effective date.
- **A credit uses the version in force on its credit date,** the day the work was done, also when it is booked in a later period (DEC-41).
- **A new or corrected version** re-rates the credits of open periods only. Closed periods never change (DEC-33).

### 3.4 Amendments
A SAM may be amended only for:
1. **a method or specification change** (new attachment, construction, buyer requirement), effective from the change date;
2. **a proven standard error,** shown by the IE's verification, effective from the first day of the current period `[P]`.

"The target cannot be reached" is not a reason in itself. No version may be dated in a closed period (DEC-41). Each version records its reason and a note. Formal dispute records come later (§15). Verification is IE practice outside the system: check the method first, and prefer a timeSSD re-analysis of the observed method.

### 3.5 Grades and the skill-evaluated flag
The IE grades each **family** once, using four questions:

| Factor | Question |
|--------|----------|
| Critical | Does a defect here make the garment unsellable or cause a buyer rejection? |
| Visibility | Is the seam on the face of the garment? |
| Precision and handling | Curves, matching, ease, several plies, difficult fabric? |
| Machine | Manual skill machine, or automatic / programmable? |

Guideline `[P]`:
- **A** = critical **and** (high precision **or** visible).
- **C** = not critical, hidden and low precision.
- **B** = everything else.

The *Machine* factor reads the family's machine type. Families on automatic or programmable machines are graded C and are **not skill-evaluated** (DEC-12). The IE confirms each grade and reviews it when the family's method changes.

---

## 4. Capture

This section states what IE needs from capture. How terminals work, what they show and how they sync is in the MES specification.

### 4.1 Bundles
- **Generation.** When an MO's cut panels are bundled, its bundles are generated, each with a quantity, a shade and a line. Each gets a ticket with one coupon per OB operation (DEC-25).
- **Quantity.** A bundle's quantity is fixed when it is generated. The credited quantity of any of its operations is that quantity (DEC-04).
- **Cancelled bundles.** A cancelled bundle earns nothing more: scans of its coupons go to the review list. Credits earned before the cancellation stay, since the work was done (MES specification §4.1, 2026-12-14).

### 4.2 Scanning
- **Identity.** A badge identifies the worker until another badge, the terminal's idle time without a scan, or the day change. Where several people share a terminal, each badges before their coupons (MES specification MES-04, MES-11).
- **Start scan, required.** The worker scans an operation's coupon when they start it. At a station that does several operations, they scan each coupon. The first scan of a coupon credits that worker and starts its bundle time (DEC-26).
- **Finish scan, encouraged.** When the bundle is done, the worker scans the same coupon again. That ends its bundle time.
  - It is never required. Without it, the bundle's time runs to the worker's next start scan, within the cap of §9.2.
  - It matters most before a wait: a finish makes the wait visible as idle time (§7.3), which is the evidence for an off-standard grant.
  - Forgetting it costs nothing in pay.
- **Repeats.** A scan of the same coupon within `[P 30 s]` of the start is ignored as an accidental double scan. A scan of a coupon the worker has already finished is ignored: there is no resume.
- **A stop in the middle of a bundle** (breakdown, material) needs no scan. The leader requests a grant for the time (§5.2).
- **Undo.** The last scan made on a terminal can be undone there within `[P 60 s]`, for a wrong coupon (MES specification, MES-12).
- **Repair scan** (DEC-45). To repair defective pieces, the worker scans the *Repair* card, then the coupon of the operation to redo. It starts a repair credit for the pieces cleared for repair (§6.5). The same coupon scanned again finishes it, as for any bundle.
- **Workers do nothing else.** There is no pause, and nothing to do at breaks or shift end.

### 4.3 Rules applied when a scan reaches IE
Scans can arrive hours after they were made (DEC-27). Each is judged when it arrives:

| Situation | Result |
|-----------|--------|
| First scan of the coupon | **Start:** credit to the worker, dated by the scan's local date |
| The same worker scans it again, after the repeat window | **Finish** (§4.2); later scans of it by that worker are ignored |
| Another worker's scan of it, with an earlier time, is already credited | This scan goes to the **review list** |
| This scan is earlier than the credited one from another worker | The credit moves to this scan's worker; the later scan goes to the review list |
| Unknown badge or coupon, cancelled bundle | **Review list** |
| Undo of a scan (MES-12) | The scan is dropped, with its credit or finish |
| Repair scan, the coupon's operation with pieces cleared for repair | **Repair start:** a repair credit to the worker for those pieces, dated by the scan's local date, waiting for QC's result (§6.5) |
| Repair scan with nothing cleared for repair, or pieces another worker's earlier repair scan already took | **Review list** |

- **Order.** A worker's scans are taken in the order of their scan times, whatever order they arrive in.
- **Device time.** A scan's time is the terminal's clock, which is kept in step with Odoo whenever the terminal is online (FLAG-TECH-16).
- **Booking.** A credit is booked on its credit date when it reaches Odoo. While its booking period is open, the booking follows any change to its credit date (DEC-41).
- **Late scans.** A credit whose credit date falls in a closed period is booked on the first day of the first open period, and counts in that period's figures (DEC-33). It keeps the SAM of its credit date (§3.3) and never adds a production day to a run (§8.1).
- **Before the start.** Credits dated before the company's IE start date are outside IE (DEC-40).

### 4.4 The review list
**It holds:**
- scans that conflict with another worker's credit;
- scans with an unknown badge or coupon, of a cancelled bundle, or with an unverified terminal clock (MES specification §5.5);
- **unscanned operations:** once a bundle's last OB operation is credited, or its MO is done, each of its operations with no credit.

**What supervisors can do,** in Odoo:
- move a credit to another worker;
- credit an operation by hand;
- dismiss an item.

**The close does not wait for it** (DEC-33). At close, unresolved items are reported, and nothing is credited for them.

### 4.5 Credits set or moved by hand
- **Recorded.** A credit set or moved by a supervisor records who did it and when.
- **A credit set by hand** is dated the day it is entered and has no bundle time.
- **Moving a credit** to another worker keeps its date. Its scan times are the first worker's, so it has no bundle time (§9.2). Its defects move with it (§6.2).
- **Moving or removing a credit is refused** when it is booked in a closed period. A late credit (§4.3) is booked in the open period, so it can still be moved or removed (DEC-41).

---

## 5. Time

### 5.1 Paid minutes (A)
- **For a worker-day:** A = normal minutes + approved overtime minutes, as attendance computes them for pay (DEC-32).
- **Leave days:** A = 0.
- **Paid breaks the worker did not spend at work** (statutory breaks for women taken at the start or end of the shift) are not in A. Payroll pays them separately.
- **Provisional days:** until attendance for a day is complete, its A is provisional, using the working calendar's expected minutes.
  - Each period records the date up to which attendance is complete.
  - A period closes only once that date has reached the period's last day (§11.2).
- **Output above paid time** (DEC-46). A day whose attendance is missing or too short, or whose overtime was not approved, has output with too little time against it, or none, which raises the excess. Once attendance is complete for the day, IE lists every worker-day whose production of that day earned more minutes than were paid, with the difference. Late credits and repairs do not count, since both may be booked on a day the worker was away. No figure changes: attendance is corrected, overtime approved or the credit moved while the period is open.

### 5.2 Off-standard grants (DEC-31)
**A grant records** worker, date, code, minutes and note; who requested it; and who approved or refused it, and when.

**Request and approval** (2026-12-18):
- **Requested by a line leader,** after the fact, once the stop's length is known. The requester can change or withdraw a request while it waits.
- **Approved or refused by a grant approver:** production management, who sees stops across lines and decides what they are worth. A refusal gives a reason. An approver's own entry can be approved at once.
- **Only approved grants count.** A waiting or refused request has no effect on any figure.
- **Approved grants are locked.** Nobody changes or deletes one. An approver can send it back to *requested* while its period is open; that is recorded.
- **Several workers at once.** A line-wide event (meeting, outage) is one request that creates a grant per worker. Approvers approve them together or one by one.
- **They add up.** Approved grants for the same worker and day all count, whatever their codes.
- **Open periods only.** A grant dated in a closed period cannot be requested, approved or changed.
- **The close waits** until no request dated in the period is waiting (§11.2).

**Controls at approval** (2026-12-18), instead of limits by role:
- **Paid minutes.** A day's approved grants may not exceed the worker's paid minutes that day (§5.1): the final minutes when attendance is complete through the date, otherwise the calendar's expected minutes.
  - Attendance completed later can still lower paid minutes below the day's grants. NAM then stops at 0 (§5.3), and the day is listed for the approver to correct while the period is open.
- **A cap per code.** Each code may carry a maximum of minutes per worker-day, set by the IE. A code without one has no cap.
  - The cap states policy: a worker waiting longer than OS-03's cap is to be given other work, not left waiting.
  - Long outages, off-site work, organised training and samples normally have no cap.

**Evidence.** Idle time (§7.3) shows where workers were paid but neither on a bundle nor granted. Leaders use it to see waiting and stops worth requesting. A grant is still management's decision; idle time never becomes off-standard by itself.

**Audit.** A monthly report shows approved grants by code, requester, approver and line, as a share of paid minutes, and refused requests by requester.

**Codes,** kept by the IE, each with its optional cap. No caps are set at the start. Starting list:

| Code | Reason |
|------|--------|
| OS-01 | Machine breakdown / mechanic wait |
| OS-02 | Material wait |
| OS-03 | Waiting for work |
| OS-04 | Power or utility outage |
| OS-06 | Company meeting / organised training |
| OS-07 | Non-standard assignment (samples, special tasks with no SAM) |
| OS-08 | Other approved |
| OS-09 | Style changeover setup |
| OS-10 | Off-site work |

- **OS-05** (repair) is retired: repairs earn credit (DEC-05). The numbers are kept for continuity.
- **A statutory break taken mid-shift** is granted under OS-08, or under a code the IE adds for it.

### 5.3 Net available minutes
NAM = max(0, A − OS), per worker-day.

---

## 6. Quality

### 6.1 Defects and their attributions (DEC-42)
**QC records defects in its inspections** (the QMS suite). A failed inspection line holds the defect code, from the QMS defect catalog, and the failed quantity.

**From a failed line, QC attributes pieces** to bundle operations. Each attribution has:
- the bundle, found by scanning its coupon (or chosen from the inspection's bundles);
- the operation, from the coupon;
- the quantity;
- the responsibility: operator, material, cutting, machine or unknown.

The inspection itself holds the detection point (inline, end of line or final audit), the inspector and the date.

- **Attribution is optional.** A defect that cannot be traced to a bundle, such as a final-audit find, has none. It stays in QMS's quality reports and enters no IE figure.
- **Attributions follow their inspection.**
  - They can be changed until the inspection is confirmed; then they are locked.
  - They are corrected by resetting the inspection to draft and confirming it again. While one of them has a repair, the inspection cannot be reset or cancelled: the repair is deleted first (§6.5).
- **Only final results count.** An inspection counts once its result is final (quality success or quality failed); one waiting for supervisor approval counts nothing yet.
- **One place of entry.** Attributions are entered in the inspection. A central list shows them all, for viewing and reporting.

### 6.2 Attribution
- **Responsibility *operator*, with an operation that has a credit:** the defect is attributed to the worker who **currently** holds the credit (DEC-42, amended 2026-12-18).
  - A credit moved by a supervisor takes its defects with it, since the move corrects who did the work.
  - QC's corrections to an attribution re-point it.
  - The figures follow while the period is open; the close freezes them.
- **Otherwise** it is attributed to the line, with no worker deduction: other responsibilities, and operations that nobody holds a credit for.

### 6.3 Deduction
```
DD = attributed quantity × SAM of the credit × k_def        k_def [P 1.0]
```
- **When:** booked on the day the inspection was completed, its result final (the detection date). A defect found after its production period closed reduces the open period.
- **Closed periods:** resetting or cancelling an inspection whose attributions are booked in a closed period is refused, as moving a credit booked there is (§4.5).
- **Which families:** all of them, skill-evaluated or not.

### 6.4 Limits
- **Per inspection line:** its attributions may not exceed its failed quantity.
- **Per bundle operation:** the attributed quantity may not exceed the bundle quantity in total (FLAG-TECH-21).

An attribution that would exceed either limit is rejected with an error, and nothing of it is booked.

### 6.5 Repair (DEC-45)
**A repair is a credit,** scanned and timed like production, which counts once QC passes it.
- **Cleared for repair:** a defect of a confirmed inspection that names its operation, whatever the responsibility, with pieces open (neither repaired, under repair nor closed, §6.7). QC therefore names the operation on every defect whose repair means redoing one. A defect without an operation cannot be repaired here, and nobody is credited.
- **The scan:** the worker scans the *Repair* card, then the bundle's coupon for that operation (§4.2). The repair credit goes to that worker, for all the operation's pieces cleared for repair; nobody types a quantity. It is dated by the scan's local date, and its start and finish scans give it bundle time like any bundle (§9.2).
- **The repairer** is whoever scans: the worker who made the defect or someone else. A supervisor can set a repair credit by hand, like a production credit, with no bundle time.
- **The result is set by QC** after re-inspection, without waiting for the inspection's approval: *pass*, *fail*, or *partly passed*, where the pieces that pass count and the rest fail.
- **When it counts:** on the day QC sets the result, or the day the inspection's result became final when that is later. A repair therefore never counts before its defect.
- **Pass:** the repair credit counts: quantity × the operation's SAM. There is no separate repair SAM.
- **Fail:** the credit counts nothing. The failure is a repairer diagnostic, and the pieces are open for another repair.
- **Correcting a result:** QC returns it to pending while the period it counts in is open. In a closed period it stands.
- **The same defect found again on a repaired piece** means the repair failed: QC corrects its result, and does not attribute the piece again. A defect that was overlooked before is a new finding, attributed as any other.
- **Own defects:** repairing your own defect nets to zero earned minutes, and the time it takes lowers your efficiency. Repair is corrective; the worker who made the defect is expected to repair it.
- **No off-standard time:** repair takes none.
- **Repair time against the SAM** is measured in shadow mode, now that repairs are timed (OPEN-17).

### 6.6 Quality figures
**IE keeps the worker's figures** (DEC-44):
- **Defect rate** per worker and family = attributed defective quantity ÷ credited pieces. Credited pieces are those of production credits: repaired pieces are not counted, so repairing does not lower the rate. It is a skill criterion (§9.3) and is shown with skill.
- **Failed repairs by repairer.**

**Quality analysis is QC's,** in QMS:
- **Defects by code, checkpoint, severity and line,** DHU and the defect Pareto: QMS's quality report. The line of an inspected order is the line its bundles were sewn on.
- **Defects by operation:** from the attributions, without workers, beside QC's defect follow-up (§6.7).
- **A line's quality** is judged there, not by an IE rate: one figure per line, not two.

### 6.7 The outcome of a defect (DEC-43)
**Every attributed defect stays listed with its status,** once its inspection is confirmed:

| Status | Meaning |
|--------|---------|
| Open | Some pieces have neither a repair nor a decision |
| Under repair | The remaining pieces have a repair waiting for QC's result |
| Repaired | All pieces passed |
| Closed | The pieces not repaired have a usage decision |

- **The usage decision** is QC's: accept, scrap, return to supplier or downgrade to seconds. It covers all the defect's pieces that were not repaired.
- **It changes no IE figure.** The deduction stays, also when the piece is accepted as it is: the operation was not done right the first time. A defect recorded by mistake is corrected on the inspection (§6.1).
- **It moves no stock.** Scrap and downgrades are booked in inventory.
- **It can be changed or removed** at any time, since no figure depends on it.
- **Serious or repeated problems** are raised as nonconformities in QMS, whose decisions use the same list.
- **Failed lines without an attribution** are not followed here (§6.1).

---

## 7. Daily figures and metrics

### 7.1 Worker-days
IE keeps a worker-day for every date on which a worker in scope (DEC-14) has paid minutes, a credit, an approved grant or a deduction. Each holds:
- A, OS by code, and NAM;
- EM_g: the production and repair credits dated that day;
- DD: the deductions detected that day; and EM_n;
- per family: EM_g, credited pieces, DD, defective quantity, bundle minutes, and the family's share of NAM (§9.2);
- bundle minutes and idle minutes (§7.3);
- the day's line (§7.2), and whether its figures are provisional (§5.1).

### 7.2 The line of a worker-day
- **The day's line** is the line where the worker earned the most EM_g that day; a credit's line is its bundle's line.
- **On a day without credits,** it is the line of the worker's nearest credit in the period, the earlier one first.
- **Line figures add whole worker-days.**

### 7.3 Metrics

| # | Metric | Formula |
|---|--------|---------|
| M1 | Efficiency | EM_n ÷ NAM |
| M2 | Incentive efficiency | IM ÷ NAM (monthly only) |
| M3 | Overall efficiency | EM_g ÷ A |
| M4 | Line efficiency | Σ EM_g ÷ Σ NAM over the line's worker-days |
| M5 | Off-standard ratio | OS ÷ A, by code |
| M6 | Pace | EM_g ÷ bundle minutes, by family or operation (production credits with bundle time) |
| M7 | Coverage | Bundle minutes ÷ NAM |
| M8 | Idle ratio | Idle minutes ÷ A, where idle minutes = max(0, A − OS − bundle minutes) per worker-day |

- **Ratios of sums.** Days, lines and periods combine by adding the parts and then dividing, never by averaging ratios.
- **A zero denominator** leaves the ratio empty.
- **At line level,** M3 = M4 × (1 − M5) exactly, except on a day whose grants exceed its paid minutes.
- **M6 to M8 are diagnostics** (DEC-37). They depend on scanning discipline and never enter pay or skill.
  - Pace compares actual work with the standard, to check SAMs and methods.
  - Coverage shows scanning discipline.
  - Idle time is the evidence for grants and for balancing lines.
- **Finish scans make them accurate.** Without finish scans, waiting shows up inside bundle time, up to the cap, rather than as idle time.
- **Bundle minutes count on the credit's date** (the start scan's date). A day's bundle minutes can therefore exceed its NAM when bundles run into the next day; idle time is then 0.

---

## 8. Production runs and ramp-up

### 8.1 Runs
- **A production run** is one style on one line.
- **It starts** on the first day the line has a production credit for that style.
- **It continues** while the line goes no more than `[P 2]` of its production days without that style.
- **Ramp days** are numbered in production days of the run: day 1 is its first day.
- **Not new runs:** colour and size variants, new SAM versions and new versions of the style's OB.
- **Days of work.** Runs follow the days the work was done: credit dates, not booking dates. A late credit (§4.3) never adds a production day or starts a run. It takes the ramp of its line and style's run on its credit date when that day was one of the run's production days, and has no ramp otherwise (DEC-41).

### 8.2 Ramp class: difficulty and familiarity
A run's curve combines two separate things (DEC-13):
- **Difficulty,** on the style: the ramp class R1 to R3 the IE sets (§8.3). A style without one takes the default class `[P R1]`.
- **Familiarity,** from the line's runs: measured from the line's last production day of the style to the new run's first day.

| The line last made the style | Curve |
|------------------------------|-------|
| Within the repeat window `[P 90]` days | None (R0) |
| Within the return window `[P 365]` days | The style's class, lowered by one for each earlier run of the style on this line whose last production day falls within the return window: R3 → R2 → R1 → none |
| Longer ago, or never | The style's class |

*Example, an R3 style on one line:*

| The line's earlier production of the style | The new run |
|---------------------------------------------|-------------|
| None | R3 |
| One run, ending 6 months before | R2 |
| Two runs in the last year, the latest ending 4 months before | R1 |
| Three runs in the last year, the latest ending 4 months before | None (R0) |
| A run ending 60 days before | None (R0) |
| Runs, all ending more than a year before | R3 |

- **The start.** Runs that start within the repeat window `[P 90]` days of the company's IE start date get no ramp, since the line's earlier production is unknown (DEC-40). The IE overrides runs of styles that are new to the line.
- **Override.** The IE may set any curve on one run, none included, with a reason. The change is recorded with who made it and when. A line's first garment of a new product type (§3.1) is a typical reason.
- **R0 is never set on a style.** It is what familiarity, the start rule or an override gives.
- **Reporting.** Class mix and overrides are reported per line and month. Each run is labelled *new* (the line's first in the return window), *return*, *repeat* or *start*, so the IE can judge returns separately.

### 8.3 Ramp curves `[P]`
The curve gives r(d), the share of the normal threshold on run day d. After the curve's last day, r = 1.

| Class | Meaning | r(d), starting values |
|-------|---------|-----------------------|
| R0 | No ramp: a recent repeat, a familiar return, a run in the start window, or an override. Never set on a style | no ramp |
| R1 | Easy for this factory: construction the plant handles routinely | 0.75 → 0.90 |
| R2 | New construction | 0.500 → 0.6875 → 0.875 |
| R3 | Hard construction or difficult fabric | 0.40 → 0.55 → 0.70 → 0.85 → 0.95 |

- **Which curves a run uses:** those in force on its first day (DEC-21a).
- **A report** shows each finished run's observed line efficiency by day against its curve. The IE adjusts the curves by dating new parameter versions; nothing is fitted automatically.

### 8.4 Daily threshold factor
```
θ_day = max( θ_floor ,  θ × [ Σ_k s_k × r_k  +  (1 − Σ_k s_k) ] )
```
- **k** runs over the runs in ramp-up that the worker earned in that day. **s_k** is the share of the day's EM_g earned in run k. **r_k** is that run's r for the day.
- **Repair credits** count at r = 1.
- **Late credits** count at the r of their run on their credit date, or at r = 1 without one (§8.1).
- **A day without EM_g** has θ_day = θ.
- **The ramp allowance** of a day is (θ − θ_day) × NAM: the threshold minutes the ramp gave away. Reported per run, line and style, it shows what a changeover costs and helps tune the curves. It enters no pay figure.
- **θ** `[P 0.70]` must be reachable by a typical worker on an established style, in families they have proven. **θ_floor** `[P 0.30]`.

*Examples (θ = 0.70):*

| Day | θ_day |
|-----|-------|
| A full day on an R2 run, days 1 / 2 / 3 / 4 | 35.0% / 48.1% / 61.3% / 70.0% |
| Half the day's EM_g on an R2 run on day 1, the rest established | 52.5% |
| A full day on an R3 run, day 1: 0.70 × 0.40 = 28.0%, raised to the floor | 30.0% |
| 30% on an R2 run (day 1), 20% on an R1 run (day 2), 50% established | 58.1% |

---

## 9. Skill

### 9.1 Scope
Skill applies to skill-evaluated families only (DEC-12). At each period close the worker's families are evaluated and the grade from the profile is compared with the approved grade (§9.4–9.6). The IE decides the grade (DEC-29).

### 9.2 Bundle time and family efficiency
**Bundle time** of a production credit with a start scan:
- **Runs** from its start scan to the first of:
  - the worker's finish scan of that coupon;
  - the worker's next start scan of another coupon.
- **Bundle minutes** are those elapsed minutes, less any break in the worker's working calendar that falls inside them (lunch, for example), capped at `[P 3]` × the credit's standard minutes (quantity × SAM).
- **Combined operations.** Start scans of different coupons of the same bundle by one worker within `[P 2 min]` of each other form one group.
  - The group's time runs from its first start to the worker's finish of any of its coupons, or to their next start outside the group.
  - The cap applies to the group's total standard minutes.
  - The group's minutes are split between its credits in proportion to their standard minutes.
- **Repair credits** have bundle time from their own scans, like production credits (DEC-45).
- **No bundle time:** credits set by hand, repair credits included, and credits a supervisor moved to another worker, whose start scan was made by someone else (2026-12-18).
- **Bundle minutes count on the credit's date.**

**Family shares, per worker-day:**
```
share_f = bundle minutes in family f that day ÷ all bundle minutes that day
NAM_f   = NAM_day × share_f
```
- **All families count in the total,** not-skill-evaluated ones included, so they take their part of the time.
- **A day with credits but no bundle minutes** (only credits set by hand, for example) shares its NAM by the day's EM_g instead.
- **A day without credits** gives no family any time. A day without production says nothing about skill. It still counts for the bonus.

**Family efficiency** over a window:
```
efficiency_f = (Σ EM_g in f − Σ DD in f) ÷ Σ NAM_f
```

**Why it is robust:** available time comes from the attended clock, and scans only share it between families.
- On a day spent in one family, the share is 100% whatever the scans show.
- On a mixed day, late or missing scans move time from one family to another. They can never add or remove time.
- Idle time is shared across the day's families in proportion to their bundle time, so it lowers each of them a little rather than vanishing. Waiting that is not the worker's fault should be granted (§5.2). Idle time is the evidence for that.

*Example.* A day with NAM 435: collar setting 200 bundle minutes and 180 net earned; hemming 200 bundle minutes and 150 net earned.

| Scans | Collar NAM_f (min) | Collar efficiency | Hemming NAM_f (min) | Hemming efficiency |
|-------|--------------|-------------------|---------------|--------------------|
| As worked | 217.5 | 82.8% | 217.5 | 69.0% |
| 100 minutes of collar time left unscanned | 145.0 | 124.1% | 290.0 | 51.7% |

The total stays 435. Under-scanning one family raises it only at another family's expense, and never on a single-family day.

### 9.3 Evaluation
At the close of a period, for each worker and skill-evaluated family, over the window `[P 60 days]` ending on the period's last day:
- **volume** = EM_g in the family;
- **efficiency**, as in §9.2;
- **defect rate** = defective quantity attributed in the family ÷ pieces credited in the family (§6.6).

The family is **evaluated** only when:
- its volume is at least `[P 600]` minutes;
- Σ NAM_f > 0;
- the worker has credited production pieces in it in the window, so the defect rate can be judged. Repair credits add to the volume and efficiency but cannot make a family evaluated on their own (2026-12-22).

Otherwise its result is kept.

### 9.4 Family results (DEC-29)
**Families are data.** No one approves them:

| Situation at the close | Family result |
|------------------------|---------------|
| Evaluated, efficiency ≥ `[P 80%]` and defect rate ≤ `[P 1.5%]` | **Proven** |
| Evaluated, below either criterion | **Below** |
| Not evaluated (too little work in the window) | **Unchanged**: its last result stands, or *not yet* if it was never evaluated |

- **Not working in a family does not lower it.** A worker given other operations keeps what they have proven.
- **Performing below the criteria does,** and can lead to a downgrade proposal (§9.6), which a person decides.
- **Each family's results are kept** as the worker's skill history, for analysis and for the IE's decisions.

### 9.5 Grade `[P]`
The **profile's grade** counts the worker's proven skill-evaluated families:

| Grade | Proven families | Of which Grade A |
|-------|-----------------|------------------|
| G4 | ≥ 6 | ≥ 2 |
| G3 | ≥ 4 | ≥ 1 |
| G2 | ≥ 2 | |
| G1 | otherwise | |

### 9.6 Grade decisions
**The approved grade** is the one pay reads. It changes only by a decision of the IE:
- **Proposals.** At each close, when the profile's grade differs from the approved grade, an upgrade or a downgrade is proposed for the next period. It is proposed again at every close while it still differs, whatever was decided before: a worker who meets the criteria keeps being put forward, and a rejection has to be made again, with its reason, each time.
- **Approve or reject.** The IE approves a proposal, or rejects it with a reason.
- **By hand.** The IE may set a grade at any time, after a test for example, with a reason.
- **Which period.** A decision applies to the whole period it is made in, provided that period is open. A close never overwrites a decision made in the next period.
- **History.** Every proposal and decision is kept, with who decided, when and why.

### 9.7 In force and inactivity
- **One grade per period:** the approved grade at the period's close. Payroll sees one grade per worker per period.
- **History** of every period is kept.
- **Inactivity.** A worker with no credits at all, and no grade set by hand, for `[P 365]` days up to a period's last day becomes **inactive**: their family results start again at *not yet*, the history kept, and their approved grade returns to G1 without a decision. Back at work, they are graded like a new worker: by proposals as families are proven, or by hand after a test. A grade set by hand counts as activity, so that a worker graded before their first scans is not reset by the next close. A year keeps maternity leave, which lasts six months or more with other leave, from resetting a worker.

### 9.8 The start
Nobody is graded by hand at the start. At the first shadow period every worker is G1, and the leeway applies widely. Shadow mode gives the evaluations the time and data to propose grades. A new worker starts the same way; a grade by hand is available at any time.

---

## 10. The bonus

### 10.1 Learner leeway (DEC-07)
For each skill-evaluated family the worker has **not proven** by the period's first day (§9.4):
```
LW_f = (k_learn − 1) × min( EM_g in f this period ,  max(0, cap − EM_g in f before this period) )
LW   = Σ_f LW_f
```
- **k_learn** `[P 1.20]`; **cap** `[P 2,400]` earned minutes per family.
- **The cap counts** all the worker's EM_g in the family across all periods. It never resets.
- **Excluded:** families that are proven or not skill-evaluated.

### 10.2 Threshold
```
TM = Σ_days ( θ_day × NAM_day )
```

### 10.3 Incentive and excess
```
IM = EM_n + LW
X  = max(0, IM − TM)            over the period, never summed per day
```
*Example:* a two-day period with IM 250 and 450, NAM 480 each day and no ramp. TM = 672 and X = 28. Summing daily excesses would wrongly give 114.

### 10.4 What IE reports
- **X, without a skill multiplier** (DEC-30), with the figures behind it (§11.4).
- **Payroll decides** what X is worth, and how the grade enters pay.

### 10.5 Worked example: one worker, one month, no ramp days

| Item | Value |
|------|-------|
| Paid minutes A | 26 days × 480 = **12,480** |
| Grants OS | waiting 300 + breakdown 150 = **450** |
| NAM | **12,030** |
| Family X (proven), SAM 0.80 | 9,000 pieces → 7,200 |
| Family Y (not proven, no earlier EM_g), SAM 1.20 | 1,500 pieces → 1,800 |
| EM_g | **9,000** |
| Defects in family X | 50 pieces × 0.80 → DD = **40** |
| EM_n | **8,960** |
| LW = 0.20 × min(1,800, 2,400) | **360** |
| IM | **9,320** |
| M1 = EM_n ÷ NAM | **74.5%** |
| M2 = IM ÷ NAM | **77.5%** |
| M3 = EM_g ÷ A | **72.1%** |
| TM = 0.70 × 12,030 | **8,421** |
| X | **899** minutes, reported to payroll |

*Leeway carried across periods:* a worker who earned 2,000 minutes in a family last month while not proven, and earns 1,500 there this month, gets 0.20 × min(1,500, 400) = **80**.

---

## 11. Periods, close and payroll

### 11.1 Periods
- **A period** is a calendar month, open or closed.
- **Periods run month by month** from the company's IE start date, with no gaps (DEC-40). A date in a month up to the last closed one counts as closed.
- **Its mode,** shadow or live, comes from the dated mode parameter in force on its first day. Both modes compute everything the same way.

### 11.2 Close
A period can be closed when:
- its last day has passed;
- every earlier period is closed;
- attendance is complete through its last day (§5.1);
- no grant request dated in the period is waiting for approval (§5.2).

Open review items do not block it; they are listed (DEC-33). Nor do days whose output exceeds their paid minutes, which are counted on the period (§5.1, DEC-46). Neither do pending repairs, which are booked when QC sets their result (§6.5). The close then:
1. makes the period's worker-days and monthly records final;
2. evaluates the families (§9.3, §9.4), proposes grades for the next period (§9.6) and applies inactivity (§9.7);
3. locks the period.

### 11.3 After close
- **Nothing in a closed period changes.**
- **Later items are booked in the open period:** scans per §4.3, defects and repairs by their own dates (§6.3, §6.5).
- **There is no reopening.**

### 11.4 The monthly record
One per worker in scope per period:
- A, OS by code, NAM;
- EM_g, DD, EM_n, LW, IM, TM, X;
- M1, M2, M3;
- the approved grade in force in the period, the proven families, and any grade proposed for the next;
- the mode, and *payable*, which is true in live mode only.

Daily figures and the review items left unresolved stay available behind it.

### 11.5 Payroll
- **Payroll reads only closed monthly records.** IE refuses an open period.
- **The record contains no money.**
- **What payroll does with X and the grade** is payroll's design (DEC-08).

---

## 12. Parameters

Every `[P]` is a dated parameter (DEC-21). The values are the starting values for shadow mode.

| Parameter | Start value | Group | Read on |
|-----------|-------------|-------|---------|
| θ, θ_floor | 0.70, 0.30 | A | period's first day |
| k_def | 1.0 | A | detection date |
| k_learn, leeway cap | 1.20, 2,400 | A | period's first day |
| Efficiency criterion, defect-rate limit | 80%, 1.5% | B | period's first day |
| Minimum volume, window | 600 minutes, 60 days | B | period's first day |
| Inactivity | 365 days without credits or a grade by hand | B | period's first day |
| Grade rules | §9.5 | B | period's first day |
| Ramp curves R1–R3, default class | §8.3, R1 | B | run's first day |
| Run break, repeat window, return window | 2 production days, 90 days, 365 days | B | run's first day. The run break is read on the first day of the run a day would continue. The repeat window also sets the start window (§8.2) |
| Bundle-time cap, combined-scan gap | 3 × standard, 2 min | B | period's first day |
| Repeat-scan window | 30 s | C | An MES company setting, not a dated parameter (DEC-21, TD-62, agreed 2026-12-12) |
| Mode (shadow / live) | shadow | C | period's first day |
| Amendment effective date for standard errors | first day of the current period | C | — |

**Groups:**
- **A — pay policy,** owned by management;
- **B — calibrated from data,** owned by the IE;
- **C — operational,** owned by IE and production;
- **D — master data** (families, grades, flags, methods, SAM versions, off-standard codes, style ramp classes), owned by the IE.

---

## 13. Interfaces

| Direction | Partner | Data |
|-----------|---------|------|
| MES → IE | Capture | Scans: worker badge, coupon (bundle × operation), terminal time, terminal |
| MRP → IE | Manufacturing | MOs (variant, quantity), styles' OBs, lines, bundles generated from MOs |
| Attendance → IE | `hr_attendance_day` | Paid minutes per worker-day (normal + approved overtime); expected minutes for provisional days |
| QMS → IE | Quality | Defect codes from the catalog; attributions on QC inspections with a final result (§6.1) |
| IE → Payroll | Payroll | The closed monthly record (§11.4) |
| IE → Management | Reports | Efficiency, lost time, idle time, defects, pace, grant audit, class mix, review items, grade proposals |

**MES note, 2026-12-11:**
- Terminals write scans only, one way.
- They may read a small reference set from Odoo, refreshed whenever they are online, to confirm scans and catch obvious errors: the line's workers (badge → name) and its open bundles (coupon → style, operation, quantity).
- Capture never depends on that set.
- The MES specification holds this decision and the terminal design.

---

## 14. Calibration and shadow mode

### 14.1 Shadow mode
Everything is computed (capture, skill, leeway, ramp, excess), but nothing is payable. Shadow mode also:
- **builds skill history,** so live pay starts from grades earned on data;
- **produces the data** to calibrate groups A and B;
- **lets scanning discipline settle** before errors cost money;
- **shows management the projected bonus volume.**

What payroll pays during shadow mode is payroll's decision (OPEN-12).

### 14.2 What is tuned
- **Efficiency criterion, defect-rate limit, minimum volume and grade rules:** checked against the IE's and line leaders' knowledge of the workers.
- **Leeway factor and cap:** from workers' first production in new families, on established styles only (ramp days excluded).
- **Ramp curves:** from the observed curves of runs, using only production in families the worker has proven.
- **θ:** checked for reachability by a typical worker in a family they have proven.

**Separation rule.** The leeway is tuned without ramp days, and the curves without learners, so the two allowances do not double-count.

### 14.3 Before switching to live `[OPEN-12]`
- Incentive efficiency on ramp days is comparable to normal days.
- The share of graded workers with X > 0 in a normal month is in a sensible range.
- Projected bonus volume is acceptable to management.

---

## 15. Deferred and out of scope

**Deferred to later phases (DEC-34).** Their v0.6 logic is kept for reference:
- line engineering: station layouts, balancing, takt and pitch, skill-aware allocation, section stages and default precedence (v0.6 §7.1–7.4; fit-gap FG-20);
- targets, plateaus and learning curves for planning (v0.6 §6.4, §7.5, §7.7.4). Product types are recorded from v1 (DEC-38), so plateaus will have history;
- real-time monitoring (v0.6 §13.2);
- valuation from IE's SAM: `mrp_bom_conversion_cost` values MOs meanwhile;
- SAM dispute records (v0.6 §5.4);
- costing: CPM, CM cost, E_plan (v0.6 §6);
- the self-funding check (v0.6 §11.8): payroll plans to provide labour cost per period. To be designed before the simulation (Peter, 2026-12-23), since management needs it to approve the scheme; Peter will propose the check or an alternative (OPEN-19);
- capture monitoring (review list volume, coverage and finish scans by line, terminals not synced), deferred on 2026-12-23;
- analytics beyond the reports named in this spec.

**Out of scope:**
- money and statutory pay (payroll);
- attendance rules (attendance);
- formal quality inspections (QMS);
- piece pay;
- cutting standards and incentive (OPEN-07).

---

## 16. Open items and technical flags

### 16.1 Open items

| ID | Item |
|----|------|
| OPEN-01 | Parameter values, tuned from shadow-mode data (§14). |
| OPEN-07 | Standards for cutting and finishing. Cutting stays outside capture and the bonus. |
| OPEN-10 | A line share, as a later option. |
| OPEN-12 | Shadow mode: its length, the checks before going live, and what payroll pays meanwhile. |
| OPEN-16 | Items still marked Proposed in technical design v0.4 that survive this spec: to be reviewed in technical design v1.0. |
| OPEN-17 | **Repair time against the SAM** (DEC-45): repairs are credited at the operation's SAM. Shadow mode measures how long they take; a repair factor comes only if the data shows a consistent gap. |
| OPEN-18 | **Skill evaluation and other IE aspects:** Peter will propose changes and enhancements (announced 2026-12-24). §9 stands until then. |
| OPEN-19 | **The self-funding check, or an alternative** (§15): Peter will propose one (announced 2026-12-24). Input so far: `IE_Handoff_2026-12-26.md` §3. |

**Closed:**
- OPEN-11 (continuous familiarity model): withdrawn with the familiarity score.
- OPEN-15 (bundle time outside attendance): closed, since IE no longer intersects scans with attendance.

### 16.2 Technical flags
Numbering continues from v0.6. Appendix A gives the status of FLAG-TECH-01 to 14.

| ID | Flag |
|----|------|
| FLAG-TECH-15 | **Bundles:** generating bundles from an MO, their tickets, and coupon identity (bundle × operation). |
| FLAG-TECH-16 | **Offline capture:** terminal clocks, idempotent upload, ordering per worker, the rules of §4.3 at arrival, the review list. The terminal side is in the MES specification. |
| FLAG-TECH-17 | **Bundle time and family shares:**<br>• start and finish scans in scan-time order, calendar breaks, the cap, combined starts;<br>• shares of NAM per worker-day, idle minutes;<br>• recomputed in open periods as late scans arrive. |
| FLAG-TECH-18 | **Attendance:** paid minutes per worker-day from the attendance module, provisional calendar minutes, the completeness date per period. |
| FLAG-TECH-19 | **Parameters:** dated values read strictly (0 is a value, a missing value raises), per company. |
| FLAG-TECH-20 | **Close:** a long-running job, freezing the period, booking late items in the open period. |
| FLAG-TECH-21 | **Defect limits:** per inspection line and per bundle operation, safe when two inspectors record at once (was FLAG-TECH-13). |
| FLAG-TECH-22 | **Payroll read:** payroll pulls the closed record; no dependency in either direction. |
| FLAG-TECH-23 | **Grant approval:** requests, approval and refusal by a grant approver, locking, the paid-minutes check and caps per code (DEC-31 revised 2026-12-18; was limits by role). |

---

## Appendix A. Traceability from v0.6

**Sections**

| v0.6 | v1.1 |
|------|------|
| §1 principles | §1.3 |
| §2 definitions | §2 (production record → credit; operator → worker) |
| §3 time accounting | §5 (grants instead of the bucket and its channels; paid minutes from attendance) |
| §4 metrics | §7.3 (M7 coverage kept as a diagnostic; M8 redefined as the worker's idle ratio) |
| §5 standards | §3 (disputes deferred) |
| §6 costing | Deferred (§15) |
| §7.1–7.6 line planning | Deferred (§15) |
| §7.7 changeover | §8 (familiarity score and fitting dropped) |
| §8 execution | §4 (start and optional finish scans, bundles under the MO, offline rules, review list) |
| §9 quality | §6 (repair credit instead of OS-05) |
| §10 skill | §9 (family efficiency on the attended clock, shared by bundle time; qualifications confirmed by the IE; one grade instead of ILUO and tiers) |
| §11 incentive | §10 (one leeway factor, no tier multiplier, no eligibility flag) |
| §12 interfaces | §13 |
| §13.1 analytics | Reports named in §5.2, §6.6, §7.3 and §8; more later |
| §13.2 real-time | Deferred (§15) |
| §14 calibration | §14 |
| §15 open items and flags | §16 |

**Technical flags of v0.6**

| Flag | Status |
|------|--------|
| 01 Work centre study | Resolved: costing through `mrp_bom_conversion_cost`; lines carry no hourly cost |
| 02 MO grouping | Replaced by bundles under the MO (DEC-25, FLAG-TECH-15) |
| 03 Family time from scans | Kept: available time shared by bundle time per worker-day, with no attendance intervals (FLAG-TECH-17) |
| 04 Bundles across days | Credit dated by the scan's date (DEC-26) |
| 05 SAM version referencing | §3.3 |
| 06 Data model approach | Technical design v1.0 |
| 07 Operator state | A worker's current bundle is their latest start without a finish; no pause states |
| 08 Library codes | On the OB's operations (§3.2); no longer needed for familiarity |
| 09 Ramp calendar | Runs and ramp days (§8) |
| 10 Off-standard bucket | Grants (§5.2, FLAG-TECH-23) |
| 11 Real-time | Deferred |
| 12 Parameters | FLAG-TECH-19 |
| 13 Defect quantity validation | FLAG-TECH-21 |
| 14 Leeway mechanism | Resolved (§10.1) |

**Pending proposals closed by this version:** fit-gap v0.3 §14, the single-scan note §6 and technical design v0.4 §17. Each item is either in this spec or dropped with the mechanism it concerned.

**Agreed fit-gap decisions on master data** (FG-16 to FG-20, agreed 2026-10-20): v1.0 dropped them through the design review's summary, without a decision. Restored on 2026-12-12 (DEC-38): FG-16 (timeSSD's structure), FG-17 (a family's methods share one machine type), FG-18 (the skill-evaluated switch defaults from the machine type), FG-19 (product type). FG-20 (precedence from sections) is deferred with line engineering. Technical design v0.4's machine principles (TD-38) stay dropped with the tiers they served.

---

## Change log

| Version | Date | Change |
|---------|------|--------|
| 0.1–0.6 | 2026-10-12 to 2026-10-19 | See `Archive/IE_Business_Logic_Spec_v0.6.md`. |
| 1.0 | 2026-12-11 | **New baseline** from the design review (D1–D12, agreed 2026-12-10; D4 amended). Bundles as capture records under the MO; single scan, offline, review list; paid minutes from attendance; grants with role limits; repair credit; skill by pace with qualifications and one grade; one learner leeway; ramp class on the style with fixed curves; excess reported without a multiplier; periods, close and payroll read; v1 scope with deferrals. Decision log restated with status and dates; traceability to v0.6 in Appendix A. |
| 1.1 | 2026-12-11 | **Bundle time and skill** (Peter, 2026-12-11).<br>• **Scanning:** start scan required, finish scan encouraged; a missing finish falls back to the next start; no pause or resume (DEC-26, §4.2, §4.3).<br>• **Skill:** family efficiency on the attended clock, with available time shared per worker-day by bundle time capped at 3 × standard; replaces pace from the time between scans, with its outlier exclusion (DEC-02, DEC-28, §9.2–9.3).<br>• **Qualifications:** upgrades proposed by the data and confirmed by the IE (DEC-29, §9.4, §9.6).<br>• **Analytics:** bundle time, coverage and idle time as diagnostics, with idle time as the evidence for grants (DEC-37, §5.2, §7.3).<br>• **Leeway:** follows the qualifications that apply to the period (§10.1). |
| 1.1 | 2026-12-11 (later) | Amendments from the MES specification (MES-12 and §5.5, agreed 2026-12-11): undo of the last scan (§4.2, §4.3); scans with an unverified clock on the review list (§4.4). Repeat-scan window renamed (§12); Appendix A wording; the rationale named among the companions. |
| 1.1 | 2026-12-12 | **Master data restored** (Peter, 2026-12-12). The design review had dropped fit-gap FG-16 to FG-20 in its summary without a decision. DEC-38: machine types, each family on one machine type, the skill-evaluated default from the machine type, product types; sections belong to capture (MES-22); precedence deferred. DEC-39: no eligibility flag, recorded. DEC-12 amended. §2 definitions, §3.1, §3.5, §8.2, §15 and Appendix A updated. §12 notes the proposal to make the repeat window an MES setting (TD-62). |
| 1.1 | 2026-12-12 (later) | TD-62 agreed by Peter: DEC-21 amended and §12 updated, the repeat-scan window is an MES company setting. |
| 1.1 | 2026-12-14 (later) | §4.1: credits earned before a bundle is cancelled stay (Peter, technical design TD-OPEN-14). |
| 1.1 | 2026-12-14 | Terminal and §4.2 *Identity* follow the MES specification's single terminal rule (MES-03, MES-04, MES-11 revised). |
| 1.1 | 2026-12-15 | **Ramp, start date and late credits** (Peter, 2026-12-15).<br>• **DEC-13 amended:** the ramp class is the style's difficulty (R1–R3); familiarity from the line's runs lowers it, by one per earlier run in the `[P 365]`-day return window, with none within `[P 90]` days; runs in the first `[P 90]` days after the IE start date get no ramp. Product type no longer defines R3 (DEC-38 amended).<br>• **DEC-40:** a start date per company; periods without gaps from it.<br>• **DEC-41:** booking at arrival; late credits keep the SAM and ramp of their credit date and never add production days; changes refused by booking period; no SAM versions dated in closed periods.<br>• §2 (credit and booking dates, ramp class, period), §3.3, §3.4, §4.3, §4.5, §8.1–8.4, §11.1 and §12 (return window, run-break read date) updated. |
| 1.1 | 2026-12-16 | **What a family groups** (Peter, 2026-12-16): §2 definition and §3.1 guidance from fit-gap v0.3 §3.3 (FG-17, agreed 2026-10-20): skill that carries over on one machine type, style-independent; not by difficulty (that is the grade); a short list of a few dozen, not one per method; not timeSSD's sections; examples from fixture F1. A family has a code (technical design TD-73). No rule changes. |
| 1.1 | 2026-12-18 | **Review before `ie_time` step 2** (Peter, 2026-12-18).<br>• §9.2 and §4.5: credits moved to another worker by a supervisor get no bundle time, since their start and finish times are the first scanner's (technical design TD-59).<br>• DEC-21a (parameter read dates) agreed, with technical design TD-51; `ie_base` and `ie_time` already read parameters that way. |
| 1.1 | 2026-12-18 (later) | **Grants by request and approval** (Peter, 2026-12-18), after `ie_time` step 1's UI check showed a line leader changing a production manager's grant within the leaders' own limit. DEC-31 revised: line leaders request, a grant approver approves or refuses, only approved grants count and are locked; approval refused beyond the day's paid minutes or a code's cap per worker-day set by the IE; the 60-minute leader limit and limits by role removed. DEC-33: waiting requests block the close. §2 (OS), §4.2, §5.2, §7.1, §11.2, §12 (leader grant limit removed) and FLAG-TECH-23 updated. |
| 1.1 | 2026-12-18 (QC attributions) | **Defects as attributions on QC's inspections** (Peter, 2026-12-18). New DEC-42: QC records defects in its QMS inspections and attributes failed pieces to bundle operations by coupon; IE reads them; only inspections with a final result count, booked on the day the result became final; the worker is the credit's current holder, frozen at the close (amends §6.2's "as at entry"); limits per inspection line and per bundle operation. §1.2, §4.5, §6.1–6.6, DEC-05's status, §13 and FLAG-TECH-21 updated. |
| 1.1 | 2026-12-21 | **Repair rules completed** (Peter, 2026-12-21), before `ie_quality` step 2; technical design TD-79. §6.5: only defects that name an operation can be repaired; the repairer is always entered; when a repair is recorded and decided; the result date; partly passed; correcting a result; the same defect found again is a failed repair. §6.1: an inspection with repairs is not reset or cancelled. §6.6, §9.3: repaired pieces do not count in defect rates. §11.2: pending repairs do not block the close. DEC-05's status updated. |
| 1.1 | 2026-12-21 (outcomes) | New DEC-43 and §6.7 (Peter, after `ie_quality` step 2's UI check): every attributed defect ends repaired, or closed with a usage decision that changes no figure; technical design TD-80. §6.5: QC sets a repair's result without waiting for the inspection's approval; it counts from the approval. |
| 1.1 | 2026-12-22 | **Quality analysis is QC's** (Peter): new DEC-44; §6.6 rewritten. IE keeps the worker and family defect rate (a skill criterion) and failed repairs by repairer; defects by code, checkpoint, line and operation, DHU and the Pareto are QMS's; IE's line defect rate is dropped. |
| 1.1 | 2026-12-22 (skill and repairs) | **Skill revised and repairs scanned** (Peter, 2026-12-22).<br>• **DEC-29 revised:** families are data (*proven* or *below*, no approval); not working in a family does not lower it; the grade is the IE's decision, proposed at every close while the profile differs, a rejection giving its reason each time; inactivity after 180 days without credits; no grades by hand at the start. §9.3–9.8 rewritten; the warning, the two-strike rule and the per-family lapse removed.<br>• **A family is evaluated** only with credited production pieces in the window (§9.3).<br>• **New DEC-45:** repairs are scanned and timed as credits, counting once QC passes them; §4.2, §4.3, §6.5, §9.2; OPEN-17 (repair time against the SAM).<br>• DEC-05, DEC-07 and DEC-12 reworded; §1.1, §2 (credit, proven family, grade), §8.4, §10.1, §10.4–10.5, §11.2, §11.4, §11.5, §12, §13, §14 carried through. |
| 1.1 | 2026-12-23 | **Inactivity** (Peter), DEC-29, §9.7, §12: `[P 365]` days instead of 180, which a maternity leave can pass; a grade set by hand counts as activity. |
| 1.1 | 2026-12-23 (before the bonus) | New DEC-46 (Peter): attendance stays the clock, and days whose output exceeds their paid minutes are listed before the close (§5.1, §11.2). §8.4: the ramp allowance, reported only. §15: the self-funding check designed right after the v1 modules; capture monitoring deferred. |
| 1.1 | 2026-12-26 | New OPEN-18 (Peter's coming proposals on skill evaluation and other IE aspects) and OPEN-19 (the self-funding check or an alternative). No rule changes. |

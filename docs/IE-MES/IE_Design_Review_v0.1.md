# IE Design Review

**Version:** v0.1 · 2026-12-10
**Status:** Decided 2026-12-10 (§9, D4 amended). **Note 2026-12-12:** the §7 bullet "product types, sections, machine types and principles, and the precedence builder" was never one of the §9 decisions, and it overturned fit-gap FG-16 to FG-20, agreed 2026-10-20. Reversed by spec DEC-38: restored, except machine principles (gone with the tiers) and the precedence builder (deferred).
**Based on:**
- the IE document set: spec v0.6, rationale v0.6, function map v0.8, acceptance tests v0.3, fit-gap v0.3, the single-scan note v0.1 and technical design v0.4;
- `IE_Research_Findings_v0.1.md`. Codes such as A4 or B3 refer to its questions;
- the modules built since October: `hr_attendance_day`, `hr_attendance_normalize`, `base_time_parameter_strict`, `mrp_bom_conversion_cost`;
- Peter's direction and MES answers of 2026-12-10 (§1).

**Purpose:** Re-evaluate the IE design from the ground up before any more technical design. Every mechanism is checked against three questions:
- Is it needed?
- Is it the simplest that works?
- What happens when its data is missing, late or wrong?

The decisions in §9 become the brief for a new baseline spec. The existing documents stay as history.

---

## 1. Starting point

**Peter's direction (2026-12-10):**
- IE comes before payroll. Payroll adapts to IE, and the Pay Policy does not bind IE.
- IE *suggests* the bonus. Payroll decides what is paid and how it reads in the law's terms.
- The design and its premises are open again. The goal is a design that is optimal, robust and simple: a simple solution to a complex problem.
- The next objective is design, plan and documentation only.

**Peter's MES answers (2026-12-10):**
1. A station is either a dedicated terminal or a shared one. On a dedicated terminal the worker badges once and her identity stays until someone else badges. On a shared one she badges before every scan.
2. Only workers scan. QC, line leaders and managers work in Odoo.
3. MOs come from sales orders. When the cut order is in, the planner splits them to form bundles and prints the bundle tickets that travel with the cut panels.
4. Scanning works offline, down to a whole day transferred at its end. Real time is the default, but IE must not depend on it.
5. MES v1 is the input that captures bundle records for IE.

**Peter's notes on two earlier choices:**
- **The 60-minute grant cap** was a quick control, not a considered rule.
- **MO = bundle** was chosen because the MO, with its operations and work orders, was the closest native shape. Everything else an MO brings with it was not weighed at the time.

**Why the design grew.** The first design assumed clean inputs. Each nuance met since then added a mechanism: stops, non-production work, attendance rules, forgotten scans, new styles, learners, defects, month ends. Several mechanisms exist only to serve another. Skill is the clearest case:
1. Measuring skill per operation family needs each worker's time split between families.
2. The split needs the bundle stretches between her scans.
3. The stretches have to be cut to her attendance intervals.
4. Those intervals need a calendar fallback until attendance arrives.
5. The fallback needs an exception for scans that fall outside attendance.

---

## 2. What IE is for

**Two outputs, per worker per month:**

| Output | Meaning | Used by |
|--------|---------|---------|
| **Efficiency bonus suggestion** | Output above a threshold, in standard minutes | Payroll, which turns it into money |
| **Skill certification** | The operation types she is qualified on, and her overall grade | Payroll (skill pay), production (allocation), HR (training) |

**By-products** from the same data: worker and line efficiency, lost time by reason, defects by operation and worker, pace against standard. These serve management and IE, not pay.

**Not in v1:** line engineering (layouts, balancing, targets), real-time boards, valuation from IE's standards, SAM disputes as records.

**Design goals,** used to judge every mechanism below:

| # | Goal |
|---|------|
| G1 | **Explainable:** a worker can follow her own figures on one page. |
| G2 | **Fair:** she is not penalised for causes outside her control. |
| G3 | **Robust:** missing, late or wrong data makes a figure less accurate. It never blocks pay or the month's close. |
| G4 | **Light on the floor:** workers scan bundles, and nothing else is asked of them. |
| G5 | **Manual path:** every automatic step can also be done by hand. |
| G6 | **IE suggests, payroll decides:** IE outputs quantities, never money or pay rules. |
| G7 | **Calibrate before pay:** a shadow period with no pay effect comes first. |

---

## 3. What stays

These hold up under review and match practice:

| Element | Why it stays |
|---------|--------------|
| **One credit per bundle operation:** the whole bundle quantity to one worker, no quantities typed | Removes the main integrity risk; the industry norm (A1) |
| **Earned minutes = quantity × SAM,** with SAM versions per library method | One unit for the bonus, skill and line figures |
| **Time base = paid minutes − off-standard time** | Pay and efficiency share one clock; the standard definition (B3) |
| **Monthly calculation, a threshold, the excess above it** | The common bonus shape (B2); no daily gaming (B7) |
| **Only good output counts:** defects deducted at the SAM, repairs credited when they pass | The same effect as "only QC-passed output counts" (B5) |
| **A lower threshold on a new style's first days** | Standard practice (B4) |
| **A SAM changes only for a method change or a proven error** | Guards against the ratchet effect (B7) |
| **A shadow period before pay; months closed; payroll reads the closed record** | G7, and a clean boundary with payroll |
| **An individual scheme** (DEC-01) | §4.5 |

---

## 4. Structural questions

### 4.1 Where bundles live

**Today (FG-02):** a bundle is an MO, its work orders are the production records, and capture writes the credited worker on the work order.

**What that costs:**
- **Volume.** One MO per bundle, about 80 a day. Each has its own stock moves and about 3 journal entries, and planners split every lot into them.
- **Odoo behaviour to work around** (prototype and technical design v0.4):
  - the line is forced onto the work orders, and re-applied after *Update BoM*;
  - `button_finish` is called at the worker's next scan;
  - Odoo fills every unscanned work order with invented time rows when the MO closes;
  - every bundle close needs Quality Control rights (FG-30);
  - a worker's stretch on a bundle ends at the MO's close;
  - "unscanned work orders" exist because an MO closes.
- **Offline.** A scan has to find and lock its work order in Odoo, so conflicts can only be refused online.
- **What it gives:** native work orders with a barcode, a "To Close" state per bundle, and stock per bundle.

Single-scan capture uses none of Odoo's work-order timing. What is left of the work order is a row to hang a credit on.

**Options:**

| | A. MO = bundle (today) | B. Bundles under the MO |
|---|---|---|
| **MO** | One per bundle | As the company makes them: per product variant and order (an MO is per variant, `odoo/addons/mrp/models/mrp_production.py:62`), split per cut lot if the planner wants |
| **Bundle** | The MO | A light MES record under the MO: number, quantity, shade, line |
| **Coupon** | The work order's barcode | Bundle + operation of the style's OB |
| **Credit** | Fields on the work order | A record per scan: worker, bundle, operation, time |
| **Stock and valuation** | Per bundle | Per MO, as today; partial production with a backorder where needed (core's `mrp_production_backorder` wizard) |
| **Odoo work orders** | The production records | Not used by IE. Whether the MO keeps them is a technical-design choice |
| **Planner's work** | Split each lot into bundle MOs | Generate the MO's bundles and print the tickets |
| **Offline** | Conflicts need Odoo at scan time | Terminals need nothing from Odoo; Odoo checks at sync |
| **Practice** | No example found (A4) | The common pattern: bundles created at cutting, under the order (A4) |

**Recommendation: B.**
- It matches practice and offline capture.
- It drops every Odoo workaround above, and gives MES simple records of its own.
- It adds one small model, the bundle. The credit record replaces IE's separate production record (TD-05) rather than adding to it.
- The OB stays on the BoM's operations, which point to library methods, so the standards and `mrp_bom_conversion_cost` are unaffected.

**B in practice:**
1. The MO is created from the order, as today.
2. At cutting, the planner generates the MO's bundles (quantity, shade, line) and prints one ticket per bundle, with a coupon per operation.
3. The worker scans the coupon; on a shared terminal she scans her badge first. The terminal stores the scan and sends it when it can.
4. Odoo receives the scans, checks them and turns them into credits.
5. The planner closes the MO for stock when the goods are done. IE does not depend on it.

### 4.2 Capture offline

Scans can arrive hours late, so Odoo cannot refuse a scan at the station. The rules apply when a scan reaches Odoo:

| Situation | Rule |
|-----------|------|
| First scan of a coupon | Credited to that worker, dated by the scan's local date |
| The same worker scans the same coupon again | "Done" for that bundle, which ends its time; repeats within `[P 30 s]` are ignored |
| Another worker scanned it earlier | The earlier scan, by device time, keeps the credit; this one goes to the **review list** |
| Unknown coupon or badge, cancelled bundle | Review list |
| A scan dated in a closed period | Credited in the first open period, as a defect found after month end is |

- **Device time is the event time.** Terminals keep their clocks in step with Odoo whenever they are online, and the remaining drift is accepted.
- **Supervisors work the review list** in Odoo: reassign the credit, or dismiss the item. It never blocks the close (G3).
- **Unscanned operations:** once a bundle's last operation is credited, or its MO is done, any operation without a credit appears on the review list. A supervisor credits it by hand or leaves it uncredited.

### 4.3 How skill is measured

Skill needs a speed per operation type. Today that is **efficiency per family**: the family's earned minutes over the worker's available time, split between families by her bundle stretches cut to attendance (spec §10.2, technical design §7.3). It is the most complex part of the design and the most exposed to scanning discipline.

| Option | Measure | Needs | Comment |
|--------|---------|-------|---------|
| K1 (today) | Efficiency per family: earned ÷ (available time × the family's time share) | Stretches, attendance intervals, calendar fallback | Accurate in theory; many moving parts |
| **K2** | **Pace per family: earned ÷ the minutes between her scans** | Stretches and the shift calendar only | What terminal systems measure (A3); waiting, meetings and non-production work fall outside it |
| K3 | Efficiency on days spent mostly in one family | Daily figures only | No scan times needed, but never measures workers who switch often |
| K4 | An IE test at the station | IE time | Common practice (C1), but slow to cover 150 workers |

**Recommendation: K2, with K4 as the manual path.**
- **A stretch** runs from her scan of a coupon to her next scan, cut at breaks and at the end of her shift by the shift calendar.
- **Outliers are left out:** stretches shorter than `[P 0.3]` or longer than `[P 3]` × the bundle's standard time are treated as interrupted or batch-scanned.
- **Combined stations:** back-to-back scans of one bundle are taken together and split by standard time.
- **Pace per family** over the window = Σ earned ÷ Σ kept stretch minutes.
- **Why it's the right measure:** pace is her speed while working on that operation type, which is what skill means. Waiting for work no longer lowers anyone's skill.
- **Consequence:** IE needs no attendance intervals at all, only each day's paid minutes for the bonus. The counting intervals, the calendar fallback and the "scan outside attendance" exception all go.

### 4.4 What the certificate is

Practice is one grade per operator, from the operations she can do at a required level (C1). Today IE keeps four levels per family (I, L, U, O), plus a tier from counts of families, Grade A families and machine classes.

**Recommendation:**
- **A qualification per family.** She is *qualified* when, over the window `[P 60 days]`:
  - her earned minutes in the family are at least `[P 600]`;
  - her pace is at least `[P 80%]`;
  - her defect rate is at most `[P 1.5%]`.

  An IE test can also qualify her (K4).
- **One grade per worker,** from her qualifications: how many, and the families' grades (A/B/C). For example G1 to G4; the rules are parameters.
- **Losing a qualification:** two consecutive evaluations below the criteria with enough volume, or `[P 180]` days without volume.
- **When:** evaluated at each month's close, in force for the next month (as TD-42).
- **To decide with Peter:** whether an *expert* step (today's O) and machine-class diversity are worth keeping. Both add rules, and a grade needs neither.

### 4.5 Individual or team

A study of a garment plant found a 14% productivity gain when it moved from individual to team piece rates (B1). Team schemes are simpler to capture, since they need only line output. But they give no individual skill data and blur individual effort. Skill certification needs individual data anyway, and individual pay by output is common in Vietnam.

**Recommendation:** keep the individual scheme. A line share stays a later option (OPEN-10).

---

## 5. The nuances, one by one

| # | Nuance | Today | Practice | Recommendation |
|---|--------|-------|----------|----------------|
| N1 | Short stops: breakdown, material, waiting | Leader grants minutes, capped at 60 a day | Logged at the terminal, approved by a supervisor (B3) | Leader grants in Odoo (§6.2) |
| N2 | Long non-production work: samples, training, off-site, meetings | Impossible above 60 minutes | Time with no SAM is off-standard (B3) | Grants without a hard cap (§6.2) |
| N3 | Paid breaks for women | Open (attendance proposal P-02) | — | Taken at the start or end of the shift, they lower paid minutes by themselves; mid-shift, a grant |
| N4 | Attendance rules: early arrivals trimmed, overtime tolerance, unapproved overtime | Raw attendance minus lunch | — | Paid minutes from `_attendance_days()`, the same clock as payroll |
| N5 | Attendance arrives late (monthly import) | Provisional days, calendar fallback | — | Provisional bonus figures use the calendar's expected hours; final at close |
| N6 | Forgotten scan | An exception that blocks close | Manual entry with an audit trail (A5) | Review list: credit by hand or leave uncredited (§4.2) |
| N7 | Wrong scan; two workers on one coupon | Refused at the station | — | First scan wins; review list (§4.2) |
| N8 | Bundle handed over halfway | Supervisor edits the Worker field | — | Supervisor reassigns the credit; the whole bundle to one worker |
| N9 | Combined operations at one station | Discipline only | — | Each coupon scanned; time split by standard time for pace (§4.3) |
| N10 | New style | Familiarity score, classes, fitted profiles, a threshold per day | A lower eligibility for 3–8 days, from the factory's own curves (B4) | §6.3 |
| N11 | Learner on a new operation type | A factor by level (I, L) with caps by grade | A lower level for new workers (B4) | §6.4 |
| N12 | Defects | Deducted at the SAM on detection; repair credited when it passes | Only QC-passed output counts (B5) | Keep |
| N13 | Defect or late scan after month end | Booked in the open period | — | Keep, for both |
| N14 | SAM wrong or changed | Versions per method; open periods rebuilt on a retroactive change | Ratchet risk (B7) | Keep; dispute records later |
| N15 | Automatic machines | Not skill-evaluated | — | Keep, as a flag on the family |
| N16 | Worker on two lines; floaters | The day counts for the line where she earned most; floaters go to payroll | — | Keep |
| N17 | Night and two-shift calendars | The day split at midnight | — | Paid minutes per day from `_attendance_days()`, by check-in date |
| N18 | Gaming: holding tickets back, sloppy scans | Monthly; scan durations never in pay | Daily pay invites it (B7) | Monthly; pace leaves out outlier stretches; the bonus never uses durations |
| N19 | Calibration before pay | Shadow mode | — | Keep |

---

## 6. The bonus, simplified

### 6.1 Formula

```
Paid minutes   P   = normal + approved overtime minutes, per day (attendance)
Off-standard   OS  = grants, per day
Available      AV  = max(0, P − OS)
Earned         EM  = Σ credits (qty × SAM) + passed repairs − defects (qty × SAM)
Leeway         LW  = learner leeway (§6.4)
Threshold      TM  = Σ over days of θ_day × AV_day       θ_day is lower on ramp days (§6.3)
Excess         X   = max(0, EM + LW − TM), over the month
```

- **IE reports X** and its parts, not X × a skill multiplier.
  - If payroll wants to scale the bonus by grade, it has the grade.
  - This avoids paying the same skill twice, through skill pay and a multiplier (G6).
- **Dropped:** the tier multiplier, and the attendance eligibility flag (payroll reads attendance itself).

### 6.2 Off-standard grants

- **A grant** records worker, date, code, minutes and a note. It is entered in Odoo and approved by being entered. A line-wide event is one entry for several workers.
- **Bound:** a day's grants cannot exceed its paid minutes, so AV ≥ 0.
- **Control by role instead of a hard cap:**
  - line leaders grant up to `[P 60]` minutes per worker per day;
  - production managers grant any amount, for samples, training, off-site work and long outages.
- **Audit:** grants by code, granting user and line, as a share of paid time, every month.
- **Codes** are the IE's list: OS-01 to OS-09 without repair, plus for example off-site work.

### 6.3 New styles

- **A production run** is one style (BoM) on one line, from its first production day. It continues across breaks of up to `[P 2]` production days.
- **The ramp class sits on the style.** The IE sets R0–R3 on the BoM, a run takes it, and the IE can override it for one run.
- **A repeat is not a ramp.** A run of a style the line made within the last `[P 90]` days has no ramp.
- **The curves are parameters,** starting from the bootstrap profiles. A report of observed curves helps the IE adjust them. No familiarity score and no automatic fitting in v1.
- **θ_day** = max(θ_floor, θ × [Σ s × r + (1 − Σ s)]), where s is her share of the day's earned minutes on each ramping style. This is unchanged.

### 6.4 Learners

- **Recommendation:** one leeway factor `[P 1.20]` on earned minutes in families where she is not yet qualified, as at the month's start.
  - It covers up to `[P 2,400]` earned minutes per family, over her whole history.
  - Per month and family: LW = (factor − 1) × min(earned this month, allowance left).
  - That is one factor and one cap, instead of factors by level and caps by grade.
- **Alternative:** no leeway, relying on her skill pay staying the same while she learns. This is simpler, but moving a worker to new operations then costs her bonus, which works against flexible allocation.

---

## 7. What the design would look like

**MES (the shared capture module, v1):**
- bundles under the MO, with ticket printing;
- the terminal app: badge and coupon, an offline queue, clock sync;
- scans and credits, the review list, manual credit and reassignment.

**IE:**
- **Standards:** families (grade, skill-evaluated flag); library methods (code, family, SAM versions); the OB on the BoM's operations.
- **Time and quality:** paid minutes per day from attendance; grants; defects and repairs.
- **Figures:** production runs and ramp days; daily figures per worker.
- **Skill:** qualifications per family and a grade per worker, with history per period.
- **Month:** the monthly record, close, shadow or live mode, and the payroll read.

**Dropped from the current design:**
- MO per bundle, and every work-order workaround: the line on work orders, re-applying it after *Update BoM*, `button_finish`, invented time rows;
- the separate production-record layer, since the credits are the records;
- attendance intervals, the calendar fallback and the "scan outside attendance" exception;
- exceptions that block close;
- the 60-minute hard cap;
- familiarity scoring and profile fitting;
- four skill levels per family, tiers by machine class, the learner factor by level and its caps by grade;
- the tier multiplier and the eligibility flag;
- product types, sections, machine types and principles, and the precedence builder. They come back with line engineering if it needs them.

**Deferred to later phases:**
- line engineering and targets;
- real-time boards;
- valuation from IE's SAM (`mrp_bom_conversion_cost` covers valuation meanwhile);
- SAM dispute records;
- analytics beyond the basic reports.

---

## 8. What carries over

- **Fit-gap and prototype:** their findings still hold, and they explain several recommendations here.
- **Technical design v0.4:** its conventions, periods, parameter dates, close and payroll read carry over.
- **Reference calculator:** its incentive arithmetic (threshold, ramp, excess, defects) stays; its skill and tier cases change.
- **The alignments found on 2026-12-09:**
  - paid minutes from `_attendance_days()`;
  - `base_time_parameter_strict` for parameters;
  - payroll's planned labour-cost method, for any self-funding report.

---

## 9. Decisions for Peter

| # | Decision | Recommendation |
|---|----------|----------------|
| D1 | Where bundles live | B: light MES records under the MO (§4.1) |
| D2 | Capture offline | Device time; rules applied when scans reach Odoo; the first scan wins; a review list that never blocks close (§4.2) |
| D3 | How skill is measured | Pace per family from scan stretches, with an IE test as the manual path; IE uses no attendance intervals (§4.3) |
| D4 | What the certificate is | A qualification per family and one grade per worker; an expert step and machine diversity only if wanted (§4.4) |
| D5 | Skill in the bonus | IE reports excess minutes without a multiplier; payroll combines the bonus and skill pay (§6.1) |
| D6 | Off-standard control | No hard cap; leaders up to `[P 60]` minutes per worker-day, managers unlimited; a monthly audit (§6.2) |
| D7 | New styles | Class on the style; repeats within `[P 90]` days have no ramp; fixed curves; no familiarity score or fitting in v1 (§6.3) |
| D8 | Learners | One factor and one cap for families not yet qualified (§6.4) |
| D9 | Defects and repair | Keep: deducted on detection, repair credited when it passes |
| D10 | Data problems | Never block pay or close; unresolved items stay uncredited and are reported; late items are booked in the open period |
| D11 | Scheme | Individual; a line share later |
| D12 | v1 scope | §7: capture, standards, time, grants, defects, runs, skill, bonus, periods; the rest deferred |

---

## 10. Next steps

After Peter's decisions, one document at a time:
1. **IE spec v1.0 and rationale v1.0,** written fresh from the decisions, replacing v0.6 and its pending proposals.
2. **The IE–MES boundary note:** bundles, tickets, coupons, the terminal protocol, offline sync, the review list.
3. **Acceptance cases and the reference calculator,** regenerated.
4. **Technical design v1.0,** reusing what survives from v0.4.

---

## Change log

| Version | Date | Change |
|---------|------|--------|
| 0.1 | 2026-12-10 | First version: goals, what stays, the structural questions (bundles, offline capture, skill measure, certificate, scheme), the nuances, the simplified bonus, the resulting shape and the decisions for Peter. |
| 0.1 | 2026-12-12 | Status note: the §7 drop of master data reversed (spec DEC-38). The review itself is kept unchanged as history. |

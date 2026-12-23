# IE Framework — Rationale and Walkthrough

**Version:** v1.1 · 2026-12-11
**Companion to:** `IE_Business_Logic_Spec_v1.1.md` (the rules). This document contains no new rules. If the two disagree, the spec wins and this document is corrected.
**Supersedes:** `Archive/IE_Framework_Rationale_v0.6.md`, kept as history. There is no v1.0: the spec's v1.0 lasted a day, and this rationale explains v1.1.
**Purpose:** Explains what the framework is, why its parts fit together and how the numbers add up, for human review. Where v1.1 departs from v0.6, it says what changed and why.

> **About the numbers.** All figures come from one fictional running example (§2) and are illustrative. Parameter values (the 70% threshold, the leeway factor and cap, the ramp curves, the skill criteria) are the spec's starting values `[P]`, to be calibrated in shadow mode. They are not proposals. Every figure here was checked by script. Currency is VND.

**How each section reads:** **Formula** → **Worked numbers** → **Why this form** → **Edge checks**.

**Symbols**

| Symbol | Meaning | Symbol | Meaning |
|--------|---------|--------|---------|
| A | Paid minutes (normal + approved overtime) | LW | Learner leeway |
| OS | Off-standard minutes of approved grants | IM | Incentive minutes = EM_n + LW |
| NAM | Net available minutes = A − OS | θ, θ_day | Threshold factor (normal, per day) |
| EM_g | Gross earned minutes = pieces × SAM | TM | Threshold minutes |
| DD | Defect deduction | X | Excess minutes = max(0, IM − TM) |
| EM_n | Net earned minutes = EM_g − DD | r(d) | Ramp curve on run day d |

---

## 1. The framework in one page

IE answers two questions about each worker, every month:
1. **How much did they produce above a fair threshold?** → the **efficiency bonus suggestion** (excess minutes X).
2. **Which kinds of operation can they do well?** → the **skill certification** (one grade, approved by the IE, from the families they have proven).

Payroll decides what both are worth (DEC-08). Everything is measured in **standard minutes**, so output, time and skill can be compared and added without conversion.

```
 STANDARDS ───► CAPTURE ───────► TIME ─────────► FIGURES ─────────► OUTPUTS
 methods,       bundles under    paid minutes     earned minutes,    excess minutes X
 families,      the MO; start    from attendance; defects, repairs;  (bonus suggestion)
 SAM versions   (+ finish) scans grants of        efficiency per     proven families +
                                 off-standard     family; ramp-up    grade (skill)
                                                                         │
 diagnostics: pace, coverage, idle time, lost time, defects ◄────────────┘
```

**Design goals** (spec §1.3):
- **Explainable:** a worker can follow their figures on one page.
- **Fair:** no penalty for causes outside their control.
- **Robust:** bad data costs accuracy, never pay or the close.
- **Light on the floor:** scan at start, and at finish when you can.
- **A manual path** for every automatic step.
- **IE suggests, payroll decides.**
- **Calibrate before pay.**

**What changed from v0.6, in one paragraph.**
- **Why.** The first design assumed clean inputs. Each nuance met since then (stops, long non-production work, attendance rules, forgotten scans, new styles, learners) added a mechanism, and some mechanisms existed only to serve others.
- **v1.1 keeps** the core: credit per bundle operation, output over the attended clock, monthly excess above a threshold, defects charged to the maker, ramp-up allowance and shadow mode.
- **v1.1 replaces** what had grown around the core with simpler parts:
  - bundles as light records under the MO;
  - offline capture whose problems go to a review list;
  - grants of minutes, requested by line leaders and approved by production management;
  - one learner factor;
  - one grade per worker;
  - no skill multiplier;
  - a ramp from the style's difficulty and the line's familiarity with it.

  §14 lists each alternative and why it was set aside.

---

## 2. The running example

### 2.1 Style PS-01 (polo shirt), sewing OB

| # | Operation | Family | Grade | Machine | Skill-evaluated | SAM |
|---|-----------|--------|-------|---------|-----------------|-----|
| 1 | Placket attach | Placket setting | A | Lockstitch | yes | 1.60 |
| 2 | Shoulder join | Seam join | C | Overlock | yes | 0.60 |
| 3 | Collar attach | Collar setting | A | Lockstitch | yes | 1.80 |
| 4 | Sleeve attach | Sleeve setting | B | Overlock | yes | 1.40 |
| 5 | Side seam | Seam join | C | Overlock | yes | 1.20 |
| 6 | Sleeve hem | Hemming | C | Flatlock | yes | 0.90 |
| 7 | Bottom hem | Hemming | C | Flatlock | yes | 0.80 |
| 8 | Buttonhole and button sew | Buttonholing | C | Automatic | **no** | 1.70 |
| | **Garment SAM** | | | | | **10.00** |

- **Families make skill portable.** Shoulder join and side seam belong to one family, as do both hems, so skill in one counts for the other.
- **Each family sits on one machine type** (the *Machine* column, DEC-38). Seam join on a lockstitch would be another family than Seam join on an overlock.
- **Buttonholing** runs on an automatic machine, so it is graded C and is not skill-evaluated (DEC-12). It still earns and takes deductions.

### 2.2 The cast
- **Line 1:** 30 workers, 480 paid minutes a day (08:00–12:00 and 13:00–17:00; lunch unpaid).
- **Worker A, "the steady one":** proven in Seam join and Hemming, graded G2. Works side seam all month, with some overtime.
- **Worker B, "the learner":** proven in Hemming, graded G1. This month B also starts sleeve setting, a family new to them.
- **Worker C, "the floater":** proven in six families (Placket, Collar and Sleeve setting from this style; Pocket, Cuff setting and Hemming from others), two of them Grade A. C also runs the buttonhole machine. C is moved around the line all month.

---

## 3. Capture: bundles, scans and the review list

### 3.1 Formula
```
Bundle         a record under the MO: quantity, shade, line, ticket with one coupon per operation
Start scan     first scan of a coupon → credit to the worker: bundle quantity × SAM, dated by the scan
Finish scan    the same worker scans the coupon again → ends the bundle's time (optional)
Bundle time    start → finish, or → the worker's next start; less calendar breaks; ≤ 3 × standard minutes
```

### 3.2 Worked numbers: Worker A's morning
A side-seam bundle of 20 pieces has 20 × 1.20 = **24** standard minutes.

| Time | Scan | Effect |
|------|------|--------|
| 08:02 | Start bundle 101 | Credit: 20 pieces × 1.20 = 24.0 minutes |
| 08:27 | Finish bundle 101 | Bundle time 25 minutes |
| 08:28 | Start bundle 102 | Credit 24.0; bundle time starts |
| 08:51 | *(finished, forgot to scan)* | |
| 09:11 | Start bundle 103 | Bundle 102's time runs 08:28–09:11 = 43 minutes |

- **What the forgotten finish hides.** Bundle 102 took 23 minutes, then A waited 20 minutes for the next bundle. Without the finish, the wait sits inside bundle 102's time (43 minutes, under the cap of 72).
- **With the finish:** bundle time is 23 minutes and **20 minutes of idle time** appear. The leader sees them and can request OS-03 (waiting for work), which raises A's bonus once it is approved.
- **Either way, A's credits are the same: 72.0 minutes for three bundles.**

### 3.3 Why this form
- **Bundles under the MO, not one MO per bundle (DEC-25).**
  - One MO per bundle meant about 80 MOs a day, each with its own stock moves and journal entries, and planners splitting every lot.
  - It also brought Odoo work-order behaviour to work around. Every factory pattern found in the research keeps bundles as light records created at cutting, under the order.
- **Credit at the start scan (DEC-26).** The worker is credited the moment they take the bundle, so a forgotten finish never costs a credit, and nothing is ever "in progress" at month end.
- **Finish encouraged, never required.** The finish buys accurate bundle time and visible idle time, the two analytics that need it (§5). Pay never depends on it, so forgetting it is harmless, and a worker has a reason to scan it before a wait.
- **One worker per bundle operation, whole quantity (DEC-04).** Workers never type quantities, the main integrity risk in shop-floor systems. Every piece is traceable to the worker who sewed each operation, which is what makes defect attribution possible.
- **Offline first (DEC-27).** Scans are stored on the terminal and judged when they reach Odoo. The scan's own time is used, so a day sent at its end gives the same result as one sent live.

### 3.4 Edge checks
- **The wrong coupon** (the neighbour on the ticket): the terminal shows the operation's name at once, and the worker undoes the scan within 60 seconds (MES-12). Nobody else is blocked, and no supervisor is needed.
- **Two workers scan the same coupon** on different terminals: the earlier scan keeps the credit, and the other goes to the review list for a supervisor.
- **Combined station.** Sleeve hem and bottom hem of one bundle are started within 2 minutes. Their standard minutes are 18 + 16 = 34, and the group takes 38 minutes. It is split 20.1 and 17.9, in proportion to standard.
- **Overnight.** A bundle started at 16:50 with no finish runs to the next morning's first start. Its counted time stops at 3 × standard, and the excess shows as idle.
- **Forgotten start.** Nobody is credited. Once the bundle's last operation is credited, the operation shows on the review list as unscanned; a supervisor credits it by hand or leaves it.
- **Mid-bundle breakdown.** No scan is needed; the leader requests a grant for the time.
- **A scan arriving after its month closed** is booked on the first day of the open month. It keeps the SAM of the day the work was done and never adds a ramp day (DEC-41). Closed months never change.

---

## 4. Time: paid minutes and off-standard grants

### 4.1 Formula
```
A    = paid minutes: normal + approved overtime minutes, from attendance
OS   = minutes of approved grants, by code
NAM  = max(0, A − OS)        the time the worker is accountable for output
```

### 4.2 Worked numbers: Worker A, one day

| Item | How it was recorded | Minutes |
|------|---------------------|---------|
| Paid A | Attendance | 480 |
| Machine breakdown (OS-01) | Requested by the leader, approved by the production manager | 25 |
| Waiting for work (OS-03) | Requested by the leader, seeing idle time; approved | 20 |
| **OS** | | **45** |
| **NAM = 480 − 45** | | **435** |

### 4.3 Why this form
- **One clock with payroll (DEC-32).** A is the time payroll pays.
  - Early arrivals that attendance trims, and unapproved overtime, are not in A, so pay and efficiency never disagree about how long someone worked.
  - IE reads one number per worker per day; it does not handle scan intervals or attendance rules.
- **Grants, not pauses (DEC-31).**
  - A grant is minutes, a code and a note. It has no clock time, so there is nothing to overlap or pause: the one decision is whether the minutes are approved.
  - It covers stops during a bundle and between bundles alike.
  - Leaders request after the fact, once they know how long a stop lasted.
- **Request and approval (DEC-31, revised 2026-12-18).**
  - **A grant is money.** It lowers the worker's threshold, so in live mode every approved minute can raise the bonus. Decisions that turn into money follow Odoo's usual pattern: the person close to the work requests, someone with authority approves, and what is approved stays as approved.
  - **Most stops are plant matters:** breakdowns, material delays, outages. A production manager sees them across lines, and sees when the same cause comes back; a line leader sees one line.
  - **The research agrees.** No source caps off-standard time; practice is approval by a supervisor and audit (review §5, N1).
  - **Limits by role leaked.** Under the first version, a leader could edit a production manager's grant, and the limit counted only the leaders' own grants, so a worker-day could exceed it (`ie_time` step 1's UI check, 2026-12-18). Approval removes the limit and the question of who may change what: requests change freely, approved grants not at all.
  - **The cost** is one more step per grant. Leaders still request the next day, a line-wide event is one request, and the approver approves a list at once.
- **Controls at approval, not limits by role.**
  - **Paid minutes.** A grant cannot cover more time than the worker was paid that day. This catches typing errors such as 480 for 48 and keeps the audit honest; the design review had the same bound (review §6.2). Before attendance is complete the check uses the calendar's expected minutes; if attendance later comes in shorter, NAM stops at 0 and the day is listed for the approver.
  - **A cap per code, not one cap for all.** A single cap cannot work: outages, off-site work, organised training and samples legitimately take whole days, which is why the old 60-minute cap was dropped. A cap on a code states policy where long time calls for action: a worker waiting for work longer than OS-03's cap is to be given other work. No caps are set at the start; the IE sets them from what shadow mode shows (§15).
- **Idle time as evidence.** Where workers scan finishes, idle time shows paid time that was neither on a bundle nor granted. It points leaders at the waits worth granting, but never becomes off-standard by itself.

### 4.4 Edge checks
- **A day of pure downtime** (A = 480, OS = 480): NAM = 0. The day adds nothing to the month's figures, good or bad.
- **Grants above paid minutes** are refused at approval. When attendance later comes in shorter than the approved grants, NAM stops at 0 and the day is listed for the approver to correct.
- **Output without paid time.** A worker sews 400 earned minutes on a day whose attendance record is missing: NAM is 0, the threshold is 0, and all 400 minutes would count as excess. The worker has no reason to want this, since the unrecorded day costs its whole pay. It is an error to find, not a game to prevent: the day is listed, attendance is corrected, and the next rebuild sets the threshold right (DEC-46).
- **An unexplained 30-minute chat** stays in NAM, and efficiency falls, as it should.
- **Statutory breaks for women,** taken at the start or end of the shift, are not in A, so they lower nothing. Taken mid-shift, they are granted.
- **A whole day off-site:** requested and approved under OS-10, which has no cap, and the day drops out.
- **A long wait for work** beyond OS-03's cap is refused above the cap. The leader gives the worker other work, under OS-07 (non-standard assignment) when it has no SAM.
- **A request still waiting at month end** holds up the close until it is approved or refused (§10).

---

## 5. Standards, earned minutes, defects and repair

### 5.1 Formula
```
EM_g  = Σ credits (bundle quantity × SAM in force on the credit's date)
DD    = Σ attributed quantity × SAM of the credit × k_def       booked on the day the inspection's result became final
         to the worker who currently holds the credit
EM_n  = EM_g − DD
Repair credit to the repairer = repaired quantity × the operation's SAM, scanned and timed, counting once QC passes it
```

### 5.2 Worked numbers: Worker A's day (continued)
- 14 side-seam bundles of 20 pieces = 280 pieces → **EM_g = 336.0**.
- QC's inline inspection finds 3 defective pieces from A's side seam of *yesterday*. On the failed inspection line, QC scans the bundle's coupon and attributes the 3 pieces to side seam, responsibility *operator*. The supervisor approves the inspection today → **DD = 3.6**, booked today.
- **EM_n = 332.4.**
- Worker B scans the *Repair* card and the side-seam coupon, repairs the 3 pieces in 9 minutes and scans the coupon again. QC passes the repair → B gets a **repair credit of 3.6**, and the 9 minutes are bundle time in B's side-seam family. Had A repaired them, A's deduction and credit would cancel, and A's 9 minutes would lower A's side-seam efficiency.

### 5.3 Why this form
- **Earned minutes stay pure (DEC-10).** Pieces × SAM, never adjusted for pay. Costing, line efficiency and planning see the real output; pay adjustments live only in the leeway and the threshold.
- **Proportional deduction.** A defect on a 1.80-minute collar costs more than one on a 0.60-minute shoulder join, which matches the value of the work.
- **Only good output counts (DEC-05).** The deduction takes back the defective pieces; the repair credit gives them back to whoever made them good.
  - Repairing your own defect nets to zero, and the time it takes lowers your efficiency. Repair is corrective: the worker who made the defect is expected to repair it.
  - Repairing someone else's earns you the pieces.
  - This matches "only QC-passed output counts", a common practice in Vietnamese factories, and needs no off-standard time for repair.
- **Repairs are scanned like production (DEC-45).** Repair is part of the line's work, not a side record.
  - **It has time.** A repair recorded on a form earned minutes but no time, so its family looked better than it was, and on a mixed day the worker's other families absorbed the repair time. Scanned, it takes its share of the day like any bundle.
  - **Large repairs** are a long bundle, not an awkward form.
  - **One path.** The SAM, the day it counts, the family and line, and the bundle time come from the same rules as every credit. The only new check is that the pieces were cleared for repair: a confirmed inspection, a defect naming its operation, pieces still open.
  - **QC still decides.** A repair counts once QC passes it: the pieces failed once already, so they are rechecked anyway.
  - **No repair SAM.** A repair may take longer or shorter than the operation. Shadow mode measures it, now that repairs are timed, before anyone guesses a factor (OPEN-17). Covering someone else's slow repairs is a floor problem the system makes visible, not one it creates.
- **Defects are attributions on QC's inspections (DEC-42).**
  - **One entry.** QC already records each defect's code and failed quantity in its QMS inspections, for the quality report. A separate IE record would make QC key the same defect twice, and the two counts would drift apart. QC adds what only IE needs, which bundle operation and whose responsibility, on the inspection line it is already filling in.
  - **QC's record, QC's rules.** Attributions follow the inspection: QC's rights, its procedure, its lock when confirmed, its reset to correct. IE only reads them.
  - **Final results only.** A failed inspection waits for supervisor approval; until then its deductions count nothing, so a disputed result never reaches pay.
  - **Attribution is optional.** A defect nobody can trace to a bundle stays QC data. Guessing a worker would be unfair; leaving it out costs no one.
- **Quality analysis stays with QC (DEC-44).** QC already reports defects by code, checkpoint and line in QMS. An IE line rate beside it would give two figures for one line and two arguments about which is right. IE keeps what only IE can say, whose work and in which family, because pay and skill read it; QC gains what bundles add, the real line and the operation.
- **The worker follows the credit (DEC-42).** A supervisor moves a credit to correct who did the work, so the defect goes with it. Earned minutes and the deduction stay together: moving a credit to shed a defect sheds its earned minutes too. Like every figure, it follows while the month is open and freezes at the close.
- **Booked on the day the result became final.** Closed months are never reopened. A defect found next month reduces next month, and an inspection booked in a closed month can no longer be reset or cancelled.
- **SAM versions per method.** A credit uses the version in force on the day the work was done, also when it arrives after its month closed. A change applies to open months only, and no version is dated in a closed month.
  - **Allowed reasons:** a method or specification change, or a proven standard error.
  - **Not a reason:** "the target cannot be reached". It is the change pay can most easily erode.
  - This guards against the ratchet effect: workers holding back effort for fear that the rate will be cut.
- **Master data keeps timeSSD's structure (DEC-38).** Machine types, families, methods and product types, with sections on the capture side. Each piece has a job:
  - **Family on one machine type:** families then carry machine range by construction, which is why the grade needs no machine count (§7.3).
  - **Families by skill that carries over, as a short list** (spec §3.1): a few dozen for the plant, each grouping methods where a worker who does one to standard does the others. Skill is evaluated per family only once a worker reaches 600 minutes in it within 60 days, the leeway runs per family and the grade counts families. Families as fine as methods would rarely reach the volume and would inflate grades; families as coarse as timeSSD's sections would mix hard, easy and automatic work. Difficulty is the family's grade, not the reason for grouping.
  - **Skill-evaluated default from the machine's complexity:** DEC-12 applied once, on the machine, instead of judged family by family; the IE can still override it.
  - **Product type on the style:** reports by kind of garment; a reason for the IE to override a run's ramp when a line makes its first garment of a new kind (§9.4); and history for plateaus when line engineering comes.
  - **Sections:** one ticket per section, so components sewn in parallel carry their own coupons (MES-22).
  - The design review's summary had dropped all of these without a decision. Without the machine type, nothing would tie a family to a machine, and the grade could stop reflecting machine range.

### 5.4 Edge checks
- **More pieces than possible:** an attribution that would take a line above its failed quantity, or a bundle operation above the bundle's quantity, is rejected.
- **Material or cutting defects:** responsibility is not the operator's, so there is no deduction; QC's analysis still counts them on the bundle's line.
- **An untraceable final-audit defect** has no attribution: it stays in QMS's quality report and enters no IE figure.
- **An operation nobody holds a credit for:** the attribution goes to the line. If a supervisor later credits the operation by hand, its worker takes the deduction at the next rebuild.
- **A credit moved after the defect was found:** the deduction moves to the new holder.
- **An inspection waiting for approval** counts nothing yet; once approved, its deductions are booked on that day.
- **Correcting an attribution:** QC resets the inspection, corrects and confirms it again; the figures follow. In a closed month the reset is refused.
- **Automatic-machine work** (buttonholes) is deducted the same way: quality applies to all work.
- **A failed repair** earns nothing and is counted against the repairer as a diagnostic. Its time still counts in the repairer's day. The pieces stay open for another try.
- **A repair scan with nothing cleared** goes to the review list, like an unknown coupon.

---

## 6. Metrics

### 6.1 Formulas

| # | Metric | Formula | Used for |
|---|--------|---------|----------|
| M1 | Efficiency | EM_n ÷ NAM | Worker performance |
| M2 | Incentive efficiency | IM ÷ NAM | The bonus |
| M3 | Overall efficiency | EM_g ÷ A | Line and factory KPI |
| M4 | Line efficiency | Σ EM_g ÷ Σ NAM | Line performance |
| M5 | Off-standard ratio | OS ÷ A | Lost-time analysis |
| M6 | Pace *(diagnostic)* | EM_g ÷ bundle minutes | Standards and methods |
| M7 | Coverage *(diagnostic)* | Bundle minutes ÷ NAM | Scanning discipline |
| M8 | Idle ratio *(diagnostic)* | Idle ÷ A | Waiting, balancing, evidence for grants |

### 6.2 Worked numbers: Worker A's day
Bundle minutes from A's scans = 390, so idle = 480 − 45 − 390 = **45**.

| Metric | Calculation | Result |
|--------|-------------|--------|
| M1 | 332.4 ÷ 435 | **76.4%** |
| M3 | 336.0 ÷ 480 | **70.0%** |
| M5 | 45 ÷ 480 | 9.4% |
| M6 pace | 336.0 ÷ 390 | 86.2% |
| M7 coverage | 390 ÷ 435 | 89.7% |
| M8 idle | 45 ÷ 480 | 9.4% |

**How they relate:** M3 = (EM_g ÷ NAM) × (1 − M5) = 77.2% × (1 − 0.094) = 70.0%. Overall losses split exactly into a performance loss and an off-standard loss.

### 6.3 Why bundle time never touches the bonus: a gaming test
- **Suppose A never scans a finish.** Bundle minutes rise to fill the waits, so pace falls, coverage nears 100% and idle time vanishes.
- **Suppose A scans finishes early,** to look fast. Pace rises and idle time grows.
- **In both cases M1, M2 and A's bonus are unchanged.** The bonus uses paid minutes from attendance, which the worker does not control.

Only the diagnostics move, and low coverage or unusual idle patterns show the scanning problem. That is the principle behind the whole design: **whatever the worker controls (scan times) never enters pay; what enters pay comes from the attended clock and credited output.**

---

## 7. Skill: family efficiency, proven families and the grade

### 7.1 Formula
Per worker-day:
```
share_f  = bundle minutes in family f ÷ all bundle minutes          (all families, evaluated or not)
NAM_f    = NAM × share_f
```
Over the 60-day window:
```
efficiency_f  = (Σ EM_g,f − Σ DD_f) ÷ Σ NAM_f
defect rate_f = defective pieces attributed in f ÷ pieces credited in f
```

**Family result** (data, no approval):
- **Proven** when efficiency_f ≥ `[P 80%]` and defect rate_f ≤ `[P 1.5%]`, with volume ≥ `[P 600]` minutes and credited pieces in the family.
- **Below** when evaluated and under either criterion. Not working in a family keeps its last result.
- **Inactive** after `[P 365]` days without any credits or a grade set by hand: the profile starts again, and the grade returns to G1.

**Grade:** the profile's grade from the proven families; the **approved grade**, which pay reads, is the IE's decision on proposals made at every close while the two differ.

| Grade | Rule |
|-------|------|
| G4 | ≥ 6 proven families, ≥ 2 Grade A |
| G3 | ≥ 4, ≥ 1 Grade A |
| G2 | ≥ 2 |
| G1 | otherwise |

### 7.2 Worked numbers: Worker B's month
B's NAM = 12,480 − 300 = 12,180. For simplicity, every day has the same mix, so the month's shares equal each day's.

| | Hemming | Sleeve setting (new) |
|--|---------|----------------------|
| EM_g | 7,000 × 0.90 = 6,300 | 1,900 × 1.40 = 2,660 |
| DD | 0 | 40 pcs → 56 |
| Bundle minutes | 6,800 | 3,800 |
| Share | 64.15% | 35.85% |
| NAM_f | 7,813.6 | 4,366.4 |
| **Efficiency** | 6,300 ÷ 7,813.6 = **80.6%** | 2,604 ÷ 4,366.4 = **59.6%** |
| Defect rate | 0% | 40 ÷ 1,900 = **2.11%** |
| Result | Proven | Below: still learning, so the leeway continues (§8) |

- **The time split is a redistribution, not a change.** The two families' NAM_f add back to 12,180. Their weighted efficiency is B's overall M1 of 73.1%.
- **Grades:**
  - **A** is proven in Seam join and Hemming, so **G2**.
  - **B** is proven in Hemming only, so **G1**. Once sleeve setting is proven, B's profile reads G2 and a G2 upgrade is proposed at the close.
  - **C** is proven in six families, two of them Grade A, so **G4**. C's buttonhole work counts in output and pay, never in the grade.

### 7.3 Why this form
**Efficiency on the attended clock, not pace (DEC-28).**
- **Pace can be gamed.** Speed per family could be measured as earned minutes ÷ bundle minutes, but the worker controls bundle time. A bundle with a 20-minute standard that takes 20 minutes shows a pace of 200% if the start is scanned 10 minutes late.
- **Sharing available time can't.** With NAM from the attended clock, scans only decide how NAM is shared between families. On a mixed day a late scan moves time from one family to another, and on a day spent in one family it changes nothing:

| Day with NAM 435 | Collar NAM_f | Collar efficiency | Hemming NAM_f | Hemming efficiency |
|------------------|--------------|-------------------|---------------|--------------------|
| As worked (200 and 200 bundle minutes; 180 and 150 net earned) | 217.5 | 82.8% | 217.5 | 69.0% |
| 100 collar minutes left unscanned | 145.0 | 124.1% | 290.0 | 51.7% |

The total stays 435: inflating one family costs another. A worker gains nothing overall, and the 60-day window and minimum volume dilute any one day.

**Why time per family at all.** Splitting by earned minutes instead would give every family the worker's overall efficiency, so strong and weak families could not be told apart. Bundle time gives the split for nothing more than the scans the worker already makes.

**Shares per day.** A day spent in one family is measured exactly whatever the scans say. Only mixed days depend on scan quality.

**Not-skill-evaluated work takes its share.**
- *Worker D:* NAM 12,000; collar setting 4,500 EM in 6,000 bundle minutes; buttonholing 3,400 EM in 4,000 bundle minutes.
- Collar's share is 60%, so NAM_collar = 7,200 and its efficiency is **62.5%**.
- Leaving buttonholing out of the total would have inflated collar setting.

**The IE decides the grade, not each family (DEC-29, revised 2026-12-22).**
- **Control where the money is.** Pay reads the grade. Approving each family for each worker would be hundreds of decisions a month, none of which pays by itself; grade changes are a handful.
- **Why a person at all.** Skill pay is separate from output, so a wrong grade pays directly. The data proposes; the IE, who knows the workers, decides. Practice is the same: factories grade operators by test and by efficiency together.
- **Families are data.** A family is proven or below by the criteria. If the data meets the criteria, nothing else disqualifies the family; what remains to judge is the grade it leads to.
- **Not working in a family is not losing it.** A worker moved to easier operations has been given other work, not lost a skill. Only performing below the criteria lowers a family, and then a person decides whether the grade follows. One bad month never costs a grade unless someone decides it should.
- **Proposed every month, rejected with a reason every time.** A worker who meets the criteria keeps being put forward, so a rejection cannot quietly become permanent; each one is made again, with its reason, and the history shows who decided what and why. That is fairness to the worker and proof for the company.
- **Inactivity** is the only decay: after a year without any work, the profile starts again, as for a new worker. Coming back is graded on new data or by a test.
  - **Why a year:** maternity leave alone is 181 to 184 days. A limit of 180 would send some workers back to G1 for having taken it.
  - **A grade set by hand counts as activity.** Someone tested and graded at the end of a month, before their first scans, would otherwise be reset by that month's close.

**One grade, no levels per family (DEC-29).**
- Practice is one grade per operator, from the operations they can do.
- The four levels per family (I, L, U, O) and the machine-class count added rules without changing who is good at what. Families carry machine diversity by construction: each family belongs to one machine type (DEC-38), so the same kind of work on another machine is another family.

### 7.4 Edge checks
- **Too little volume** (under 600 minutes in the window): no evaluation, nothing changes. A few bundles cannot promote or demote anyone.
- **Only repairs in a family:** the repairs add to the volume and the efficiency, but without credited pieces the defect rate cannot be judged, so the family is not evaluated on them alone.
- **One bad month in a proven family:** the family turns *below*, and a downgrade may be proposed. The IE can reject it, with a reason, and is asked again next month if the data still says so.
- **No work in a family for a year:** the family stays proven; the worker keeps their grade.
- **No work at all for a year:** inactive. The profile starts again and the grade returns to G1.
- **A day with no production** (a whole day of meetings, not granted) gives no family any time. It lowers the bonus, but not skill: it says nothing about skill.
- **The first shadow month:** nobody is proven yet, so everyone is G1 and the leeway applies widely. Nobody is graded by hand at the start: shadow mode gives the data time to propose grades. A grade by hand stays available at any time.

---

## 8. The bonus

### 8.1 Formula
```
LW_f   = (k_learn − 1) × min( EM_g,f this month , allowance left in f )    families not yet proven
θ_day  = max( θ_floor , θ × [ Σ_k s_k r_k + (1 − Σ_k s_k) ] )             lower on ramp days (§9)
TM     = Σ_days θ_day × NAM_day
IM     = EM_n + LW
X      = max(0, IM − TM)                                                   over the month
```

### 8.2 Worked numbers: three workers, one month, no ramp days

| Step | A (steady) | B (learner) | C (floater) |
|------|------------|-------------|-------------|
| Paid A | 12,480 + 1,200 OT = **13,680** | **12,480** | **12,480** |
| Grants OS | 400 (waiting 150, breakdown 250) | 300 (material 200, meeting 100) | 250 (waiting 150, breakdown 100) |
| **NAM** | **13,280** | **12,180** | **12,230** |
| Work | Side seam: 7,800 pcs normal + 950 pcs OT × 1.20 | Hemming 7,000 × 0.90; sleeve setting 1,900 × 1.40 | Collar 1,500 × 1.80; placket 1,600 × 1.60; buttonhole 1,200 × 1.70; sleeve 700 × 1.40 |
| **EM_g** | **10,500** | **8,960** | **8,280** |
| DD | 30 × 1.20 = 36 | 40 × 1.40 = 56 | 10 × 1.80 = 18 |
| **EM_n** | **10,464** | **8,904** | **8,262** |
| M1 | 78.8% | 73.1% | 67.6% |
| LW | 0 (proven) | 0.20 × min(2,660, 2,400) = **480** | 0 |
| **IM** | **10,464** | **9,384** | **8,262** |
| TM = 0.70 × NAM | 9,296 | 8,526 | 8,561 |
| **X** | **1,168** | **858** | **0** (299 short) |
| Grade (skill) | G2 | G1 | G4 |

- **Overtime is not split out.** A's 1,200 overtime minutes add to paid time and the 1,140 overtime earned minutes to output; the month is computed as a whole.
- **Without the leeway,** B's X would be 8,904 − 8,526 = **378**. With it, **858**. That is the support that makes taking on a new family worth B's while.
- **C produces nothing above the threshold** because of constant moves, yet holds the highest grade. Separating skill from the bonus serves C well: a skill pay by grade rewards versatility whatever the month's output. In v0.6, C's skill earned nothing unless C also beat the threshold.

### 8.3 Why this form
- **Individual, on output over the attended clock (DEC-01, DEC-02).** Each worker's figures depend only on their own good output and their own accountable time.
- **A reachable threshold, linear above it, monthly.** One bad day does not erase a good month, and nothing is summed per day:
  - a two-day month with IM 250 and 450 and NAM 480 each day gives TM 672 and X 28;
  - summing daily excesses would give 114.
  - Daily calculation is also what invites ticket holding in paper systems.
- **The threshold scales with NAM.** Granted stops lower the bar automatically: C's threshold is 8,561, not a fixed number.
- **No skill multiplier (DEC-30).** X is output alone. Skill is certified separately, and payroll decides whether skill pays and how. Paying skill both as a skill pay and through a multiplier would pay for the same thing twice.
- **One leeway factor, one cap (DEC-07).**
  - **The factor** credits 20% extra on the first 2,400 earned minutes in a family the worker has not yet proven. The cap counts across months and never resets.
  - **One factor replaces** factors by level (I 1.25, L 1.10) and caps by grade. The level distinction stopped mattering once levels became a single result per family.
  - **The cap is in earned minutes, not hours,** so it never depends on how time is split between families.

### 8.4 Edge checks
- **Below threshold:** X = 0, never negative. A bad month costs the bonus, never base pay.
- **Proving a family:** the leeway stops from the next month, with no approval: it is an allowance for learning, and the data shows the learning is done.
- **The cap carries over:** 2,000 minutes used last month leaves 400. At 1,500 earned minutes this month, the leeway is 0.20 × 400 = **80**.
- **Not-skill-evaluated families** get no leeway: there is nothing to learn on an automatic machine.

---

## 9. New styles: ramp-up

### 9.1 Formula
```
Production run   one style on one line, continuing across ≤ [P 2] production days without it
Difficulty       the style's class R1–R3, set by the IE (default R1)
Familiarity      made on this line within [P 90] days → no ramp;
                 else one class lower per earlier run of the style on this line within [P 365] days
Start            runs within [P 90] days of the IE start date → no ramp, unless the IE overrides
r(d)             R1 0.75 → 0.90; R2 0.500 → 0.6875 → 0.875; R3 0.40 → 0.55 → 0.70 → 0.85 → 0.95; then 1
θ_day            θ lowered by the share of the day's output on ramping runs (§8.1)
```

### 9.2 Worked numbers
θ_day for a full day on an R2 run (θ = 0.70):

| Ramp day | r(d) | θ_day |
|----------|------|-------|
| 1 | 0.500 | **35.0%** |
| 2 | 0.6875 | **48.1%** |
| 3 | 0.875 | **61.3%** |
| 4+ | 1.00 | **70.0%** |

- **Half a day on the new style on day 1:** θ_day = 0.70 × (0.5 × 0.5 + 0.5) = **52.5%**.
- **R3, day 1:** 0.70 × 0.40 = 28%, so the floor applies: **30%**.

**A month with two R2 changeovers.** One worker, NAM 465 a day, performing at 79% normally and at 40%, 55% and 70% on the six ramp days:

| | Normal month | Two changeovers, flat threshold | Two changeovers, ramp threshold |
|--|--------------|--------------------------------|--------------------------------|
| IM | 9,551.1 | 8,881.5 | 8,881.5 |
| TM | 8,463.0 | 8,463.0 | 7,852.7 |
| **X** | **1,088.1** | **418.5** (−61.5%) | **1,028.8** (94.6% of normal) |

A worker who performs at the curve keeps about 95% of a normal month's bonus. Beating the curve still pays more.

**Familiarity.** Line 1 runs style S, an R2 style, for the first time: R2, a day-1 bar of **35.0%**. It comes back 60 days after its last production day: no ramp, **70.0%**. It comes back after 120 days, with that one earlier run in the year: R1, **52.5%**. It comes back after more than a year: R2 again.

**What the ramp is worth, and why returns get less.** For a worker on the run all day with NAM 465, the ramp lowers the month's threshold by Σ (θ − θ_day) × NAM over the ramp days:

| Run of an R3 style | Curve | Day-by-day bar | Threshold lowered by |
|--------------------|-------|----------------|----------------------|
| First on the line, or after more than a year | R3 | 30.0%, 38.5%, 49.0%, 59.5%, 66.5% | **495.2** minutes |
| Return, one earlier run in the year | R2 | 35.0%, 48.1%, 61.3% | **305.2** minutes |
| Return, two earlier runs in the year | R1 | 52.5%, 63.0% | **113.9** minutes |
| Within 90 days, or three earlier runs in the year | none | 70.0% | **0** |

Under the earlier rule every return after 90 days got the full 495.2 minutes, however often the line had made the style.

### 9.3 Why this form
- **Practice** is a lower threshold for the first days of a new style, from the factory's own learning curves, set by the IE. That is this rule.
- **Two separate questions** (DEC-13, amended 2026-12-15):
  - **How hard is the style?** The IE knows, so the class sits on the style: R1 for construction the plant handles routinely, R2 for new construction, R3 for hard construction or difficult fabric.
  - **How well does this line know it?** The line's own runs answer that, so the system works it out: nobody has to remember when a line last made a style.
- **A line relearns faster than it learned.** Under the earlier rule a hard style returning after more than 90 days got its full ramp every time, however often the line had made it. That overstated the ramp and gave away threshold minutes (§9.2). Each earlier run in the last year now takes the class down one step; a year without the style resets it. The research cites first-run curves only (Research Findings item 8): the steps are the factory's judgement, and shadow mode checks them, since every run is labelled *new*, *return* or *repeat* and returns can be compared on their own.
- **Kept simple.**
  - The familiarity score of v0.6 (the share of the style's standard minutes the line had run in 90 days) needed per-line method history and a scoring rule. The bands need only the dates of the line's runs of the style.
  - The count looks at runs, not days, so a long run and a short one weigh the same. The run break (2 production days) already keeps one stretch of production as one run.
- **The start.** On the IE start date the system knows none of the lines' earlier production, so it cannot tell a return from a first run. Runs that start in the first 90 days get no ramp, and the IE overrides the runs of styles that are really new to a line. A ramp given by mistake would lower thresholds; a missing one is put right by one override.
- **Late credits keep the days the work was done.** A scan from the last day of a closed month is booked on the first day of the open month, but it belongs to the run of the day it was sewn. Counting it on the 1st would create a production day that never happened and could start a run or shift its day numbers (DEC-41).
- **Fixed curves, adjusted by the IE.** A report shows each finished run's observed efficiency against its curve. The IE adjusts curves by dating new parameter versions. Automatic fitting would let the curves drift without anyone deciding.
- **Leeway and ramp stack without double counting.** The leeway corrects a worker's unfamiliarity with a family; the ramp corrects a style's newness for everyone. Each is tuned on data that excludes the other's cause.

| Worker performing as expected | Established style | New R2 style, day 1 (bar 35%) |
|-------------------------------|-------------------|-------------------------------|
| Proven | 80% against a 70% bar: **+10 points** | 40% against 35%: **+5 points** |
| Learner (factor 1.20) | 58.3% × 1.20 = 70%: **at the bar** | 29.2% × 1.20 = 35%: **at the bar** |

### 9.4 Edge checks
- **A colour or size variant of the same style:** the same run.
- **A new version of the style's OB:** the same run. A new SAM is not a new style.
- **The same style on a line that never ran it:** a new run, with the style's class. Familiarity is per line.
- **A difficult variant of a familiar style:** the IE overrides the run's class, with a reason. Overrides are reported per line and month.
- **A line's first garment of a new kind** (a new product type), for a style the plant handles routinely elsewhere: the style's class is about the style, not the line, so the IE overrides the run, with that reason.
- **A style made on a line every two months:** always within 90 days of its last run, so never a ramp after its first run.
- **A late scan from a run's last day:** it counts at that day's r, booked in the open month; no new run day appears.
- **Changeover setup time** (machines, attachments) is granted under OS-09. It is separate from the ramp.

**What a changeover gives away.** The ramp allowance, (θ − θ_day) × NAM, for a line of 30 workers with 480 minutes each on a new R2 style:

| Run day | θ_day | Minutes given away |
|---------|-------|--------------------|
| 1 | 35.0% | 5,040 |
| 2 | 48.1% | 3,150 |
| 3 | 61.3% | 1,260 |
| **Total** | | **9,450** |

It is reported per run, line and style, and enters no pay figure. A curve that gives away more than lines need shows up here beside the observed efficiency of its runs.

---

## 10. Periods, close and payroll

### 10.1 What happens at month end
1. **Attendance** for the month is complete, and **every grant request** for the month is approved or refused.
2. **The IE closes the period.** Open review items are listed but do not block it.
3. **The close** makes the worker-days and monthly records final. It evaluates the families and proposes grade changes for the IE to decide in the new month.
4. **Payroll reads** each worker's closed record: X, the approved grade, and the figures behind them. It decides what to pay.

### 10.2 Why this form
- **Data problems never block pay (DEC-33).** A forgotten scan, a conflict or a late upload makes a figure less complete, but it never holds up the close or payroll.
  - Unresolved items are reported and left uncredited, which gives every worker a reason to scan.
  - Anything that arrives late is booked in the open month, as a late defect is.
- **Waiting grant requests are different** (2026-12-18). They are management's own decisions, a click each, and a request decided after the close could never count. They hold up the close.
- **No reopening.** Payroll has used the figures. A correction lands in the next month, like everything else that arrives late.
- **A start date per company, and months without gaps (DEC-40).** Months exist only from the day IE starts, one after another. A terminal whose clock was wrong cannot open a stray month years back, which would otherwise become the "first open month" every late scan is booked into. Credits from before the start, test data included, stay outside IE.
- **Shadow mode first (DEC-16).** Everything is computed but nothing is payable, for a calibration period. It:
  - builds skill history;
  - lets scanning settle;
  - gives the data to set the threshold, the leeway, the criteria and the curves;
  - shows management the bonus volume before it costs anything.

---

## 11. Line reconciliation

| | A | B | C | **Σ** |
|--|---|---|---|-------|
| Paid A | 13,680 | 12,480 | 12,480 | **38,640** |
| OS | 400 | 300 | 250 | **950** |
| NAM | 13,280 | 12,180 | 12,230 | **37,690** |
| EM_g | 10,500 | 8,960 | 8,280 | **27,740** |
| DD | 36 | 56 | 18 | **110** |
| EM_n | 10,464 | 8,904 | 8,262 | **27,630** |

| Metric | Calculation | Result |
|--------|-------------|--------|
| Line efficiency M4 (gross) | 27,740 ÷ 37,690 | **73.6%** |
| Workers' pooled M1 (net) | 27,630 ÷ 37,690 | **73.3%** |
| Overall M3 | 27,740 ÷ 38,640 | **71.8%** |
| Off-standard ratio M5 | 950 ÷ 38,640 | **2.46%** |
| Check | 73.6% × (1 − 0.0246) | **71.8%** ✔ |

The gap between line and pooled worker efficiency is exactly the 110 deducted minutes. The line did produce those pieces, but each worker is accountable for their own defects.

---

## 12. Who is protected from what

| Risk | Protected party | Mechanism |
|------|-----------------|-----------|
| Breakdown, material shortage, power cut | Worker | Grants (§4) |
| Waiting for work | Worker | Grant OS-03, with idle time as evidence |
| Samples, training, off-site days | Worker | Approved grants under codes without a cap |
| Moved to an unfamiliar family | Worker | Learner leeway (§8) |
| A new style for the whole line | Worker | Ramp threshold (§9) |
| A forgotten finish or a scan problem | Worker | Pay never uses bundle time; the review list for credits |
| An unfair SAM | Worker | Amendment rules; ratchet guarded |
| Unpredictable earnings | Worker | Reachable threshold, linear, monthly |
| Versatility that does not show in output | Worker | Grade reported for skill pay |
| Paying for defective work | Company | Deduction; repair credit only when QC passes it |
| Losing a grade for being given other work | Worker | Not working in a family never lowers it |
| A grade held back without reason | Worker | Proposed every month while the data supports it; each rejection gives its reason |
| Gaming with scan times | Company | Pay and skill on the attended clock; scans only share time |
| Generous grants | Company | Approval by production management, within paid minutes and the codes' caps; monthly audit by requester and approver |
| A wrong grade | Company | The IE decides every grade change |
| Fake quantities | Company | One worker per bundle operation, whole quantity |
| Untested parameters | Both | Shadow mode |
| Hidden waiting and line problems | Both | Idle time, lost time by code |
| Data problems holding up pay | Both | Review list never blocks the close |

---

## 13. What can and cannot be gamed

| Action | Effect |
|--------|--------|
| Scanning starts late or finishes early | Pace and idle time move. Bonus unchanged. Skill: time moves between families on mixed days, never in total. |
| Not scanning finishes | Idle time hidden, pace lower. Bonus and skill unchanged on single-family days. |
| Scanning a coupon for work not done | Someone else's scan conflicts, which puts it on the review list. Defects found later fall on the scanner. |
| Moving a credit to shed a defect | The defect moves with the credit, and so do its earned minutes. Nothing is gained. |
| Not scanning work done | No credit for it. The worker loses. |
| A repair scan for pieces not cleared | Review list. Clearance comes from QC's inspection, not from the worker. |
| Avoiding hard families to keep a grade | Nothing to gain: not working in a family never lowers it, and only proven work raises the grade. |
| Asking leaders for generous grants | Leaders only request. Production management approves, within paid minutes and the codes' caps, and the audit shows requests and approvals by person. |
| Holding work back for a better day | Pointless: the month is computed as a whole. |

---

## 14. Alternatives considered and why they were set aside

| Alternative | Why not |
|-------------|---------|
| One MO per bundle (v0.6, fit-gap) | Thousands of MOs, each with stock and journal entries; Odoo work-order behaviour to work around; no example in practice |
| Single scan only, no finish | Idle time invisible; bundle time includes waits. Kept as the fallback when a finish is missing. |
| Start and finish both required | Twice the scanning burden for every bundle; a forgotten finish would need rules and exceptions |
| Pauses with reasons (v0.6 channel 1) | Overlap rules, approvals and automatic pauses; grants cover the same cases more simply |
| Skill from pace (spec v1.0) | The worker controls bundle time, so pace can be gamed |
| Splitting time by earned minutes | Every family would show the worker's overall efficiency |
| Working minutes from the day's first and last scan (considered 2026-12-23) | It would free IE from attendance, but the worker chooses when to scan: with 360 earned minutes, a day shortened from 480 to 450 minutes nearly doubles its excess, from 24 to 45. Shortening attendance instead costs the worker pay (DEC-46) |
| Bundle time cut to attendance intervals (v0.6 option B) | Interval arithmetic, a calendar fallback and an exception, only to refine shares that calendar breaks already handle |
| A hard 60-minute grant cap | Made long non-production work impossible to protect. Caps per code keep a cap where it states policy |
| Grants approved by entry, with limits by role (v1.1 until 2026-12-18) | A leader could change a manager's grant and the limit counted only leaders' grants; minutes that become money were decided without anyone above the line |
| IE confirmation of each family, a two-strike downgrade and a lapse after 180 days without work in a family (v1.1 until 2026-12-22) | Hundreds of decisions without pay at stake, and a worker given other work lost what they could still do. The IE decides the grade instead |
| Repairs recorded on a form (v1.1 2026-12-21 to 2026-12-22) | Repairs earned minutes without time, which distorted family efficiency; large repairs fitted badly. Scanned like production instead |
| A separate repair SAM | A guess before any data; shadow mode measures repair time first (OPEN-17) |
| Grades set by hand at the start | Not needed: shadow mode gives the data time; a grade by hand stays available |
| Four levels per family (ILUO) and tiers by machine class | More rules without better answers; families imply machine diversity, since each belongs to one machine type |
| No machine types or product types (the design review's summary) | Nothing would tie a family to a machine, so the grade could stop reflecting machine range; reports, ramp overrides and later plateaus need the product type. Restored (DEC-38) |
| A skill multiplier on the bonus | Pays skill twice once skill pay exists; hid floaters' skill when their output was low |
| Familiarity score and automatic fitting of ramp curves (v0.6) | Per-line method history and a scoring rule for an outcome the familiarity bands give. A score of how much of a style's construction a line already knows may later be reported beside the IE's class, before it ever decides anything |
| The full class on every return after 90 days (v1.1 until 2026-12-15) | Overstated the ramp for styles a line makes several times a year: a line relearns faster than it learns |
| Entering the lines' earlier runs by hand at the start | Work for the IE whose effect fades within weeks; the 90-day start window and overrides cover it |
| Exceptions that block the close | Bad data would hold up everyone's pay |
| IE's own defect records, entered by QC (v1.1 until 2026-12-18) | QC would key each defect twice, in its inspection and in IE, and the two counts would drift apart |
| Attribution fixed at entry (v1.1 until 2026-12-18) | A credit corrected by a supervisor would leave its defect with the wrong worker |
| Leeway factors by level and caps by grade | One factor and one cap do the job, and are easier to explain |
| A team or line scheme | Simpler capture, but no individual skill data; kept as a later option (OPEN-10) |

---

## 15. What to watch in shadow mode and after go-live

1. **Scanning discipline.** Coverage and the share of bundles with a finish, by line. Review-list volume and how quickly supervisors clear it.
2. **Grants.** By code, line, requester and approver, against idle time. Many grants without idle, or idle without grants, both need a look. Refused requests by requester; long grants by code, to decide which codes need a cap and at what.
3. **Threshold reachability.** The share of graded workers with X > 0 in a normal month.
4. **Leeway sizing.** Whether the leeway roughly offsets the learning loss, without becoming a windfall.
5. **Ramp curves.** Observed curves against the classes, separately for new runs, returns and repeats, so the steps for returns can be checked; the class mix and overrides per line.
6. **Skill.** Grade proposals against what the IE and leaders know of the workers; approvals, rejections and their reasons; how grades settle over the first months.
7. **SAM accuracy.** Pace by family and operation in the first months.
8. **Defect attribution.** Disputes mean QC's operation coding or the defect codes need attention.
9. **Repair time.** Repair pace against the SAM by operation, and who repairs whose defects (OPEN-17).

---

## Change log

| Version | Date | Change |
|---------|------|--------|
| 0.1–0.6 | 2026-10-13 to 2026-10-19 | See `Archive/IE_Framework_Rationale_v0.6.md`. |
| 1.1 | 2026-12-11 | Rewritten for spec v1.1:<br>• capture with bundles under the MO, start and optional finish scans, offline rules;<br>• paid minutes from attendance, grants with limits by role, idle time as evidence;<br>• repair credit;<br>• skill as family efficiency on the attended clock, with the gaming test, IE-confirmed upgrades and one grade;<br>• bonus with one leeway and no multiplier, including C's case;<br>• ramp class on the style with the repeat rule;<br>• close that never blocks;<br>• alternatives and watch list updated.<br>Figures checked by script. |
| 1.1 | 2026-12-12 | Master data restored (spec DEC-38): why each family sits on one machine type, the skill-evaluated default, product types and sections (§2.1, §5.3, §7.3, §14). |
| 1.1 | 2026-12-15 | Spec DEC-13 amended, DEC-40, DEC-41: the ramp as difficulty and familiarity, with the relearning reason, the worth of the ramp per run, the start window and late credits (§1, §9.1–9.4); late scans and SAM by the day the work was done (§3.4, §5.3); product type no longer tied to R3 (§5.3, §14); the start date and months without gaps (§10.2); alternatives and the watch list updated (§14, §15). Figures checked by script. |
| 1.1 | 2026-12-18 | Spec DEC-31 revised (Peter): grants requested by line leaders and approved by production management, only approved grants counting, the paid-minutes check and caps per code instead of limits by role; waiting requests hold up the close (DEC-33). Symbols, §1, §3.2, §3.4, §4.1–4.4, §10.1–10.2, §12, §13, §14 and §15 updated. No figures change. |
| 1.1 | 2026-12-18 (QC attributions) | Spec DEC-42 (Peter): defects as attributions on QC's inspections, the worker the credit's current holder, booking on the day the result became final. §5.1–5.4 rewritten for them (one entry, QC's rules, final results only, optional attribution, the worker following the credit), §13 (moving a credit to shed a defect), §14 (IE's own defect records and attribution at entry set aside). No figures change. |
| 1.1 | 2026-12-16 | §5.3: why families group skill that carries over and stay a short list (spec §3.1, 2026-12-16). |
| 1.1 | 2026-12-22 | Spec DEC-44 (Peter): §5.3 gains why quality analysis stays with QC; §5.4's material defects are counted in QC's analysis, not in an IE line rate. |
| 1.1 | 2026-12-22 (skill and repairs) | Spec DEC-29 revised and DEC-45 (Peter): §7 rewritten (families proven or below as data; the IE decides the grade on proposals made every month, rejections with reasons; no lapse per family; inactivity; no grades by hand at the start); §5 repairs scanned and timed, why, and their edge checks; §1, §2, §8 (leeway on families not yet proven, stopping the next month), §10, §12–15 carried through. |
| 1.1 | 2026-12-23 | Spec §9.7 (Peter): §7, inactivity after 365 days, why a year, and why a grade by hand counts as activity. |
| 1.1 | 2026-12-23 (before the bonus) | Spec DEC-46 (Peter): §4.4, output without paid time; §14, working minutes from scans considered and set aside; the ramp section gains what a changeover gives away. |

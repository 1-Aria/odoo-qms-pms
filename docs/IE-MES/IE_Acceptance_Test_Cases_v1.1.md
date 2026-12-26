# IE Module — Acceptance Test Cases

**Version:** v1.1 · 2026-12-11
**Based on:** `IE_Business_Logic_Spec_v1.1.md` (the rules), `IE_Framework_Rationale_v1.1.md` (the worked numbers), `MES_Specification_v0.1.md` (capture) and `IE_Module_Function_Map_v1.1.md` (the scope).
**Supersedes:** `Archive/IE_Acceptance_Test_Cases_v0.3.md`, kept as history. Appendix A maps every v0.3 case.
**Companion:** `ie_reference_calc_v1.py`, the reference calculator that computes and checks every calculated case. It replaces `Archive/ie_reference_calc.py`, which is kept as history with v0.3.
**Purpose:** The rules turned into input → expected-output cases. **The Odoo implementation is correct when it reproduces them.** If this document and the spec disagree, the spec wins and this document is corrected.

---

## How to use this document

**Case format:** an ID, the spec sections it tests, a type, a priority, then *Given → Then*.

| Type | Meaning |
|------|---------|
| **Calc** | Numeric. The expected values are computed and checked by `ie_reference_calc_v1.py`. |
| **Rule** | Behaviour: what the system allows, refuses, records or lists. Checked by a functional test, or by hand. Some rule cases also have checks in the calculator. |
| ⚠ **Provisional** | Depends on an item not yet decided. The expected result follows the current spec and may change. |

| Priority | Meaning | Cases |
|----------|---------|-------|
| **P1** | Capture, the core pay chain, skill evaluation and the close. **Must pass before the IE start date on production.** | 29 |
| **P2** | Edge cases, the rest of skill and ramps, the payroll refusal. **Must pass before a bonus is paid.** | 42 |

P1 checklist:
- **Capture:** TC-CAP-01, 03, 05, 10
- **Time:** TC-TA-01, 02, 03, 05, 06
- **Earned minutes and SAM:** TC-EM-01, 03, 06, 07, 10, 11
- **Metrics:** TC-MET-01
- **Skill:** TC-SK-01, 02, 08
- **Bonus:** TC-INC-01, 02, 03, 04, 07, 09, 13
- **Ramps:** TC-CO-01
- **Periods and payroll:** TC-PER-01, TC-PAY-01

**Running the reference calculator:**
```
python3 ie_reference_calc_v1.py                                        # all calculated cases
python3 ie_reference_calc_v1.py --doc IE_Acceptance_Test_Cases_v1.1.md  # also checks this document shows the same values
```

**Conventions**
1. **Parameters:** every case uses parameter set **P1** (fixture F4), the spec's starting values (spec §12). A case that uses another value says so.
2. **Precision:** full precision in calculations, rounding for display. A result passes when it rounds to the value shown, within half a unit of the last digit.
3. **Times** are local factory times (UTC+7) on the terminal's corrected clock.
4. **A period** is one calendar month. The fixture month has 26 working days of 480 paid minutes.
5. **Changes:** when a rule changes, the spec, the rationale, this document and the calculator change in the same batch.

---

## Common fixtures

### F1 · Style PS-01 (polo shirt), sewing OB

| # | Operation | Family | Grade | Skill-evaluated | SAM |
|---|-----------|--------|-------|-----------------|-----|
| 1 | Placket attach | Placket setting | A | yes | 1.60 |
| 2 | Shoulder join | Seam join | C | yes | 0.60 |
| 3 | Collar attach | Collar setting | A | yes | 1.80 |
| 4 | Sleeve attach | Sleeve setting | B | yes | 1.40 |
| 5 | Side seam | Seam join | C | yes | 1.20 |
| 6 | Sleeve hem | Hemming | C | yes | 0.90 |
| 7 | Bottom hem | Hemming | C | yes | 0.80 |
| 8 | Buttonhole and button sew | Buttonholing | – | **no** (automatic) | 1.70 |
| | **Garment SAM** | | | | **10.00** |

The grades follow from the families' scores (TC-SK-15).

### F2 · Line 1 and its calendar
30 workers. Working hours 08:00–12:00 and 13:00–17:00, with lunch 12:00–13:00 unpaid: **480** paid minutes a normal day.

### F3 · Workers

| Worker | Proven at the period's start | Approved grade |
|--------|---------------------------------|-------|
| A, steady | Seam join, Hemming (both Grade C) | G1 |
| B, learner | Hemming. Sleeve setting not proven, with no earlier earned minutes in it | G1 |
| C, floater | Placket, Collar, Sleeve, Pocket, Cuff setting, Hemming (2 Grade A). Also runs the buttonhole machine (not skill-evaluated) | G4 |

### F4 · Parameter set P1 (spec §12)

| Parameter | Value | Parameter | Value |
|-----------|-------|-----------|-------|
| θ, θ_floor | 0.70, 0.30 | k_def | 1.0 |
| Family grade A; C | H + J ≥ 5 and Q ≥ 2; H + J ≤ 3 | Efficiency criterion, defect-rate limit | 80%, 1.5% |
| Minimum volume, window | 600 minutes, 60 days | Inactivity | 365 days without credits or a grade by hand |
| Grades | G4 ≥ 6 (≥ 2 A); G3 ≥ 4 (≥ 1 A); G2 ≥ 2 (≥ 1 B or A) | Ramp curves R1 / R2 / R3 | 0.75, 0.90 / 0.500, 0.6875, 0.875 / 0.40, 0.55, 0.70, 0.85, 0.95 |
| Repeat window, return window, run break | 90 days, 365 days, 2 production days | Bundle-time cap, combined-scan gap | 3 × standard, 2 min |
| Repeat-scan window, undo window | 30 s, 60 s | Grant caps per code | none at the start; TC-TA-08 sets 120 on OS-03 |
| Terminal idle time (company default) | 2 h | | |

---

## Coverage index

| Area | Cases | Function map |
|------|-------|--------------|
| 1. Capture | TC-CAP-01 … 10 | 5.1–5.4 |
| 2. Time | TC-TA-01 … 09 | 5.5, 5.7, 6.1, 7.6, 8.9, 10.2 |
| 3. Earned minutes, defects, repair, SAM | TC-EM-01 … 11 | 2.2, 2.3, 5.6, 6.2, 7.5 |
| 4. Metrics | TC-MET-01 … 03 | 6.3, 8.10 |
| 5. Skill | TC-SK-01 … 16 | 1.4, 6.4, 6.5, 7.7, 8.11 |
| 6. Bonus | TC-INC-01 … 04, 07 … 10, 13 | 6.7, 6.8, 7.1, 7.3 |
| 7. Runs and ramps | TC-CO-01 … 08 | 4.5, 4.8, 8.8 |
| 8. Periods and payroll | TC-PER-01 … 03, TC-PAY-01 … 02 | 7.8, 10.1–10.3 |

---

## 1. Capture

### TC-CAP-01 · Start and finish scans; credits do not depend on the finish
**Spec:** §4.2, §9.2 · **Type:** Calc · **Priority:** P1
- **Given:** Worker A, side-seam bundles of 20 pieces (standard 20 × 1.20 = 24.0 minutes each).
  - 08:02: start bundle 101.
  - 08:27: finish bundle 101.
  - 08:28: start bundle 102.
  - A finishes bundle 102 at 08:51 but does not scan the finish.
  - 09:11: start bundle 103.
- **Then:**
  - Each start credits **24.0**; three bundles credit **72.0**, with or without finish scans.
  - Bundle 101: **25** minutes.
  - Bundle 102 without a finish: 08:28–09:11 = **43** minutes, under the cap of 72.
  - Variant, with a finish scanned at 08:51: bundle 102 = **23** minutes, and the **20**-minute gap to 09:11 is idle time.

### TC-CAP-02 · Repeats and scans after a finish
**Spec:** §4.2, §4.3 · **Type:** Rule · **Priority:** P2
- **Given / Then:**
  - A scans a coupon at 08:02:00, and again at 08:02:10 → the second scan is ignored as a double scan (within 30 s).
  - The same coupon again at 08:02:45 → **finish**.
  - Any later scan of that coupon by A → ignored. There is no resume.

### TC-CAP-03 · Two workers, one coupon, offline terminals
**Spec:** §4.3, MES §6 · **Type:** Rule · **Priority:** P1
- **Given:**
  - X scans coupon *bundle 205 · op 5* at 09:00 on terminal 1, which is offline.
  - Y scans the same coupon at 09:05 on terminal 2, which is online.
  - Terminal 1 syncs at 11:00.
- **Then:**
  - At 09:05, Y is credited.
  - At 11:00, the credit moves to X, the earlier scan, and Y's scan goes to the review list.
  - Both scans are kept with what Odoo did with each.

### TC-CAP-04 · Undo of the last scan
**Spec:** §4.2, MES-12 · **Type:** Rule · **Priority:** P2
- **Given:** A scans the neighbouring coupon (op 4 instead of op 5) at 10:00:00, sees "Sleeve attach" on the screen, and presses Undo.
- **Then:**
  - **Undo at 10:00:40:** the scan is dropped, with its credit. The worker who does op 4 later is credited normally, and nothing goes to the review list.
  - **Undo at 10:01:15** (past 60 s): not offered. The scan stands, and a later conflicting scan goes to the review list.
  - **Only the last scan** on the terminal can be undone, and only on that terminal.

### TC-CAP-05 · Unscanned operations and credits set by hand
**Spec:** §4.4, §4.5 · **Type:** Rule · **Priority:** P1
- **Given:** Bundle 310's operation 8 is credited, the last OB operation, but operation 4 never was.
- **Then:**
  - Operation 4 appears on the review list.
  - A supervisor credits it by hand to worker Z on 14 November.
    - The credit is dated **14 November**, the day it is entered, and has no bundle time.
    - It records the supervisor and the time.
  - An item left open at the close stays uncredited and is reported. The close is not blocked.

### TC-CAP-06 · A scan that arrives after its month closed
**Spec:** §4.3, §11.3, DEC-41 · **Type:** Rule · **Priority:** P2
- **Given:** A terminal offline since 31 October syncs on 3 November, after October closed. One scan is dated 31 October 16:20.
- **Then:**
  - Its credit date stays **31 October**. It is booked on **1 November** and counts in November's figures.
  - It uses the SAM in force on 31 October (TC-EM-07) and adds no production day to any run (TC-CO-07).
  - October's figures do not change.

### TC-CAP-07 · Combined operations at one station
**Spec:** §9.2 · **Type:** Calc · **Priority:** P2
- **Given:** A worker starts sleeve hem and bottom hem of one 20-piece bundle within 2 minutes, and their next start comes 38 minutes after the first.
- **Then:**
  - The group's standard = 18 + 16 = **34.0** minutes.
  - Its 38 minutes are split **20.1** (sleeve hem) and **17.9** (bottom hem).

### TC-CAP-08 · The cap, overnight, and lunch
**Spec:** §9.2 · **Type:** Calc · **Priority:** P2
- **Given:**
  - (a) A side-seam bundle (standard 24) started at 16:50, with no finish; the worker's next start is 07:35 the next morning.
  - (b) A bundle started at 11:50 and finished at 13:10.
- **Then:**
  - (a) Elapsed **885** minutes. The cap is 3 × 24 = **72.0**, so **72.0** count, on the start day; the rest shows as idle time.
  - (b) 80 minutes elapsed, less the 60-minute lunch, = **20**.

### TC-CAP-09 · Identity on a terminal used by one person
**Spec:** MES §5.1, MES-11 · **Type:** Rule · **Priority:** P2
- **Given:** a terminal with the default idle time of 2 h.
- **Then:**
  - A badges at 07:28 and scans coupons all morning → each scan is A's.
  - No scan between 12:00 and 14:05 → at 14:00 (2 h) the identity clears. The next coupon is refused with "Scan your badge first".
  - The identity also clears at the day change.
  - B badging at any time replaces A.

### TC-CAP-10 · Terminal used by several people: badge, then coupons
**Spec:** §4.2, MES §5.1, MES-04 · **Type:** Rule · **Priority:** P1
- **Given:** a terminal with an idle time of 2 minutes.
- **Then:**
  - A coupon with no worker identified → "Scan your badge first", and nothing is saved.
  - A badges, then scans two coupons within a minute → both saved as A's: the identity does not clear after a coupon.
  - B badges → B replaces A at once; B's coupons are B's.
  - Nothing scanned for 2 minutes → the identity clears; the next coupon gets "Scan your badge first".
  - Every confirmation shows the identified worker's name.

---

## 2. Time

### TC-TA-01 · A normal day with two grants
**Spec:** §5.2, §5.3 · **Type:** Calc · **Priority:** P1
- **Given:** A = 480. The leader requests 25 minutes OS-01 (breakdown) and 20 minutes OS-03 (waiting for work) for worker A; the grant approver approves both. Neither code has a cap.
- **Then:** OS = **45**, NAM = **435**. Both grants record code, minutes, note, the requester, and the approver with the time of approval.

### TC-TA-02 · A day of pure downtime
**Spec:** §5.2 · **Type:** Calc · **Priority:** P1
- **Given:** A = 480. 480 minutes OS-04 (power outage), which has no cap, are requested and approved: the day's paid minutes allow them.
- **Then:** NAM = **0**. The day adds nothing to the month's numerator or denominator, and its threshold is 0.

### TC-TA-03 · Request and approval
**Spec:** §5.2, DEC-31 · **Type:** Calc + Rule · **Priority:** P1
- **Given:** A = 480. The leader requests 30 minutes OS-02 (material wait) for worker A.
- **Then:**
  - **While it waits** it counts nothing: NAM = **480**. The leader can change it or withdraw it.
  - **Refused** by the approver with a reason: still NAM = **480**. The refusal records the approver, the time and the reason.
  - **Requested again at 40 and approved:** NAM = **440**. The approved grant is **locked**: the leader can neither change nor delete it. Only an approver can send it back to *requested*, which is recorded; it then counts nothing until approved again.
  - **The approver's own entry** of 20 minutes OS-06 (meeting), approved at once: NAM = **420**.
  - **Several workers at once:** one request for 25 workers (a line meeting) creates 25 requests, which the approver approves together.

### TC-TA-04 · Grants above paid minutes
**Spec:** §5.2, §5.3 · **Type:** Calc + Rule · **Priority:** P2
- **Given:** A half day, A = 300, and a request for 360 minutes OS-06 for a meeting that ran over.
- **Then:**
  - **Attendance complete for the day:** approving the 360 is **refused**, since the day's approved grants would exceed its 300 paid minutes. Approving 300 is accepted.
  - **Attendance not yet complete:** the check uses the calendar's 480, and the 360 are approved. When attendance arrives with A = 300, NAM = **0**, never negative, and the day is listed with its approved grants **60** minutes above its paid minutes, for the approver to correct while the period is open.

### TC-TA-05 · Paid minutes from attendance
**Spec:** §5.1, DEC-32 · **Type:** Calc + Rule · **Priority:** P1
- **Given:** The worker scanned in at 07:10 for a 08:00 start, out at 18:20, with 60 minutes of overtime approved.
- **Then:**
  - A = 480 normal + 60 approved overtime = **540**. The early arrival and the unapproved extra stay are not counted, exactly as payroll counts them.
  - **Before attendance is complete for the day:** A is provisional at the calendar's **480**.
  - A period does not close until attendance is complete through its last day.

### TC-TA-06 · Idle time
**Spec:** §7.3, DEC-37 · **Type:** Calc · **Priority:** P1
- **Given:** A = 480, OS = 45, bundle minutes from A's scans = 390.
- **Then:**
  - Idle = 480 − 45 − 390 = **45** minutes; idle ratio M8 = **9.4%**.
  - If A never scanned a finish, bundle minutes would fill to 435 and idle would be **0**. Pay is the same either way.

### TC-TA-07 · Grants in a closed period
**Spec:** §5.2 · **Type:** Rule · **Priority:** P2
- **Given / Then:** On 4 November, after October closed:
  - a leader's request dated 30 October is **refused**;
  - an approver sending an approved October grant back to *requested* is **refused**.

### TC-TA-08 · A cap per code
**Spec:** §5.2, DEC-31 · **Type:** Calc + Rule · **Priority:** P2
- **Given:** A = 480. The IE has set a cap of 120 minutes per worker-day on OS-03 (waiting for work); OS-01 and OS-04 have none.
- **Then:**
  - Approving a request for 150 minutes OS-03 is **refused** (above 120). Approving 120 is accepted: NAM = **360**.
  - A second request of 30 minutes OS-03 the same day is **refused**: the day's OS-03 would total 150.
  - 60 minutes OS-01 (breakdown) the same day are approved: NAM = **300**.
  - On another day, 480 minutes OS-04 (outage) are approved: no cap.

### TC-TA-09 · Waiting requests hold up the close
**Spec:** §5.2, §8.2, §3.3, §11.2, DEC-33 · **Type:** Rule · **Priority:** P2
- **Given:** November has ended, October is closed, attendance is complete through 30 November, and one of these is still waiting for a decision:
  - a grant request dated 28 November;
  - a ramp request for an operation with production days in November;
  - a SAM version dated 20 November.
- **Then:**
  - **The close is refused,** naming the waiting request.
  - Once the request is approved, refused or withdrawn, the close goes ahead. Open review items still do not block it (TC-PER-01).
  - **Not blocking:** a ramp request for a run that has not started.

---

## 3. Earned minutes, defects, repair and SAM versions

### TC-EM-01 · Earned minutes with a defect found today from yesterday's work
**Spec:** §2, §6.1, §6.3, DEC-42 · **Type:** Calc · **Priority:** P1
- **Given:** A credits 14 side-seam bundles of 20 pieces (280 pieces, SAM 1.20). Today QC's inline inspection has a failed line with 3 defective pieces from A's side seam of yesterday. On that line QC scans the bundle's coupon and attributes the 3 pieces, responsibility *operator*; the supervisor approves the inspection today.
- **Then:**
  - EM_g = **336.0**.
  - DD = 3 × 1.20 × 1.0 = **3.6**, booked **today**.
  - EM_n = **332.4**.
  - Yesterday's figures are unchanged.

### TC-EM-02 · A defect found after month end
**Spec:** §6.3, §11.3 · **Type:** Rule · **Priority:** P2
- **Given:** October is closed. An inspection approved on 3 November attributes 5 defective pieces to an October bundle credited to A.
- **Then:** The deduction is booked in **November**, the day its result became final. October is not reopened.

### TC-EM-03 · Attributions cannot exceed the bundle or the line
**Spec:** §6.4 · **Type:** Calc · **Priority:** P1
- **Given:** A bundle of 20, side seam (SAM 1.20), credited to A. Attribution 1: 15 pieces. Attribution 2, from another inspection line: 10 pieces.
- **Then:**
  - Attribution 1 is accepted: **15** pieces, DD **18.0**.
  - Attribution 2 is **rejected with an error** (15 + 10 > 20), and nothing of it is booked.
  - Corrected to 5 pieces, it is accepted, and the total DD = 20 × 1.20 = **24.0**.
  - **The line's limit:** an inspection line with **4** failed pieces takes attributions of 3 and then 2: the second is rejected (3 + 2 > 4).

### TC-EM-04 · Defects not attributable to a worker
**Spec:** §6.1, §6.2, §6.6 · **Type:** Rule · **Priority:** P2
- **Given / Then:**
  - **An attribution with responsibility *material*:** no worker deduction; QC's analysis counts it on the bundle's line (DEC-44).
  - **A final-audit defect with no attribution:** it stays in QMS's quality report and enters no IE figure.
  - **Responsibility *operator* on an operation nobody is credited for:** attributed to the line. When a supervisor later credits the operation by hand, its worker takes the deduction at the next rebuild of the open period.

### TC-EM-05 · Deduction on work that is not skill-evaluated
**Spec:** §6.3 · **Type:** Calc · **Priority:** P2
- **Given:** 5 defective buttonholes (SAM 1.70) attributed to C's credit.
- **Then:** DD = **8.5**.

### TC-EM-06 · Repair credit
**Spec:** §4.2, §4.3, §6.5, §6.7, DEC-05, DEC-43, DEC-45 · **Type:** Calc + Rule · **Priority:** P1
- **Given:** TC-EM-01's attribution: 3 of A's side seams (SAM 1.20), the inspection confirmed, the 3 pieces open. On 6 November B scans the *Repair* card and the bundle's side-seam coupon at 09:00, repairs the pieces and scans the coupon again at 09:09. QC re-inspects them and sets the result.
- **Then:**
  - **The scan:** a repair credit to B for the **3** open pieces, waiting for QC's result. Nobody types a quantity.
  - **Pass:** B's repair credit counts 3 × 1.20 = **3.6**, and its **9** bundle minutes count in B's day, in seam join. A's DD stays **3.6**.
  - **Fail:** no earned minutes; the 9 minutes still count in B's day. One failed repair is counted against B, and the pieces are open for another repair.
  - **Only QC** sets the result.
  - **Not cleared:** a repair scan of a coupon whose defect names no operation, whose inspection is not confirmed, or whose pieces are all repaired, under repair or closed goes to the **review list**. So does a second worker's repair scan of the same pieces after B's.
  - **Variant, A repairs it:** A's deduction and credit net to **0.0**, and A's 9 minutes lower A's side-seam efficiency.
  - **Variant, 2 of the 3 pieces pass:** B's credit counts 2 × 1.20 = 2.4. The third piece counts as one failed repair and is open again.
  - **Before the inspection is approved:** QC passes the repair on 5 November and the supervisor approves the inspection on 6 November. Nothing counts on the 5th; A's deduction and B's credit both count on the 6th.
  - **A defect without an operation** (a *material* flaw, for example) cannot be repaired here. With side seam named, nobody is deducted and the repairer is credited at 1.20 per piece.
  - **Set by hand:** a supervisor credits the repair to B by hand: no bundle minutes; it counts once QC passes it.
  - **Corrected:** QC returns the passed repair to pending and fails it: B's earned minutes are gone at the next rebuild. Refused once the month it counts in is closed.
  - **The inspection** cannot be reset or cancelled while it has a repair.
  - **Defect rate:** B's repaired pieces are not among B's credited pieces.
  - **Closed without repair:** 2 of the 3 pieces are repaired and QC closes the third as scrap. The defect is *closed*; A's DD stays 3.6 and B's credit 2.4. While it is closed, a repair scan of it goes to the review list.
  - No off-standard time results in any case.

### TC-EM-07 · SAM versions
**Spec:** §3.3, §3.4, DEC-41 · **Type:** Calc + Rule · **Priority:** P1
- **Given:**
  - Sleeve attach SAM 1.40.
  - A standard error is proven on 12 November, giving a new version of 1.55 effective 1 November (the current period), approved by a second person (TC-EM-11).
  - Credits: 100 pieces on 30 October (October closed) and 100 pieces on 5 November.
- **Then:**
  - October's credit stays **140.0**.
  - November's credit is re-rated to **155.0**.
  - **Variant, a method change dated 20 November:** the 5 November credit stays 140.0, and only credits from 20 November use 1.55.
  - **A late credit:** 100 pieces dated 31 October that reach Odoo on 3 November, after October closed, are booked in November at **140.0**, the SAM of their credit date, whichever version is in force in November.
  - **Refused:** a new version dated in October, a closed period.

### TC-EM-08 · Credit date from the start scan, in local time
**Spec:** §4.3, DEC-26 · **Type:** Rule · **Priority:** P2
- **Given / Then:**
  - A bundle started at 23:50 on 5 November and finished at 00:20 on 6 November → credited on **5 November**, with all its bundle minutes on 5 November.
  - A scan at 06:30 local time (23:30 UTC the day before) → dated by the **local** date.

### TC-EM-09 · Moving a credit
**Spec:** §4.5, §6.2 · **Type:** Rule · **Priority:** P2
- **Given:** X is credited bundle 412 op 3 on 10 November. An inspection approved on 11 November attributes 2 pieces of it, responsibility *operator*. On 12 November a supervisor moves the credit to Y.
- **Then:**
  - The credit is now Y's, still dated 10 November. The move records the supervisor and the time.
  - **The defect follows the credit to Y** (spec §6.2, DEC-42): at the next rebuild, Y's 11 November worker-day carries the deduction and X's no longer does.
  - **Moving or removing a credit booked in a closed period** is refused.
  - **A late credit** dated 31 October and booked on 1 November, after October closed (TC-CAP-06), can still be moved: it is booked in the open period.

### TC-EM-10 · Only final results count
**Spec:** §6.1, §6.3, DEC-42 · **Type:** Rule · **Priority:** P1
- **Given:** On 5 November QC confirms an inspection whose line attributes 3 pieces to A's side seam (SAM 1.20); the result waits for supervisor approval.
- **Then:**
  - **Waiting:** the attribution counts nothing; A's 5 November DD is 0.
  - **Approved on 6 November:** DD 3.6 is booked on **6 November**, the day the result became final.
  - **Locked:** once the inspection is confirmed, its attributions cannot be changed.
  - **Corrected:** QC resets the inspection to draft, changes the attribution to 2 pieces and confirms it again; once approved, the deduction is 2.4.
  - **Closed month:** after November closes, resetting or cancelling the inspection is refused.

### TC-EM-11 · A SAM version counts once a second person approves it
**Spec:** §3.3, §12.1, DEC-47 · **Type:** Calc + Rule · **Priority:** P1
- **Given:** Sleeve attach has an approved SAM of 1.40. On 12 November an IE engineer enters 1.55, effective 1 November, with a reason. 100 pieces are credited on 5 November.
- **Then:**
  - **While it waits,** the approved version stays in force: the credit earns **140.0**. The version is listed as waiting.
  - **The engineer cannot approve it,** also when they hold the approval right.
  - **Approved by a second person:** the credit is re-rated to **155.0**. The version records who entered it, who approved it and when.
  - **Refused, with a reason:** still 140.0.
  - **Locked:** an approved version cannot be changed or deleted. While November is open an approver can send it back, which is recorded; the credit earns 140.0 again until it is approved again.
  - **A method with no approved version:** 50 pieces of a new method, entered at 0.90, earn **0** until it is approved, then **45.0**.
  - **The first load** of the library is approved in bulk.

---

## 4. Metrics

### TC-MET-01 · Worker A's day
**Spec:** §7.3 · **Type:** Calc · **Priority:** P1
- **Given:** A = 480, OS = 45, NAM = 435, EM_g = 336.0, EM_n = 332.4 (TC-TA-01, TC-EM-01). Bundle minutes from scans = 390.
- **Then:**

| Metric | Expected |
|--------|----------|
| M1 efficiency (EM_n ÷ NAM) | **76.4%** |
| M3 overall (EM_g ÷ A) | **70.0%** |
| On NAM, gross (EM_g ÷ NAM) | **77.2%** |
| M5 off-standard ratio | **9.4%** |
| M6 pace (EM_g ÷ bundle minutes) | **86.2%** |
| M7 coverage (bundle minutes ÷ NAM) | **89.7%** |
| M8 idle ratio | **9.4%** |
| Identity: 77.2% × (1 − 9.4%) = M3 | **70.0%** |

### TC-MET-02 · Missing finish scans change only the diagnostics
**Spec:** §7.3, DEC-02, DEC-37 · **Type:** Calc · **Priority:** P2
- **Given:** The same day as TC-MET-01, but A scanned no finishes, so bundle minutes fill to 435.
- **Then:**
  - **The diagnostics move:** M6 = **77.2%**, M7 = **100.0%**, M8 = **0.0%**.
  - **Pay does not:** M1 stays **76.4%**, and the bonus is unchanged.

### TC-MET-03 · Line reconciliation (A, B and C, one month)
**Spec:** §7.3 · **Type:** Calc · **Priority:** P2
- **Given:** The monthly figures of TC-INC-02, TC-INC-03 and TC-INC-04.
- **Then:**

| | Expected |
|--|----------|
| Σ A | **38,640** |
| Σ OS | **950** |
| Σ NAM | **37,690** |
| Σ EM_g | **27,740** |
| Σ DD | **110** |
| Σ EM_n | **27,630** |
| M4 line (gross) | **73.6%** |
| Workers' pooled M1 (net) | **73.3%** |
| M3 overall | **71.8%** |
| M5 off-standard ratio | **2.46%** |
| Identity M4 × (1 − M5) | **71.8%** |

---

## 5. Skill

### TC-SK-01 · Family efficiency: worker B's month
**Spec:** §9.2–9.4 · **Type:** Calc · **Priority:** P1
- **Given:** B's month (TC-INC-03), with every day the same mix of families, so the month's shares equal each day's.
  - NAM 12,180.
  - Hemming: 6,300 EM, no defects, 6,800 bundle minutes.
  - Sleeve setting: 2,660 EM, 40 defective pieces (DD 56), 3,800 bundle minutes.
- **Then:**

| | Hemming | Sleeve setting |
|--|---------|----------------|
| Share of NAM | **64.15%** | **35.85%** |
| NAM_f | **7,813.6** | **4,366.4** |
| Efficiency | **80.6%** | **59.6%** |
| Defect rate | 0% | **2.11%** |
| Result | **Proven** | **Below**: under 80% and above 1.5% |

- The family shares add back to B's NAM, and their weighted efficiency is B's M1 of **73.1%**.

### TC-SK-02 · A day spent in one family is measured exactly
**Spec:** §9.2 · **Type:** Calc · **Priority:** P1
- **Given:** A day with NAM 435, all in collar setting. One version of the scans shows 300 bundle minutes; another, with every finish scanned late, shows 435.
- **Then:** NAM_collar = **435** both times. The family's efficiency does not depend on the scans.

### TC-SK-03 · On a mixed day, scans only move time between families
**Spec:** §9.2, DEC-28 · **Type:** Calc · **Priority:** P2
- **Given:** A day with NAM 435. Collar setting: 200 bundle minutes and 180 net earned. Hemming: 200 bundle minutes and 150 net earned.
- **Then:**

| Scans | Collar NAM_f | Collar efficiency | Hemming NAM_f | Hemming efficiency |
|-------|--------------|-------------------|---------------|--------------------|
| As worked | **217.5** | **82.8%** | 217.5 | **69.0%** |
| 100 collar minutes not scanned | **145.0** | **124.1%** | **290.0** | **51.7%** |

- The total stays **435**: raising one family costs the other.

### TC-SK-04 · Work that is not skill-evaluated takes its share
**Spec:** §9.2, DEC-12 · **Type:** Calc · **Priority:** P2
- **Given:** Worker D, NAM 12,000.
  - Collar setting: 4,500 EM in 6,000 bundle minutes.
  - Buttonholing: 3,400 EM in 4,000 bundle minutes.
- **Then:**
  - Collar setting's share = **60.0%**, NAM_collar = **7,200**, efficiency **62.5%**.
  - Buttonholing is never proven, but its 40% share is not counted towards collar setting.

### TC-SK-05 · A day with credits but no bundle time
**Spec:** §9.2 · **Type:** Calc · **Priority:** P2
- **Given:** NAM 480. Only credits set by hand that day: collar setting 200 EM, hemming 100 EM.
- **Then:** The shares follow EM_g: NAM_collar = **320**, NAM_hem = **160**.

### TC-SK-06 · A day without credits
**Spec:** §9.2 · **Type:** Rule · **Priority:** P2
- **Given:** NAM 480, a whole day of an ungranted meeting, no credits.
- **Then:** No family gets any of that day's time, and skill figures are unaffected. The day still counts for the bonus.

### TC-SK-07 · Minimum volume, and repairs alone
**Spec:** §9.3 · **Type:** Calc + Rule · **Priority:** P2
- **Given / Then:**
  - In the window, the worker has only **500** EM in seam join, at 40% efficiency or at 90% → **not evaluated**: the family's result is kept, whatever it was.
  - In the window, the worker has 900 EM in hemming, all from repair credits, and no credited production pieces → **not evaluated**: the defect rate cannot be judged.

### TC-SK-08 · Upgrade proposed every month, decided by the IE
**Spec:** §9.4–9.7, DEC-29 · **Type:** Rule · **Priority:** P1
- **Given:** B, approved G1, proven in hemming. At the October close, B's sleeve setting shows 83% efficiency and a 1.0% defect rate on 1,200 EM.
- **Then:**
  - **Sleeve setting is proven**, with no approval. B's profile counts two proven families, one of them Grade B, so its grade is **G2**: an upgrade to G2 is **proposed** for November.
  - **The IE approves on 5 November:** B is **G2 for all of November**.
  - **The IE rejects on 5 November, with a reason:** B stays G1 in November. At the November close, if sleeve setting is still proven, G2 is **proposed again**, and a new rejection needs its own reason. Both decisions stay in B's history, with who decided, when and why.
  - **No decision before the November close:** B stays G1 in November, and G2 is proposed again for December.

### TC-SK-09 · Downgrade proposed, decided by the IE
**Spec:** §9.4, §9.6 · **Type:** Rule · **Priority:** P2
- **Given:** B, approved G2, proven in hemming (C) and sleeve setting (B). At the November close, sleeve setting shows 75% efficiency and a 1.0% defect rate, with enough volume.
- **Then:**
  - **Sleeve setting is below.** B's profile counts one proven family, so its grade is G1: a downgrade to **G1** is proposed. B stays **G2** until the IE decides.
  - **The IE rejects it, with a reason** (a new, difficult style that month): B stays G2 in December. If sleeve setting is still below at the December close, the downgrade is proposed again.
  - **At the December close sleeve setting shows 82%:** proven again, the profile's grade is G2 again, and nothing is proposed.
  - **The IE approves the downgrade:** B is G1 for the whole month it is approved in.

### TC-SK-10 · No work in a family, and inactivity
**Spec:** §9.4, §9.7 · **Type:** Rule · **Priority:** P2
- **Given / Then:**
  - C, proven in collar setting, works only on hemming for a year: collar setting **stays proven**, and C's grade does not change.
  - A worker with no credits at all for **364** days up to a period's last day → still active.
  - **365** days → **inactive**: every family result starts again at *not yet*, the history is kept, and the approved grade returns to **G1** without a decision.
  - No credits for 365 days, but a grade set by hand within them → still active, and the grade stands.
  - Back at work, the worker is graded like a new worker: proposals as families are proven again, or a grade by hand after a test.

### TC-SK-11 · The defect rate gates a family
**Spec:** §9.4 · **Type:** Rule · **Priority:** P2
- **Given / Then:**
  - Not proven, 96% efficiency, 2.0% defect rate → **below**.
  - Proven, the same figures → **below**; a downgrade is proposed if the profile's grade changes.

### TC-SK-12 · Grades
**Spec:** §9.5 · **Type:** Rule (checked by the calculator) · **Priority:** P2

| Worker | Proven skill-evaluated families | Grade A | Grade B or A | Profile's grade |
|--------|---------------------------------|---------|--------------|-----------------|
| A | 2: Seam join, Hemming | 0 | 0 | **G1** (two Grade C families) |
| B | 1: Hemming (sleeve setting not yet) | 0 | 0 | **G1** |
| B, once sleeve setting is proven | 2 | 0 | 1 | **G2** |
| C | 6: Placket, Collar, Sleeve, Pocket, Cuff, Hemming; buttonholing ignored | 2 | 5 | **G4** |
| C without Hemming | 5 | 2 | 5 | **G3** |
| 4 families, 1 Grade A, all on one machine type | 4 | 1 | 3 | **G3** (there is no machine-class rule) |
| 4 families, no Grade A, 1 Grade B | 4 | 0 | 1 | **G2** |
| 6 families, all Grade C | 6 | 0 | 0 | **G1**, however many they are |
| Proven in Buttonholing and Hemming only | 1 (buttonholing does not count) | 0 | 0 | **G1** |

### TC-SK-13 · A grade by hand
**Spec:** §9.6 · **Type:** Rule · **Priority:** P2
- **Given / Then:**
  - On 8 November an IE sets C's grade to G3 after a test, with a reason → C is G3 for all of November, recorded with the IE, the date and the reason.
  - Lowering a grade by hand works the same way.
  - **Two open months:** on 3 December, with November not yet closed, an IE approves a proposal or sets a grade → it applies to **December**. Closing November afterwards does not overwrite it.
  - **The start:** nobody is graded by hand at the start; every worker is G1 in the first period.

### TC-SK-14 · One grade per period
**Spec:** §9.7 · **Type:** Rule · **Priority:** P2
- **Given / Then:**
  - November's grade is the approved grade at November's close: the October grade, changed only by decisions made in November.
  - It applies to the whole of November, and payroll sees one grade per worker for it.
  - Nothing decided after November closes changes November.

### TC-SK-15 · A family's grade from its scores
**Spec:** §3.5, DEC-11 · **Type:** Rule (checked by the calculator) · **Priority:** P2

| Family | Q | H | J | H + J | Grade |
|--------|---|---|---|-------|-------|
| Placket setting | 3 | 3 | 2 | 5 | **A** |
| Collar setting | 3 | 3 | 3 | 6 | **A** |
| Sleeve setting | 2 | 2 | 2 | 4 | **B** |
| Seam join | 2 | 1 | 1 | 2 | **C** |
| Hemming | 2 | 1 | 1 | 2 | **C** |
| The lowest A | 2 | 3 | 2 | 5 | **A** |
| The same work, its defects hidden | 1 | 3 | 2 | 5 | **B**: consequence gates Grade A |
| Hard work, its defects hidden | 1 | 3 | 3 | 6 | **B** |
| Face of the garment, moderate work | 3 | 2 | 2 | 4 | **B** |
| Label sewing: easy, but a wrong one is rejected | 3 | 1 | 1 | 2 | **C**: consequence alone lifts nothing |
| Easy work at a critical point | 3 | 2 | 1 | 3 | **C** |
| Buttonholing (automatic) | – | – | – | – | none: not skill-evaluated |

- **Nobody sets a grade directly.** It changes with a score or with a threshold.
- **Each change of a score** is kept with who, when and a note.

### TC-SK-16 · A family that gets another grade
**Spec:** §3.5, §9.5, DEC-11 · **Type:** Rule (checked by the calculator) · **Priority:** P2
- **Given:** A worker, approved G2, proven in seam join (C) and sleeve setting (2, 2, 2: B). They have not worked in sleeve setting since August.
- **Then:**
  - **Rescored:** on 20 November the IE lowers sleeve setting's J to 1, so H + J = 3 and it is Grade C. At the November close the worker's profile is **G1**, though they were not evaluated in it again, and a downgrade is proposed. The August evaluation still shows Grade B.
  - **A new threshold:** the parameter managers date a Grade C threshold of H + J ≤ 4 from 1 December. The November close still counts sleeve setting (2, 2, 2) as B; the December close counts it as C.
  - **A family without scores** counts as proven, but not as Grade A or B: with seam join and one unscored family, the profile is **G1**. The family is listed for the IE.

---

## 6. Bonus

### TC-INC-01 · The spec's worked example (§10.5)
**Spec:** §10 · **Type:** Calc · **Priority:** P1
- **Given:**
  - A = 26 × 480 = 12,480; grants 450 (waiting 300, breakdown 150).
  - Family X, proven: 9,000 pieces × 0.80.
  - Family Y, not proven: 1,500 pieces × 1.20.
  - Defects: 50 pieces in family X. No ramps.
- **Then:**

| | Expected |
|--|----------|
| NAM | **12,030** |
| EM_g | **9,000** |
| DD | **40** |
| EM_n | **8,960** |
| M1 | **74.5%** |
| M3 | **72.1%** |
| TM = 0.70 × NAM | **8,421** |
| X = EM_n − TM | **539** |

### TC-INC-02 · Worker A's month with overtime
**Spec:** §10.3, §10.4 · **Type:** Calc · **Priority:** P1
- **Given:**
  - A = 12,480 normal + 1,200 approved overtime = **13,680**.
  - Grants 400 (OS-03 150, OS-01 250).
  - Side seam, proven: 7,800 pieces in normal time and 950 in overtime, SAM 1.20.
  - Defects 30 pieces.
- **Then:**

| | Expected |
|--|----------|
| NAM | **13,280** |
| EM_g | **10,500** |
| DD | **36** |
| EM_n | **10,464** |
| M1 | **78.8%** |
| TM | **9,296** |
| X | **1,168**, reported without a skill multiplier |

- Overtime minutes and output count like any others. Nothing is split by time category.

### TC-INC-03 · The learner (worker B)
**Spec:** §10.1, §10.3 · **Type:** Calc · **Priority:** P1
- **Given:**
  - A 12,480; grants 300.
  - Hemming, proven: 7,000 pieces × 0.90.
  - Sleeve setting, not proven: 1,900 pieces × 1.40.
  - Defects: 40 pieces in sleeve setting.
- **Then:**

| | Expected |
|--|----------|
| NAM | **12,180** |
| EM_g | **8,960** |
| DD | **56** |
| EM_n | **8,904** |
| M1 | **73.1%** |
| TM | **8,526** |
| X | **378** |

- **No allowance for learning:** a family that is not proven counts like any other. The record shows no leeway.

### TC-INC-04 · The floater below threshold (worker C)
**Spec:** §10.3 · **Type:** Calc · **Priority:** P1
- **Given:**
  - A 12,480; grants 250.
  - Collar 1,500 × 1.80; placket 1,600 × 1.60; buttonhole 1,200 × 1.70; sleeve 700 × 1.40.
  - Proven everywhere it applies; defects 10 collar pieces.
- **Then:**
  - NAM **12,230**, EM_g **8,280**, EM_n **8,262**, TM **8,561**.
  - C is **299** short, so X = **0**, never negative.
  - C's approved grade G4 is still reported for payroll's skill pay.

### TC-INC-07 · The daily threshold factor
**Spec:** §8.4 · **Type:** Calc · **Priority:** P1

| Day | θ_day |
|-----|-------|
| All day on an operation with an R2 ramp, its day 1 (r 0.500) | **35.0%** |
| Its day 2 (r 0.6875) | **48.1%** |
| Its day 3 (r 0.875) | **61.3%** |
| Its day 4 and after | **70.0%** |
| All day on another operation of the same run, without a ramp | **70.0%** |
| Half the day's EM_g on an operation with R2, day 1; the rest without a ramp | **52.5%** |
| All day on an operation with R3, day 1: raw 0.70 × 0.40 = **28.0%**, raised to the floor | **30.0%** |
| 30% on an operation with R2 (day 1), 20% on one with R1 (day 2, r 0.90), 50% without a ramp | **58.1%** |

- s_o is the operation's share of the worker's **EM_g** that day, not of time.

### TC-INC-08 · A month with two ramped operations
**Spec:** §8.4 · **Type:** Calc · **Priority:** P2
- **Given:** 26 days, NAM 465 a day. The worker sews collar attach all month, at 79% on normal days. Two new styles bring 6 days at 40%, 55% and 70%, twice. For each, an R2 ramp is requested on collar attach.
- **Then:**

| | Normal month | Two new styles, ramps refused | Two new styles, ramps approved |
|--|--------------|-------------------------------|--------------------------------|
| EM_n | **9,551.1** | **8,881.5** | 8,881.5 |
| TM | **8,463.0** | 8,463.0 | **7,852.7** |
| X | **1,088.1** | **418.5** (**-61.5%**) | **1,028.8** (**94.6%** of normal) |

### TC-INC-09 · Excess is over the month, not per day
**Spec:** §10.3 · **Type:** Calc · **Priority:** P1
- **Given:** A two-day period: EM_n 250 on day 1 and 450 on day 2; NAM 480 each day; no ramp.
- **Then:**
  - TM = **672**, X = max(0, 700 − 672) = **28**.
  - Summing daily excesses would wrongly give **114**.

### TC-INC-10 · Parameter versions and who changes them
**Spec:** §12.1, DEC-21, DEC-21a, DEC-47 · **Type:** Calc + Rule · **Priority:** P2
- **Given:** A's month (TC-INC-02) is November. On 10 November a parameter manager dates a θ of 0.72 from 1 December. The same inputs are calculated for December.
- **Then:**
  - **November** still gives X = **1,168**.
  - **December** uses 0.72: TM = **9,561.6**, X = **902.4**.
  - **Locked:** on 10 November the 0.70 in force can be neither changed nor deleted, and no version can be dated 1 or 15 November.
  - **The first day of a month only:** a version dated 15 December is refused.
  - **Ahead:** the version of 1 December can still be corrected or withdrawn through 30 November; on 1 December it is locked.
  - **An IE manager who is not a parameter manager** cannot change a parameter.
  - **The history** shows the old and new value, who changed it, when, and from which date it applies.

### TC-INC-13 · Output above paid time
**Spec:** §5.1, §11.2, DEC-46 · **Type:** Rule · **Priority:** P1
- **Given:** Attendance is complete through 10 November. On 9 November a worker's own production earned 400 minutes, and no attendance is recorded.
- **Then:**
  - The day is listed with **400** minutes above paid time, and the period shows one such day. No figure changes and the close is not blocked.
  - **Attendance recorded for 300 minutes only:** listed with **100**.
  - **Attendance corrected to 480 minutes:** no longer listed after the rebuild, and the day's threshold is 0.70 × 480 = 336.
  - **Not listed:** a day whose attendance is not complete yet; late credits; repairs.

---

## 7. Runs and ramps

### TC-CO-01 · A ramp by request and approval
**Spec:** §8.2, §12.1, DEC-13 · **Type:** Calc + Rule · **Priority:** P1
- **Given:** Line 1 starts style S on Monday 2 November, new to the line. The IE requests two ramps, each with its reason: R2 on collar attach and R1 on placket attach.
- **Then:**
  - **While they wait** nothing changes: a full day on collar attach has a bar of **70.0%**.
  - **Each is decided on its own.** The ramp approver approves the collar and refuses the placket, with a reason.
  - **Collar attach:** its day 1 has a full-day bar of **35.0%**, its day 3 **61.3%**.
  - **Placket attach** stays at **70.0%**, like every other operation of the run.
  - **Nobody approves their own request,** also when they hold both rights.
  - **One ramp per operation and run:** a second one on collar attach for this run is refused while the first is approved.
  - **Approved on the collar's third day,** with November open: it counts from day 1, at the next rebuild.
  - **Locked:** the IE can neither change nor delete it. While November, the month of the collar's day 1, is open, the approver can send it back, which is recorded; it then counts nothing until approved again.
  - **After November closes,** a ramp on an operation whose day 1 was in November can be neither approved nor sent back.
  - **Before the run:** requested and approved on 28 October, while S is not running on Line 1, a ramp waits for the next run there and applies to it.

### TC-CO-02 · Runs, and the production days of an operation
**Spec:** §8.1, §8.2 · **Type:** Calc + Rule · **Priority:** P2
- **Given:** Line 1 makes new style S on Monday and Tuesday, another style on Wednesday and Thursday, and S again on Friday. Shoulder join is sewn on all three days of S. Bottom hem gets its first bundle on Tuesday. Both have an approved R2 ramp.
- **Then:**
  - **The run continues:** the break is 2 production days.
  - **Shoulder join:** Friday is its day 3, bar **61.3%**.
  - **Bottom hem:** Tuesday is its day 1, bar **35.0%**, and Friday its day 2, bar **48.1%**. Its ramp does not run out before its work starts.
  - **Variant, a 3-day break:** the run ends, and Friday starts a new run, labelled *repeat*. The ramps belonged to the ended run, and none can be requested within 90 days: bar **70.0%**.
  - **Variant, another style's credit arrives later:** Line 1 makes S on Monday and Tuesday, style T on Wednesday and Thursday, nothing on Friday as far as Odoo knows, and S on Saturday. Saturday continues the run: shoulder join's day 3, bar 61.3%. On Saturday evening a terminal syncs a credit of style T dated Friday. Friday becomes a production day of the line, so S's break is now 3 production days: the run ends on Tuesday, and Saturday starts a new run without ramps, bar 70.0%. The rebuild covers all of the line's styles, not only T's.

### TC-CO-03 · Not new runs
**Spec:** §8.1, §8.2 · **Type:** Rule · **Priority:** P2
- **Given / Then:** None of these starts a run, restarts an operation's days or ends its ramp:
  - Line 1 switches PS-01 from navy to white;
  - a new SAM version on PS-01;
  - a new version of PS-01's OB with the same methods.
- **An operation whose method is replaced** by a variant in the new OB is another operation: no ramp unless one is approved for it.

### TC-CO-04 · No ramp by itself, and none on a recent style
**Spec:** §8.1, §8.2, DEC-13 · **Type:** Rule (checked by the calculator) · **Priority:** P2
- **Given / Then:**
  - **A style new to the line, nothing requested:** every operation has a full-day bar of **70.0%**.
  - **The line made the style 60 or 90 days before:** labelled *repeat*, and a ramp request is refused by rule.
  - **Approved before the run, which then starts within 90 days:** the line last made S on 1 August. On 20 October a ramp (R2) on collar attach is approved for a run planned for 5 November, 96 days later. The run starts on 26 October instead, 86 days later. The ramp **counts**, day-1 bar **35.0%**, with the warning *made within 90 days*, and it is listed for the approver, who can send it back.
  - **Requested but not decided** in the same situation: refused by rule when the run starts.
  - **91 days before:** labelled *return*. A ramp can be requested, and the approver decides.
  - **More than 365 days before, or never:** labelled *new*.
  - **The label decides nothing** beyond the 90-day rule.
- **The approver sees** with a request: when the line last made the style, when it last did the operation in any style, earlier requests for the same style and operation on any line with their decisions, and the estimate (TC-CO-08).

### TC-CO-05 · Curves are read on the operation's first day
**Spec:** §8.3, DEC-21a · **Type:** Calc + Rule · **Priority:** P2
- **Given:** Style S starts on Line 1 on Friday 30 October. Collar attach is sewn from that day, bottom hem from Monday 2 November. Both have an approved R2 ramp. A new R2 curve, 0.60 → 0.80, is dated 1 November.
- **Then:**
  - **Collar attach** keeps the curve of 30 October to the end: Monday 2 November is its day 3, bar **61.3%**.
  - **Bottom hem** uses the new curve: Monday is its day 1, bar **42.0%**.
  - The report shows each operation against the curve it used.

### TC-CO-06 · Runs at the start of IE
**Spec:** §8.1, §8.2, DEC-40 · **Type:** Calc + Rule · **Priority:** P2
- **Given:** The company's IE start date is 1 January 2027. No earlier runs are known.
- **Then:**
  - **S starts on Line 1 on 20 January,** within 90 days of the start: labelled *start*. The request shows that earlier production is unknown.
  - **Nothing requested, or refused:** bar **70.0%**.
  - **Approved,** since the approver knows S is new to Line 1: R2, day 1, bar **35.0%**.
  - **S starts on Line 2 on 15 April,** 104 days after the start, with no earlier run there: labelled *new*.

### TC-CO-07 · A late credit keeps its day
**Spec:** §8.1, §8.4, DEC-41 · **Type:** Calc + Rule · **Priority:** P2
- **Given:** Collar attach of style S has an approved R3 ramp on Line 1, with production days Friday 30 October (day 1) and Saturday 31 October (day 2). October is closed. A worker's collar credit dated 31 October reaches Odoo on 3 November and is booked on Sunday 1 November, the open period's first day, where it is that worker's only credit.
- **Then:**
  - **The late credit counts at day 2's r** (0.55): that worker's bar on 1 November is **38.5%**.
  - **It adds no production day:** the collar keeps its days 1 and 2 in October, and Monday 2 November is day 3, with a full-day bar of **49.0%**.
  - **No ramp,** bar **70.0%**, for a late credit on an operation without a ramp, or dated on a day that was not one of the operation's production days.
  - **October's runs and figures do not change.**

### TC-CO-08 · What a ramp gives away
**Spec:** §8.2, §8.4 · **Type:** Calc · **Priority:** P2
- **Given:** Style PS-01 on Line 1, 30 workers with 480 minutes a day, curve R2.
- **Then, the estimate on the request:**
  - Placket attach, 16% of the garment SAM: **1,512** threshold minutes.
  - Collar attach, 18%: **1,701**.
  - Every operation of the style, requested one by one: **9,450** in all.
- **Then, the ramp allowance afterwards:**
  - A worker all day on collar attach on its day 1: (70% − 35%) × 480 = **168.0** minutes.
  - A worker with half the day's EM_g on placket attach (its day 1) and half on collar attach (its day 2): bar **41.6%**, allowance **136.5** minutes, split between the two ramps. Ramps on different work share the day; they never add up on the same work.
- The allowance enters no pay figure.

---

## 8. Periods and payroll

### TC-PER-01 · Close
**Spec:** §11.2 · **Type:** Rule · **Priority:** P1
- **Given / Then:**
  - **Refused** while the month has not ended, an earlier month is open, attendance is not complete through the month's last day, or a request that touches the month (a grant, a ramp, a SAM version) is waiting (TC-TA-09).
  - **Not blocked** by open review items: they are listed, and the close goes ahead.
  - **The close** makes the worker-days and monthly records final, evaluates the families, proposes grade changes for the IE, applies inactivity, and locks the period.

### TC-PER-02 · After close
**Spec:** §11.3 · **Type:** Rule · **Priority:** P2
- **Given / Then:**
  - Nothing in a closed period changes: requests and approvals of grants dated in it, decisions on ramps whose operation started in it, SAM versions dated in it and moves of credits booked in it are refused (TC-TA-07, TC-CO-01, TC-EM-07, TC-EM-09).
  - Late scans, defects and repairs are booked in the open period (TC-CAP-06, TC-EM-02).
  - There is no reopening.

### TC-PER-03 · The IE start date
**Spec:** §4.3, §11.1, DEC-40 · **Type:** Rule · **Priority:** P2
- **Given:** The garment company's IE start date is 1 January 2027, set when its IE parameters are created. The other company has none. It is now 10 March 2027; January and February are closed.
- **Then:**
  - **Periods** exist for January, February and March 2027, one after another, and the next month is created ahead.
  - **A credit dated 14 December 2026** (before the start) is outside IE: it gets no booking and appears in no IE figure.
  - **A scan from a terminal whose clock read 10 June 2025** gives a credit outside IE; no period is created for June 2025.
  - **A late credit dated 28 February** is booked on 1 March.
  - **Credits of the other company** are outside IE.
  - **The start date** must be the first day of a month.

### TC-PAY-01 · Monthly record for worker A
**Spec:** §11.4 · **Type:** Calc + Rule (values from TC-INC-02) · **Priority:** P1
- **Then:** one record per worker per period, containing at least:

| Field | Value |
|-------|-------|
| A | **13,680** |
| OS by code | OS-03 150; OS-01 250 |
| NAM | **13,280** |
| EM_g / DD / EM_n | **10,500** / **36** / **10,464** |
| TM | **9,296.00** |
| X | **1,168.00** |
| M1 / M3 | **78.8%** / **76.8%** |
| Proven families | Seam join, Hemming |
| Approved grade | G1 |

- The record contains **no money**, and payroll's figures carry 2 decimals.
- It says nothing about whether the month is paid: that is payroll's decision (spec §11.5).

### TC-PAY-02 · Payroll and open periods
**Spec:** §11.5 · **Type:** Rule · **Priority:** P2
- **Given / Then:**
  - **Payroll asks for November while it is open** → refused with "IE period 2026-11 is not closed".
  - **After the close** → the record of TC-PAY-01.
  - **A worker outside IE scope** in a closed period → an empty record, whose figures read as 0.

---

## 9. Not covered

- **Deferred functions** (function map, *Later additions*): line engineering, targets and plateaus, real-time, valuation from IE's SAM, the self-funding check, SAM dispute records.
- **Master-data screens and imports** (function map 1.1, 1.2): data entry, checked during setup.
- **Terminal screens, sounds and offline storage** (MES §5.3–5.4): checked by hand on the devices. Their rules are in TC-CAP-02, 04, 09 and 10.
- **The reports** (function map area 8): each report's totals must match the cases above. For example, grants by code match TC-MET-03's lost time.
- **The checks before a bonus is paid** (spec §14.3): OPEN-12. They are read from the reports, and need no function of their own.

---

## Appendix A. The v0.3 cases

| v0.3 | v1.1 | Note |
|------|------|------|
| TC-TA-01 | TC-TA-01 | Same numbers; grants instead of channels |
| TC-TA-02 | TC-TA-02 | Requested and approved, under a code without a cap |
| TC-TA-03 Unapproved pause | — | No pauses (DEC-31) |
| TC-TA-04 Overlaps | — | Grants have no clock time |
| TC-TA-05 Off-standard inside attendance | TC-TA-04 | The paid-minutes check at approval, with the NAM floor behind it |
| TC-TA-06 Exception list | TC-CAP-03, TC-CAP-05 | Review list that never blocks (DEC-33) |
| TC-TA-07 Nightly pause job | — | Nothing to pause |
| TC-TA-08 Bundle across lunch | TC-CAP-08 (b) | Calendar breaks taken out |
| TC-EM-01 to 05, 07 | TC-EM-01 to 05, 07 | Same |
| TC-EM-06 Repair is neutral | TC-EM-06 | Repair scanned and timed, counting on QC's pass (DEC-05, DEC-45) |
| TC-EM-08 Date from the finish | TC-EM-08 | Date from the start scan (DEC-26) |
| TC-EM-09 Reassignment | TC-EM-09 | Credit moved by a supervisor; defects stay |
| TC-MET-01, 03 | TC-MET-01, 03 | M8 idle ratio added |
| TC-MET-02 Sloppy scanning | TC-MET-02 | Missing finish scans |
| TC-SK-01 | TC-SK-01 | Family results instead of levels |
| TC-SK-02 Minimum volume | TC-SK-07 | |
| TC-SK-03 Downgrade grace | TC-SK-09 | Downgrades proposed and decided by the IE (DEC-29 revised) |
| TC-SK-04 Dormancy | TC-SK-10 | Inactivity after 365 days without any credits; no lapse per family |
| TC-SK-05 Level O | — | No expert level (DEC-29); the defect-rate gate is TC-SK-11 |
| TC-SK-06 Tiers | TC-SK-12 | Grades without machine classes |
| TC-SK-07 Not-skill-evaluated share | TC-SK-04 | |
| TC-SK-08 Fixed for the period | TC-SK-14 | One approved grade per period (TC-SK-08) |
| TC-INC-01 to 04 | TC-INC-01 to 04 | No multiplier and no leeway; §10.5 example |
| TC-INC-05, 06 | — | Leeway removed (2026-12-26) |
| TC-INC-07 to 09 | TC-INC-07 to 09 | Same |
| TC-INC-10 Eligibility | — | Payroll reads attendance itself |
| TC-INC-11 Parameter versioning | TC-INC-10 | |
| TC-INC-12 Shadow mode | — | No mode in IE (2026-12-26) |
| TC-CO-01 Familiarity score | TC-CO-04 | Information for the approver, and the 90-day rule (DEC-13) |
| TC-CO-02, 03 | TC-CO-02, 03 | |
| TC-CO-04 Fitting, TC-CO-05 Observed r(d) | TC-CO-05 | No fitting; curves read on the operation's first day; report only |
| TC-CO-06 Override | TC-CO-01 | A ramp by request and approval |
| TC-BAL-01 to 03, TC-RT-01 to 05, TC-SF-01 | — | Deferred (DEC-34) |
| TC-PAY-01 | TC-PAY-01 | Approved grade and proven families; no multiplier |

**Cases of v1.1 withdrawn on 2026-12-26.** Their numbers are not used again.

| Case | Was | Why |
|------|-----|-----|
| TC-INC-05 | The leeway carries across periods | Leeway removed (DEC-07) |
| TC-INC-06 | Leeway and ramp stack without double counting | Leeway removed (DEC-07) |
| TC-INC-11 | Shadow mode | No mode and no *payable* in IE (DEC-16) |
| TC-INC-12 | Who gets the leeway | Leeway removed (DEC-07) |

---

## Change log

| Version | Date | Change |
|---------|------|--------|
| 0.1–0.3 | 2026-10-18 to 2026-10-19 | See `Archive/IE_Acceptance_Test_Cases_v0.3.md`. |
| 1.1 | 2026-12-11 | Rewritten for spec v1.1 and the MES specification v0.1.<br>• **New areas:** capture (TC-CAP) and periods (TC-PER).<br>• **Skill** rewritten around family efficiency on the attended clock, IE-confirmed qualifications and grades.<br>• **Bonus** without a multiplier and with one leeway factor.<br>• **Ramp-up** with the class on the style.<br>• **P3 cases deferred** with their functions.<br>• **64 cases** (25 P1, 39 P2). The calculator `ie_reference_calc_v1.py` computes or checks 45 of them. Appendix A maps every v0.3 case. |
| 1.1 | 2026-12-14 | TC-CAP-09 and TC-CAP-10 rewritten for one terminal rule with an idle time per terminal (MES-03, MES-04, MES-11 revised); F4 names the company default idle time. No figures change. |
| 1.1 | 2026-12-15 | Spec DEC-13 amended, DEC-40, DEC-41 (Peter, 2026-12-15). **TC-CO-01** rewritten: difficulty on the style lowered by the line's earlier runs (R2 and R3 styles; returns at 60 and 120 days, after a year; one, two and three earlier runs). **New:** TC-CO-06 (the start window and an override), TC-CO-07 (a late credit keeps its run day), TC-PER-03 (the IE start date). **Changed:** TC-CAP-06 (credit date kept, booked on 1 November, SAM of the credit date, no production day), TC-EM-07 (a late credit's SAM; no version dated in a closed period), TC-EM-09 and TC-PER-02 (changes refused by booking period). F4 names the return window. **67 cases** (25 P1, 42 P2); the calculator computes or checks 47. |
| 1.1 | 2026-12-16 | TC-CO-02: a variant where another style's credit, arriving later for a day in the gap, ends a run (runs rebuilt per line, technical design TD-75). No other figures change. |
| 1.1 | 2026-12-18 | Spec DEC-31 revised (Peter, 2026-12-18): grants by request and approval. **TC-TA-01, 02** requested and approved (same figures). **TC-TA-03** rewritten: request and approval, waiting and refused requests counting nothing, locking, the approver's own entry; now P1. **TC-TA-04**: approval refused above paid minutes, the NAM floor when attendance comes in shorter. **TC-TA-07**: requests and sending back refused in a closed period. **New:** TC-TA-08 (a cap per code), TC-TA-09 (waiting requests hold up the close). TC-PER-01, TC-PER-02, F4 (no leader limit; caps per code) and Appendix A updated. **69 cases** (26 P1, 43 P2); the calculator computes or checks 48. |
| 1.1 | 2026-12-18 (QC attributions) | Spec DEC-42 (Peter): defects as attributions on QC's inspections. **TC-EM-01, 02** told through inspections (same figures). **TC-EM-03**: attributions, plus the line's limit. **TC-EM-04**: *material* counted in the line's rate; a final-audit defect without attribution in no IE figure; a later credit by hand takes the deduction. **TC-EM-06**: only QC sets the result; pending repairs reserve their pieces. **TC-EM-09 reversed:** the defect follows the credit to Y. **New TC-EM-10** (P1): only final results count, booked on the day they became final; locked, corrected by reset; refused in a closed month. **70 cases** (27 P1, 43 P2); the calculator computes or checks 49. |
| 1.1 | 2026-12-21 | Spec §6.5 completed (Peter): **TC-EM-06** gains the partly passed repair (2.4), the result only after the inspection's approval, defects without an operation, correcting a result, the inspection held by its repairs, and the defect rate. The other figures are unchanged. Still **70 cases** (27 P1, 43 P2); the calculator computes or checks 49, unchanged. |
| 1.1 | 2026-12-21 (outcomes) | Spec DEC-43, §6.7 and §6.5 (Peter): **TC-EM-06** changes the repair decided before the inspection's approval (it now counts from the approval) and gains a defect closed without repair. No calculated figure changes; still **70 cases**, 49 computed or checked. |
| 1.1 | 2026-12-22 | Spec DEC-44 (Peter): **TC-EM-04**'s material defect is counted in QC's analysis, not in an IE line rate. No figure changes; still 70 cases, 49 computed or checked. |
| 1.1 | 2026-12-22 (skill and repairs) | Spec DEC-29 revised and DEC-45 (Peter). **TC-SK-07 to 14 rewritten:** families proven or below as data; repairs alone do not make a family evaluated; upgrades and downgrades proposed every close and decided by the IE, rejections with reasons; no lapse per family; inactivity after 180 days; a grade by hand applies to the month it is made in; no grades by hand at the start. **TC-SK-01, 04** wording. **TC-EM-06:** the repair scanned and timed, scans not cleared to the review list, a repair set by hand. **TC-INC-01 to 06, 12**, TC-PER-01, TC-PAY-01, F3, F4 and Appendix A: *proven* and *approved grade*. Still **70 cases**; the calculator's skill rules are rewritten to match and it computes or checks 49. |
| 1.1 | 2026-12-23 | Spec §9.7 (Peter): **TC-SK-10**, inactivity after 365 days instead of 180, and a grade by hand counts as activity. Still 70 cases, 49 computed or checked. |
| 1.1 | 2026-12-23 (before the bonus) | Spec DEC-46 (Peter): new **TC-INC-13**, output above paid time. 71 cases, 49 computed or checked. |
| 1.1 | 2026-12-26 | **Difficulty, ramps and control** (Peter; spec DEC-11, DEC-13 and DEC-29 revised, DEC-07 and DEC-16 removed, DEC-47).<br>• **New:** TC-EM-11 (SAM approval), TC-SK-15 and 16 (family grades from scores, and a family that gets another grade), TC-CO-08 (what a ramp gives away).<br>• **Rewritten:** TC-CO-01 to 07 (ramps per operation and run, by request and approval), TC-SK-09 (told with B), TC-SK-12 (the Grade B or A condition; A is G1), TC-INC-03 (X 378), TC-INC-07, 08 and 10, TC-TA-09.<br>• **Changed:** TC-INC-01 (X 539), 02, 04 and 09 without the leeway; TC-SK-08 and 13; TC-EM-07; TC-PER-01 and 02; TC-PAY-01 (no mode); F1, F3 and F4.<br>• **Withdrawn:** TC-INC-05, 06, 11 and 12.<br>• The P1 checklist had left out TC-INC-13; it is counted now. **71 cases** (29 P1, 42 P2); the calculator computes or checks 53. |
| 1.1 | 2026-12-26 (90-day warning) | TC-CO-04 (Peter): a ramp approved before its run counts, with a warning, when the run starts within 90 days of the line's last production of the style; a request not decided yet is refused. Still 71 cases, 53 computed or checked. |

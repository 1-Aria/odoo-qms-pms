# IE Module — Change Proposal: Difficulty Grading

**Version:** v0.1 · 2026-12-25
**Status:** Proposal for the main project. Nothing here is in force until the main project adopts it and updates the spec.
**Against:** `IE_Business_Logic_Spec_v1.1.md` (md5 5f058e5c…, change log to 2026-12-22) and `IE_Framework_Rationale_v1.1.md` (md5 d73944f6…, 2026-12-25 copy). Section numbers refer to these.
**Companions:** `IE_Difficulty_Grading_Framework_v0.1.md` (the framework these changes implement) and `IE_Difficulty_Research_v0.2.md` (evidence, and Peter's decisions in §5).

---

## Summary

| ID | Change | Spec | Pay effect |
|----|--------|------|------------|
| CP-01 | Definitions of family, method, operation; method variants | §2, §3.1, §3.2 | none |
| CP-02 | Family grade by a scored rubric, without machine or fabric | §3.5, DEC-11 | through the grade |
| CP-03 | The carry-over check replaces "methods of different difficulty stay in one family" | §3.1 | through the grade |
| CP-04 | Grade B gets a role: G2 needs a B or A family | §9.5 | **yes:** some workers move from G2 to G1 |
| CP-05 | Style class as intrinsic difficulty, suggested from the style's data and confirmed by the IE | §8.2, §8.3, DEC-13, §3.1 | through ramp thresholds |
| CP-06 | Parameters and master data | §12 | — |
| CP-07 | Validation reports on the shadow-mode watch list | §14.2 | none |
| CP-08 | Technical flags | §16.2 | none |
| CP-09 | Rationale updates | rationale | — |
| CP-10 | Acceptance cases affected | acceptance cases | — |

Open questions for the main project are listed at the end (Q1–Q5).

---

## CP-01 · Family, method and operation

**Why.** The spec has the three levels but no entry for *operation*, and it doesn't say where a style-specific time difference goes (Peter, 2026-12-25: follow timeSSD's convention).

**§2 Definitions**

| Term | Current | Proposed |
|------|---------|----------|
| Library method | IE's standard operation, shaped like a timeSSD method: code, name, family (and through it the machine type), and dated SAM versions. Its code is the *library operation code*. | *(add)* … **A style difference that changes the time is a method variant: a method of its own, with its own SAM, in the same family if the skill carries over.** |
| Operation family | … It has a grade (A/B/C) and a *skill-evaluated* flag. … | … It has a *skill-evaluated* flag and, **if skill-evaluated, a grade (A/B/C)** (§3.5). … |
| **Operation** *(new)* | — | One line of a style's OB: **a method's use in the style,** with its position and section. Its SAM and family are its method's; it carries no standard data of its own. Capture credits work per bundle × operation. |
| **Style class** *(new)* | — | The style's ramp class R1–R3: **how hard its construction is for an experienced line,** suggested from the style's data and confirmed by the IE (§8.3). Not how new the style is (§8.2). |
| **A-share** *(new)* | — | The share of a style's garment SAM in operations of Grade A skill-evaluated families (§8.3). |

**§3.1 Master data:** add after the product type bullet:
- **A style** names its product type and carries a **fabric handling** (normal / demanding) and a **construction** (normal / demanding), set by the IE, and its class (§8.3).

**§3.2 The OB:** add:
- **An operation** takes its SAM and family from its method and has no standard data of its own. A style-specific difference in time is a method variant (§2), never an operation-level SAM. `FLAG-TECH (new, CP-08)`

---

## CP-02 · The family grade by a scored rubric

**Why.**
- **The current factors aren't the right ones.** The four factors mix consequence, difficulty, machine and fabric, and they define A partly by visibility. A visible but easy seam can therefore count towards G3.
- **Machine and fabric belong elsewhere.** The machine belongs to the method and family (DEC-38), with the skill-evaluated flag following from it (DEC-12). Fabric belongs to the style (Peter, 2026-12-25).
- **The evidence points to two factors and a gate.** Positioning and handling, and judgement, predict defects and learning; consequence is the gate practice uses (research note §2.2, §2.4).

**§3.5:** replace the section with:

> ### 3.5 Grades and the skill-evaluated flag
> **The skill-evaluated flag** follows the family's machine type (DEC-12). Families that are not skill-evaluated carry no grade.
>
> **The grade.** The IE scores each skill-evaluated family on three factors, 1 to 3, against the written degrees and anchors of the grading framework. The family's methods are the evidence; the score is for the family's typical work.
>
> | Factor | 1 | 2 | 3 |
> |--------|---|---|---|
> | **Q — Quality consequence** | Hidden; a defect is not seen by the customer and is easily repaired | Visible or functional; noticed at inspection, repairable | Face of the garment or a buyer's critical point; unsellable, a rejection, or marks when repaired |
> | **H — Positioning and handling** | Straight or gently curved; guided by machine, folder or guide | Corners, turns, topstitching at a set margin, notches along the seam, small parts | Curve to curve or straight, ease control, matching, several plies, setting one part into another |
> | **J — Judgement** | One fixed method | Follows marks or notches and adjusts within them | Judges shape and balance: shaping, tapering, symmetry, correcting cutting variance |
>
> | Grade | Rule `[P]` |
> |-------|------------|
> | A | H + J ≥ 5 and Q ≥ 2 |
> | C | H + J ≤ 3 and Q ≤ 2 |
> | B | everything else |
>
> - **Recorded:** each grade with its Q, H and J scores, the IE, the date and a note.
> - **Reviewed** when the family's methods change, or when the grade check lists it (§14.2).
> - **A grade change is dated.** The close uses the family grades in force on the first day of the period it evaluates for.

**DEC-11:** amend to:

> **Families are graded A/B/C by a scored rubric** (§3.5): positioning and handling, and judgement, decide the difficulty; quality consequence gates Grade A. Machine and fabric are not grade factors. Only skill-evaluated families are graded. | Agreed 2026-10-16; rubric *(date of adoption)*

**Effect on the running example:** none. Placket and Collar setting stay A, Sleeve setting B, Seam join and Hemming C. Buttonholing loses its C, which never counted (framework §3.3).

---

## CP-03 · The carry-over check

**Why.** §3.1 says *"Methods of different difficulty that use the same skill stay in one family, which carries one grade."* A worker proves a family on whichever methods they do. If a family mixes easy and hard methods across the A line, a worker can prove it on the easy ones and be counted at A.

**§3.1:** replace the *Not by difficulty* bullet with:

> - **One skill, one grade.** A family's methods share one skill, so the family carries one grade (§3.5). When grading, the IE checks each method: a method that would score clearly differently from the rest does not carry over, and belongs in another family. If the IE judges that it does carry over, the reason is recorded. A family whose methods straddle the A line is the usual sign of a wrong boundary.

---

## CP-04 · Grade B in the ladder

**Why.**
- **Difficulty plays no part below G3.** In v1.1, G2 is any two families, so the rung most workers are on ignores difficulty.
- **Common practice counts operations of every grade** (research note §2.1).
- **Peter's decision:** option b, 2026-12-25.

**§9.5:** replace the table with:

| Grade | Qualified families | Of which Grade A | Of which Grade B or A |
|-------|-------------------|------------------|-----------------------|
| G4 | ≥ 6 | ≥ 2 | |
| G3 | ≥ 4 | ≥ 1 | |
| G2 | ≥ 2 | | **≥ 1** `[P]` |
| G1 | otherwise | | |

**Effect: pay-relevant.** A worker whose qualified families are all Grade C is G1, however many they have below four.
- **The running example:** Worker A (Seam join C, Hemming C) moves from **G2 to G1**. B stays G1 (G2 once Sleeve setting is proven). C stays G4.
- **In shadow mode** the effect is reported, not paid. Before going live, the main project should check how many workers the rule moves (see Q2).

DEC-29 needs no change: it already grades from "the number and grades" of the qualified families.

---

## CP-05 · The style class as intrinsic difficulty

**Why.**
- **What's adopted.** DEC-13 (2026-12-15) separates difficulty, on the style, from familiarity, from the line's runs (Peter: adopted).
- **What remains.** The class wording ("construction the plant handles routinely", "new construction") still describes novelty, and there are no criteria for setting the class.
- **What practice uses.** Practice groups styles by construction and fabric. Total SAM did not predict efficiency in the study found (research note §2.6).

**§8.2:** replace the *Difficulty* bullet with:

> - **Difficulty,** on the style: its class R1 to R3, **how hard its construction is for an experienced line** (§8.3). It is suggested from the style's data and confirmed by the IE. A style without a confirmed class runs with its suggested class and is listed for the IE.

**§8.3:** replace the *Meaning* column of the curve table, and add the suggestion:

| Class | Meaning (proposed) | r(d), starting values |
|-------|-------------------|-----------------------|
| R0 | No ramp: a recent repeat, a familiar return, a run in the start window, or an override. Never set on a style | no ramp |
| R1 | Simple construction on normal fabric: little or no Grade A work | 0.75 → 0.90 |
| R2 | Moderate: a substantial share of Grade A work, or demanding fabric or construction | 0.500 → 0.6875 → 0.875 |
| R3 | Hard: a large share of Grade A work, or demanding fabric together with demanding construction | 0.40 → 0.55 → 0.70 → 0.85 → 0.95 |

> **The suggestion** `[P]`, from the style's A-share (§2), fabric handling and construction (§3.1):
>
> | Suggested | When |
> |-----------|------|
> | R3 | A-share ≥ 40%, or demanding fabric and demanding construction |
> | R1 | A-share < 20%, normal fabric and normal construction |
> | R2 | otherwise |
>
> - **Fabric handling** is demanding for slippery, stretch, sheer, heavy or bulky fabric, or fabric needing pattern matching.
> - **Construction** is demanding for lining, a layered or bulky build-up, matched stripes or checks, or tight buyer tolerances.
> - **Total SAM and the number of operations** are shown, not used.
> - **Confirmation.** The IE confirms the suggestion or sets another class with a reason. When the inputs change, for example a new OB version, the suggestion is recalculated; a confirmed class stays until the IE changes it, and the difference is listed.
> - **Example:** PS-01 has an A-share of 34% and normal fabric and construction, so it is suggested R2.

**DEC-13:** replace the *Difficulty* bullet with:

> **Difficulty:** the class R1–R3 on the style, how hard its construction is for an experienced line, suggested from its A-share, fabric and construction and confirmed by the IE; an unconfirmed style runs with its suggestion. *(amended on adoption)*

---

## CP-06 · Parameters and master data

**§12:** add rows and amend one:

| Parameter | Start value | Group | Read on |
|-----------|-------------|-------|---------|
| Grade A threshold (H + J, minimum Q) | 5, 2 | B | period's first day |
| Grade C threshold (H + J) | 3 | B | period's first day |
| Ramp curves R1–R3 *(amended: "default class" removed)* | §8.3 | B | run's first day |
| Style suggestion: A-share bands | 20%, 40% | B | the date the suggestion is made |
| Grade-check reach window | 60 days | B | report date |

The G2 condition sits in "Grade rules" (§9.5), already a parameter.

**Group D (master data):** add *family scores (Q, H, J)* and *style fabric handling and construction*.

---

## CP-07 · Validation on the watch list

**§14.2 What is tuned:** add:
- **Family grades and their thresholds,** from the grade check. Per skill-evaluated family, beside its grade:
  - learners' median gross earned minutes to be proven;
  - the share of learners proven within the reach window;
  - the defect rate;
  - the spread of efficiency between proven workers.

  A family whose figures sit with another grade's families is listed. Nothing changes automatically.
- **Style classes and their suggestion,** from the ramp report grouped by class and by its inputs; the share of styles whose confirmed class differs from the suggestion.

**Rationale §15:** add the same two checks as item 10. Item 6 (skill) gains "how many workers the G2 condition moves".

---

## CP-08 · Technical flags (numbers to be assigned by the main project)

| Proposed flag | Content |
|---------------|---------|
| OB operation duration | Odoo's operation record has its own duration. IE fills it from the method's SAM in force and never lets it be edited separately, so the two cannot drift. |
| Family scores | Q, H and J per skill-evaluated family, dated, with the grade derived by the dated thresholds and confirmed by the IE; the history kept. |
| Style class suggestion | A-share per OB version, recalculated when an OB version or a family grade changes; the suggestion, the confirmed class and their difference; the unconfirmed-style list. |

---

## CP-09 · Rationale updates

| Rationale | Change |
|-----------|--------|
| §2.1 table and notes | Buttonholing: grade "—" (not skill-evaluated, not graded) instead of C; the note "so it is graded C" removed. |
| §2.2 Worker A | "graded G2" → **G1** (two Grade C families; CP-04). |
| §7.1 grade table | G2 row gains "≥ 1 Grade B or A". |
| §7.2 grades | A becomes G1, with the reason; B reaches G2 once Sleeve setting (B) is proven. |
| §7.3 | New paragraphs: **why the family carries the grade** (the unit of skill; methods too fine); **why the rubric** (difficulty decides, consequence gates; machine and fabric left out, with the reasons); **why B counts in G2** (practice counts every grade; difficulty at the rung most workers are on). |
| §8.2 cast table (line 414) | Worker A's grade G2 → G1. |
| §9.1 | "Difficulty: the style's class R1–R3, set by the IE (default R1)" → "suggested from A-share, fabric and construction; confirmed by the IE". |
| §9.3 | The *How hard is the style?* bullet rewritten: intrinsic difficulty for an experienced line, suggested from data, confirmed by the IE; novelty is the line's history. |
| §14 Alternatives | Add: *A / not-A only* (simplest; set aside because difficulty would not count below G3); *scoring every method* (hundreds of scores repeating the family's; set aside); *total SAM as style difficulty* (did not predict efficiency); *a difficulty coefficient on pay* (earned minutes stay pure, DEC-10). |
| §15 | Items as in CP-07. |

---

## CP-10 · Acceptance cases affected

The current acceptance cases (v1.1) were not available in this work; the main project checks them against these points:
- **Grades in the running example:** Worker A G1 instead of G2 wherever A's grade appears.
- **New cases:**
  - the grade rule's boundaries (H + J = 5 with Q = 1 → B; Q = 3 with H + J = 3 → B; H + J = 3 with Q = 2 → C);
  - a not-skill-evaluated family with no grade;
  - the G2 condition: two C families → G1, one B and one C → G2;
  - a dated family regrade taking effect from the next period only;
  - the style suggestion for PS-01 (R2), a basic T-shirt (R1), and a demanding fabric with demanding construction (R3);
  - an unconfirmed style running with its suggestion;
  - a confirmed class kept when an OB change moves the suggestion, and the difference listed.

---

## Open questions for the main project

| # | Question | This work's suggestion |
|---|----------|------------------------|
| Q1 | Are the rubric's thresholds (A: H + J ≥ 5, Q ≥ 2; C: H + J ≤ 3) right for the plant's families? | Score the plant's actual family list before shadow mode starts; adjust the thresholds if the grades look wrong to the IE and line leaders. |
| Q2 | Should a worker with two or three Grade C families be G1? | Keep it as decided (option b), and report how many workers it moves in shadow mode. If too many good workers sit at G1, alternatives are G2 = ≥ 3 families when none is B or A, or setting the parameter to 0. |
| Q3 | An unconfirmed style: run with the suggestion, or keep the flat default R1? | The suggestion. It is computed from the style's own data, is auditable, and lists the style for the IE. R1 under-ramps hard styles until someone acts. |
| Q4 | Regrading at adoption: every family scored with the rubric before shadow mode? | Yes, so shadow mode starts on rubric grades and the grade check measures them from the first month. |
| Q5 | A family regrade changes workers' profile grades. Are they proposed at the next close like any other grade change? | Yes: the profile grade follows the dated family grade, and the IE approves the worker's grade change as usual (DEC-29). |

---

## Change log

| Version | Date | Change |
|---------|------|--------|
| 0.1 | 2026-12-25 | First version: CP-01 to CP-10 and Q1–Q5, from research note v0.2 and grading framework v0.1. |

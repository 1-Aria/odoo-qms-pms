# IE Module — Difficulty Grading Framework

**Version:** v0.1 (proposal) · 2026-12-25
**Status:** Proposed. Written for the main project to review and adopt. The changes it needs in the spec are listed in `IE_Difficulty_Change_Proposal_v0.1.md`, and the evidence is in `IE_Difficulty_Research_v0.2.md`.
**Basis:** `IE_Business_Logic_Spec_v1.1.md` and `IE_Framework_Rationale_v1.1.md` (2026-12-25 copy); Peter's decisions of 2026-12-25 (research note §5).
**Purpose:** A standard, repeatable way to assign difficulty to operation families and to styles, so that two IEs give the same answer, every grade can be explained, and the factory's data can check it.

> **About the numbers.** Thresholds marked `[P]` are starting values for shadow mode, to be calibrated like every other parameter (DEC-21). The examples use the rationale's running example (style PS-01, Line 1, workers A, B and C).

---

## 1. Principles

1. **Difficulty means how hard the work is to do well.** It is judged on the work itself, not on its time (SAM measures time), its machine (the skill-evaluated flag handles automatic work), or how new it is to a line (familiarity handles that).
2. **Two objects carry difficulty:** the **family**, through its grade, and the **style**, through its class. Methods and operations carry none of their own.
3. **Judgement on written criteria.** No industry standard computes difficulty (research note §2.7). The IE decides, against written degrees and anchor examples, and the decision is recorded with its scores.
4. **The data checks, the IE decides.** Shadow mode and live production produce evidence of difficulty: learning time, defect rates, the spread between workers, and run curves. Reports set this beside each grade and class. Nothing changes a grade or class automatically.
5. **Few decisions.** A few dozen family grades and one class per style. Nothing is scored per method or per operation.

---

## 2. The three levels

| Level | What it is | Holds | Example |
|-------|-----------|-------|---------|
| **Family** | The unit of skill: methods on one machine type where a worker who does one to standard does the others to standard after a day or two of practice | Machine type, **grade A/B/C**, skill-evaluated flag | *Seam join* on an overlock |
| **Method** | The standard, shaped like a timeSSD method | Code, name, family, versioned SAM (its machine is its family's) | Shoulder join; side seam |
| **Operation** | A method's use in one style's OB | Position in the OB, section; through capture, its work orders and coupons | Side seam on style PS-01 |

- **An operation has no standard data of its own.** Its SAM and its family come from its method.
- **A style difference that changes the time** (a longer travel length, an extra row of stitching) is a **method variant**, a method of its own with its own SAM, in the same family if the skill carries over. This follows timeSSD's convention: workflow lines carry method codes, and the codes leave room for variants (AAS001**01**).
- **Why the family carries the grade.** Skill is measured, proven, given leeway and counted per family (spec §9). The grade the ladder counts must therefore be the family's. Methods are too fine: few workers would reach the minimum volume on one method, and counting methods would let variants of one skill inflate a grade.

---

## 3. Grading a family

### 3.1 Which families are graded
Only **skill-evaluated** families are graded. Families on automatic or semi-automatic machines (DEC-12) are never counted by the ladder, so they carry no grade.

### 3.2 The rubric
The IE scores each family on three factors, 1 to 3, against the written degrees below. The family's methods are the evidence: the IE scores the family's typical work, not its easiest or its hardest method alone (see §3.4).

**Q — Quality consequence:** what a defect here costs.

| Degree | Description | Anchors |
|--------|-------------|---------|
| 1 | Hidden; a defect is not seen by the customer and is easily repaired | Inside seams covered by later operations; tacking |
| 2 | Visible or functional; a defect is noticed at inspection and can be repaired | Side seam, shoulder join, sleeve attach, hems |
| 3 | On the face of the garment or a buyer's critical point; a defect makes the garment unsellable, causes a rejection, or leaves marks when repaired | Collar, placket, front pocket, topstitching on the front, visible zip |

**H — Positioning and handling:** how hard the parts are to guide.

| Degree | Description | Anchors |
|--------|-------------|---------|
| 1 | Straight or gently curved seams; the edge is guided by the machine, a folder or a guide; plies aligned at the ends only | Overlock seams, hemming with a folder |
| 2 | Corners and turns; topstitching at a set margin; aligning notches along the seam; small parts | Edge stitching, sleeve attach on knit |
| 3 | Curve joined to curve or to straight; ease control; matching (stripes, checks, symmetry); several plies; setting one part into another | Collar setting, placket setting, set-in sleeves on wovens |

**J — Judgement:** how much the worker must decide while sewing.

| Degree | Description | Anchors |
|--------|-------------|---------|
| 1 | One fixed method, the same on every piece | Hems, straight seams |
| 2 | Follows marks or notches and adjusts within them, such as spreading ease between notches | Sleeve attach |
| 3 | Must judge shape and balance: shaping, tapering, left–right symmetry, correcting small cutting variance | Collar setting, placket setting |

The factors follow the evidence (research note §2.2, §2.4):
- **H** is the action complexity that predicts defects and time variation.
- **J** is the cognitive complexity.
- **Q** is the consequence that practice uses to separate critical operations.

Fabric is not a factor here, because a family serves many styles. A style's difficult fabric counts in its class (§5).

### 3.3 The grade rule `[P]`

| Grade | Rule |
|-------|------|
| **A** | H + J ≥ `[P 5]` **and** Q ≥ `[P 2]` |
| **C** | H + J ≤ `[P 3]` **and** Q ≤ 2 |
| **B** | everything else |

- **Difficulty decides, consequence gates.** A family reaches A only by being hard to do well (H + J), and hard work whose defects nobody sees (Q = 1) stays B.
- **Consequence alone lifts a family to B, never to A.** An easy family with a critical consequence (Q = 3, H + J ≤ 3), such as sewing a compliance label to a fixed position, is B.

**The running example, scored:**

| Family | Q | H | J | H + J | Grade | Spec v1.1 grade |
|--------|---|---|---|-------|-------|-----------------|
| Placket setting | 3 | 3 | 2 | 5 | **A** | A |
| Collar setting | 3 | 3 | 3 | 6 | **A** | A |
| Sleeve setting (overlock, knit) | 2 | 2 | 2 | 4 | **B** | B |
| Seam join (overlock) | 2 | 1 | 1 | 2 | **C** | C |
| Hemming (flatlock, folder) | 2 | 1 | 1 | 2 | **C** | C |
| Buttonholing (automatic) | — | — | — | — | **none** (not skill-evaluated) | C |

### 3.4 The carry-over check
By definition, a worker who does one of a family's methods to standard does the others to standard. So when grading, the IE asks of each method in the family whether it would score clearly differently from the rest.
- **If one method is clearly harder,** a worker proven on the others could not do it to standard, so it does not carry over. It moves to its own family (or to a family it does carry over with). Otherwise a worker could prove the family on its easy methods and be counted at its hard grade.
- **If the IE judges that it does carry over,** the family keeps one grade, and the IE records the reason.
- **A family whose methods straddle the A line** is the usual sign of a wrong boundary.

### 3.5 Record and change
- **The record.** Each grade is stored with its Q, H and J scores, the IE, the date and a short note. This is the evidence of why a family is A.
- **When it is done.** When a family is created, and again when its methods change or the validation report (§6) lists it.
- **Changes are dated.** A family's grade change is dated master data (group D). The close uses the family grades in force on the first day of the period it evaluates for, so a change never alters a closed period or a grade already in force.

---

## 4. The grade ladder

| Grade | Proven families | Of which Grade A | Of which Grade B or A |
|-------|-----------------|------------------|-----------------------|
| G4 | ≥ 6 | ≥ 2 | |
| G3 | ≥ 4 | ≥ 1 | |
| G2 | ≥ 2 | | **≥ `[P 1]`** |
| G1 | otherwise | | |

- **The change from v1.1 is G2's new condition** (Peter's option b). Difficulty now counts at the rung most workers are on, as in the common pattern of counting operations of every grade (research note §2.1).
- **What it does to the running example:**
  - **Worker A**, proven in Seam join (C) and Hemming (C), becomes **G1** (G2 in v1.1).
  - **Worker B** stays **G1**, and reaches G2 once Sleeve setting (B) is proven.
  - **Worker C** stays **G4**.
- **Whether two C families should still reach G2** is a pay-policy choice for the main project. The parameter could be 0, or G2 could require ≥ 3 families when none is B or A (change proposal, open question Q2).

---

## 5. The style class

### 5.1 What the class means
The class says how hard the style's construction is for an experienced line. It never says how new the style is: the line's runs handle that (DEC-13).

| Class | Meaning |
|-------|---------|
| R1 | Simple construction on normal fabric: little or no work in Grade A families |
| R2 | Moderate: a substantial share of Grade A work, or demanding fabric or construction |
| R3 | Hard: a large share of Grade A work, or demanding fabric together with demanding construction |

### 5.2 Inputs

| Input | What it is | Source |
|-------|-----------|--------|
| **A-share** | SAM of the style's operations in Grade A skill-evaluated families ÷ garment SAM | Computed from the OB |
| **Fabric handling** | *Normal* or *demanding*: slippery, stretch, sheer, heavy or bulky, or needing pattern matching | Set by the IE on the style |
| **Construction** | *Normal* or *demanding*: lining, layered or bulky build-up, matching stripes or checks, tight buyer tolerances | Set by the IE on the style |

- **Shown but not used:** total SAM and the number of operations. Raw processing time did not predict efficiency in the study found (research note §2.6).
- **Demanding construction** covers what Grade A families do not already capture.

### 5.3 The suggestion `[P]`
The system suggests a class from the inputs:

| Suggested class | When |
|-----------------|------|
| R3 | A-share ≥ `[P 40%]`, **or** demanding fabric **and** demanding construction |
| R1 | A-share < `[P 20%]`, normal fabric and normal construction |
| R2 | otherwise |

*Examples:*
- **PS-01:** A-share = (1.60 + 1.80) ÷ 10.00 = 34%, normal fabric and construction, so **R2**.
- **A basic T-shirt** with no Grade A families: **R1**.
- **A polo in a slippery fabric with matched stripes:** **R3**.

### 5.4 Confirmation
- **The IE confirms** the suggestion, or sets another class with a reason, as with grades proposed for workers.
- **A style without a confirmed class** runs with its suggested class and is listed for the IE. This replaces v1.1's flat default of R1 (change proposal, open question Q3).
- **When the inputs change,** for example a new OB version that adds Grade A operations, the suggestion is recalculated. A confirmed class stays until the IE changes it, and the difference is listed.
- **A run uses the class in force on its first day** (DEC-21a). Familiarity, the start rule and run overrides work as now (spec §8.2).

---

## 6. Validation

Reports only: they list, the IE decides. They belong on the shadow-mode watch list and stay after go-live.

### 6.1 Family check
Per skill-evaluated family, beside its grade:
- **Learning:** the median gross earned minutes learners needed to be proven. Learners are workers whose first credits in the family came after the IE start date.
- **Reach:** the share of learners proven within `[P 60]` days of their first credit.
- **Quality:** the defect rate of all workers, and of proven workers.
- **Spread:** the range of family efficiency between proven workers (interquartile range).

The figures are grouped by grade. A family whose learning figures sit with another grade's families is listed for review. The practice pattern is about 24, 20, 16 and 12 days to 75% efficiency from the hardest grade to the easiest (research note §2.4); the factory's own figures replace it.

### 6.2 Style check
Each finished run's observed efficiency by day against its curve (spec §8.3) is already reported. This framework adds:
- grouping by confirmed class and by the inputs (A-share band, fabric, construction), so the thresholds of §5.3 can be tuned;
- the share of styles whose confirmed class differs from the suggestion, per IE.

### 6.3 Tuning
- **Thresholds:** the IE adjusts the thresholds of §3.3 and §5.3 by dating new parameter versions (DEC-21).
- **Grades and classes:** a grade or class itself changes only by the IE's dated decision (§3.5, §5.4).

---

## 7. Parameters

| Parameter | Start value | Group | Read on |
|-----------|-------------|-------|---------|
| Grade A threshold: H + J, minimum Q | 5, 2 | B | period's first day |
| Grade C threshold: H + J | 3 | B | period's first day |
| G2: minimum families of Grade B or A | 1 | B | period's first day |
| Style suggestion: A-share bands | 20%, 40% | B | the date the suggestion is made |
| Family check: reach window | 60 days | B | report date |

Family scores and grades, and style fabric, construction and confirmed class, are master data (group D), owned by the IE.

---

## 8. What this framework does not do
- **No difficulty per method or operation,** and no difficulty coefficient on pay: earned minutes stay pure (DEC-10).
- **No automatic grade or class changes.** Data proposes, the IE decides (spec principle, DEC-29).
- **No plant-level novelty in the class.** A line's first garment of a new product type is a run override, as now.
- **No allocation rules from grades.** Allocation reads proven families.

---

## Change log

| Version | Date | Change |
|---------|------|--------|
| 0.1 | 2026-12-25 | First version, from research note v0.2 and Peter's decisions of 2026-12-25. |

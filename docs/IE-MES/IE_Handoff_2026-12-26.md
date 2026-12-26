# IE-MES — Handoff before the Next Review

**Date:** 2026-12-26 · **Status:** working note, not a design. The rules stay in the spec, the code-level facts in
`docs/modules/`. Archive this note once both reviews below are written into the documents.
**Next, announced by Peter on 2026-12-24:**
1. Peter's proposal of changes and enhancements to **skill evaluation** and other IE aspects.
2. Peter's proposal for the **self-funding check, or an alternative** to it.

Neither proposal has been received. Nothing in §3 and §4 is a decision.

---

## 1. State

| Module | Version | Module doc |
|---|---|---|
| `mes_capture` | 18.0.2.2.0 | `docs/modules/mes_capture.md` |
| `mes_terminal` | 18.0.1.1.0 | `docs/modules/mes_terminal.md`; device checks wait for the hardware |
| `ie_base` | 18.0.3.4.0 | `docs/modules/ie_base.md` |
| `ie_time` | 18.0.6.0.0 | `docs/modules/ie_time.md` |
| `ie_quality` | 18.0.5.0.0 | `docs/modules/ie_quality.md` |
| `ie_skill` | 18.0.2.0.0 | `docs/modules/ie_skill.md` |
| `ie_incentive` | 18.0.4.0.0 | `docs/modules/ie_incentive.md` |
| `qms_quality_report_mes` | 18.0.1.0.0 | `docs/modules/qms_quality_report_mes.md` |

- Every v1 IE module is built, tested and checked on screen, on the **test instance only**. The code is committed.
- The state of each function: the *Built in* column of `IE_Module_Function_Map_v1.1.md`.
- **Tests.** Upgrading `ie_time` runs `ie_time`, `ie_quality`, `ie_skill` and `ie_incentive`: 156 post-tests expected
  (53 + 49 + 26 + 28; the last full run, before `ie_incentive` step 4, gave 153). Acceptance cases: 71, calculator 49.

**Not yet seen on screen,** because no period has been closed: real evaluations, grade proposals with *Approve* and
*Reject*, the skill matrix with data, a closed monthly record and its sheet. Only the tests cover them.

**The first close.** December 2026 can close from 1 January 2027. On the test instance it still needs:
- *Attendance Complete Through* = 31 December (now 16 December);
- the 8 waiting grant requests approved or refused, those dated in December at least;
- a look at *Paid Time to Check*: three worker-days have output without attendance.

A close is final, there is no reopening. If the review changes the skill rules, closing before or after the change
decides which rules December's evaluations are made with.

---

## 2. Skill as built

Rules: spec §9, §11.2. Reasons: rationale §7. Design: technical design §8 (TD-83). Cases: TC-SK-01 to 14. Code: `ie_skill`.

**The chain, at each period close:**

| Step | Rule | Code |
|---|---|---|
| 1. Evaluate | Per worker and family, over the 60 days ending on the period's last day. Efficiency = net earned minutes ÷ the family's share of NAM; defect rate = defective ÷ credited pieces | `ie.skill.evaluation._ie_evaluate` |
| 2. Judge | At least 600 gross minutes and some credited production, else *not evaluated*. **Proven** at 80% or more with a defect rate of 1.5% or less; otherwise **below** | same |
| 3. Keep | The latest judged result stands. A family not worked in, or with too little work, keeps its result | `ie.skill.family._ie_apply` |
| 4. Grade | From proven skill-evaluated families: G4 = 6 with 2 of Grade A; G3 = 4 with 1; G2 = 2; else G1 | `ie.skill.family._ie_profile` |
| 5. Propose | An upgrade or downgrade in the next month's record while the profile's grade differs from the approved one, at every close | `ie.worker.period._ie_close` |
| 6. Decide | The IE approves, rejects with a reason, or sets a grade by hand; it applies to the whole current month | `_ie_decide_proposals`, `_ie_set_grade` |
| 7. Inactivity | 365 days without credits or a grade by hand: results reset, grade G1 | `_ie_active_workers`, `ie.skill.family._ie_reset` |

**Parameters,** dated, changeable without code: `ie.window_days` 60, `ie.min_volume` 600, `ie.eff_min` 0.80, `ie.dr_max`
0.015, `ie.grades`, `ie.inactive_days` 365. The code accepts only grades G2 to G4 in `ie.grades` and only these two
minimums per grade (families, Grade A families).

**What reads skill,** and so moves with it:
- the **learner leeway** (`ie_incentive`): families proven on the month's first day get none;
- the **payroll read**: the approved grade;
- the **worker's monthly sheet**: the grade and each family's state;
- **Runs against Curve**: the *Proven Families* filter;
- the family share of NAM behind the efficiency comes from `ie_time` (bundle minutes), the defect figures from `ie_quality`.

**What a change would touch:**

| Change to | Where |
|---|---|
| A value | The parameter only, dated on a month's first day; spec §12 and the calculator's `P` if the starting value changes |
| The evaluation (window, criteria, measure) | Spec §9.2–9.3; `_ie_evaluate`; calculator `efficiency`, `family_result`; TC-SK-01 to 07, 11 |
| Results per family (levels, decay, lapse) | Spec §9.4, §9.7; `ie.skill.family` and its selection; leeway, sheet and filters above; TC-SK-07 to 10 |
| The grade (rules, number of grades) | Spec §9.5; `_ie_grade_rules`, `_ie_profile`, the `GRADES` selection; calculator `grade`; payroll's `GRADE` scale; TC-SK-12 |
| Proposals and decisions | Spec §9.6; `ie.worker.period`, `ie.grade.decision`, the wizard; TC-SK-08, 09, 13, 14 |

**Decided before, to be named if a proposal reverses it** (each with its reason in the rationale §7 and §14):
- skill from efficiency on paid time, not from pace, since the worker controls the scans (DEC-28);
- no levels within a family (ILUO), no tiers by machine class (DEC-29);
- no lapse per family: not working in a family never lowers it (DEC-29 revised);
- the IE approves grades, not families (DEC-29 revised);
- no grades by hand at the start (spec §9.8);
- the bonus carries no skill multiplier (DEC-30);
- families on automatic machines are not skill-evaluated (DEC-12);
- attendance is the clock (DEC-46).

**Known weak spots,** watched rather than solved:
- repairs, credits by hand and moved credits raise a family's efficiency on mixed days (TD-OPEN-16);
- a day's last bundle without a finish scan can take up to 3 × its standard time (TD-OPEN-17);
- repair time against the SAM is unknown (OPEN-17, TD-OPEN-19);
- the values above are starting values, not calibrated (OPEN-01).

---

## 3. Self-funding: Claude's input of 2026-12-24, not agreed

What exists: the v0.6 formula, labour cost per earned minute = (base wages + incentive paid + allowances) ÷ Σ earned
minutes, by month (`Archive/IE_Business_Logic_Spec_v0.6.md` §11.8, worked numbers in the archived rationale §13).
Payroll's requirements plan the labour cost per period for it (FR-49).

**Three limits of that formula for deciding on the scheme:**
1. **No baseline.** Earned minutes exist only once workers scan. The first shadow months, without a bonus, are the only
   "before".
2. **Bonus for output already given.** Workers above the threshold today earn a bonus without any improvement.
3. **A bonus is already paid** on hand-counted pieces. The scheme's cost is the difference, not the whole new bonus.

**Break-even of the rate.** With W the labour cost of a paid minute, r the pay of an excess minute, e the efficiency and
θ the threshold, and no leeway, ramp or grants, the cost of an earned minute above the threshold is
(W + r × (e − θ)) ÷ e. It stays at or below its value at the threshold, W ÷ θ, as long as **r ≤ W ÷ θ** (1.43 × W at 70%).

That is a weak test for a worker already above the threshold. Example with r = W: a worker at 80% costs 1.25 W per earned
minute without a bonus and 1.375 W with it. Their cost returns to 1.25 W only at 120%. So the mix of workers matters
more than the average.

**Proposed then:** a design note with worked examples; a what-if by rate over shadow or simulated months; IE supplies the
minutes, payroll the money, in a small module between them.

**Open question put to Peter:** what better efficiency brings in practice: more orders on the same lines, less overtime,
or both. Monthly wages are mostly fixed, so the return comes through one of these.

---

## 4. Working through the proposals

- One proposal at a time, as in earlier reviews: check each point against the code and the decisions in §2, state what it
  reverses, recommend, then wait for Peter's decision.
- Then the workflow of the function map: decide → spec → rationale → function map → cases and calculator → technical
  design → module doc → code, with Peter's review in between and dated rows the same day.
- **Waiting besides these two:** payroll's design for reading excess minutes and the grade (TD-OPEN-12); manual scan
  transfer (MES-14); the row-lock test (TD-OPEN-18); then the rest of `docs/Roadmap — Path to Shadow Mode v0.1.md`.

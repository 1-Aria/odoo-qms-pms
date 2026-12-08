# Pay Policy

v0.9 · Dec 5, 2026 · @Peter

This policy sets the company's pay rules: what each employee group is paid, how each component is calculated, and how it is treated for social insurance (SI), overtime (OT) and personal income tax (PIT). It is the business input for the payroll module; the legal limits it works within are in the Vietnam Payroll Regulation Reference.

> **v0.9 (Dec 5, 2026):** the minimum wage rises to 4,040,000 on 1 January 2027 (Decree 399/2026/NĐ-CP). Every base salary rises to it, and productivity and performance pay absorb the rise, so each person's monthly total stays the same; totals below the new minimum rise to it, and the training allowance falls by the same amount (§14.7). Figures elsewhere in this policy are those of 2026 unless §14.7 says otherwise.
>
> **v0.8 (Nov 30, 2026):** the go-live decisions of Nov 27–30. The base salary stays 3,700,000 for everyone (OPEN-23 decided). Attainment is entered as 100% until IE is live. The pay groups are workers, production support and office; there are no daily-paid workers. Production support and office are paid on step ladders. Probation is paid at 100%. The contract names productivity and performance pay without a level or an amount. The employees who sign in November get a labour contract from 1 November 2026, and everyone else is casual work: no SI, no PIT withheld, not posted in the accounts. Paid leave and public holidays pay the base salary only, and casual work has neither. Piece pay is added, alone or beside a monthly amount. The rehearsal before go-live is a full dry run of November.
>
> **v0.7 (Nov 19, 2026):** salary advances are limited to a share of the pay earned so far in the month and offered to the pay groups the company names, workers for now; they are paid through the same payment list as payday (§11, OPEN-22 decided). The rest is v0.6.
>
> **v0.6 (Nov 2026):** November 2026 is the company's first payroll cycle since becoming independent, and it is run on this policy in the payroll module, not modelled on the previous payroll's figures (Peter, 2026-11-11). v0.6 adds the contract types and hiring paths (§14), payment by bank transfer and the identification each employee needs (§11), attendance corrections reviewed with the payroll (§7), and the planned rise of base salaries (§3.1, §4, OPEN-23, OPEN-24).

It has two layers (§2). The **current scheme** is the company's real pay: everyone's base salary and SI base is 3,700,000, and the rest of their pay is variable pay. It is structured to be as consistent with the law as that pay allows, it remains legally questionable, and it is what goes live. The **target policy** is the ideal structure, to be designed and decided later as a business decision. v0.4 extended the current scheme to production support, office and management (§4); v0.5 adds salary advances (§11). Change log at the end.

Once in force, the current scheme becomes three official documents: the **salary scale and pay table** (Labor Code Art. 93), the **pay regulation** (quy chế lương) and the **bonus regulation** (Art. 104). Before they apply, the scale and the bonus regulation must be discussed with the worker representative organisation and published at the workplace.

**Conventions** (same as the IE spec)

- `[P]`: configurable parameter, stored with an effective date. Values are the current proposal.
- `[OPEN-n]`: undecided item, listed in §13. IDs from earlier versions are kept.
- Amounts are VND per month unless stated.

## 1. Scope

The policy covers the garment company's employees in three pay groups, plus owners and managers paid without a labour contract. Each contract names its pay group.

| Group | Who | Pay structure |
| --- | --- | --- |
| Workers | Production: sewing, cutting, ironing, finishing and helper roles | Base salary, productivity pay, efficiency bonus (§3); piece pay for work paid by output |
| Production support | Line leaders, line QC in quality management, facility staff (outside the IE incentive) | Base salary + performance pay, by step (§4) |
| Office and management | HR, warehouse, administration, managers | Base salary + performance pay, by step (§4) |
| Owners and managers without a labour contract | Paid a salary, contributing as managers | Salary set by the owners; own contribution profile (§6) |

No one is paid by the day (§5).

- **Pay period:** calendar month. **Payday:** `[P day 10 of the following month]`. Salary advances during the month on request (§11).
- **Workplace region:** phường Chi Lăng, An Giang, Region IV: minimum wage 3,700,000 a month from 1 Jan 2026, 4,040,000 from 1 Jan 2027 (§14.7).
- **Out of scope in v1:** the trading company's employees.

## 2. Actual pay, current scheme and target policy

The module must pay what employees are actually paid today; the scheme is the structure that justifies that pay, and it can be restructured later without changing the pay.

**Actual pay** is what employees have come to expect:

| | Entry worker | Skilled worker | Production support, office, management |
| --- | --- | --- | --- |
| Monthly pay for a full month | 4,500,000 | 5,000,000 to 6,500,000 | Their agreed amount (step, §4) |
| Hourly base for OT | That amount ÷ 208 | That amount ÷ 208 | That amount ÷ 208 |
| SI base | 3,700,000 | 3,700,000 | 3,700,000 |

**The current scheme** (§3–§11) pays exactly this at normal output or a full score. It is the company's real pay, made as consistent with the law as that pay allows, and it is legally questionable (§3.4, §4.3). It is the base: any change to it is a later decision. The company effectively started on 24 Oct 2026, so the scheme is written into the labour contracts signed from 1 November 2026 (§3.6, §14).

Agreed pay that is not on a level or step (for example a worker at 4,700,000 or 7,000,000) is kept exactly as agreed: the person's productivity or performance pay is their agreed amount less the base, without rounding to a level, and HR reviews these people's placement (OPEN-20).

**The target policy** (§12) is the ideal, correct structure, to be designed and decided later as a business decision. The payroll module enforces neither layer: every classification is configuration, so moving from one to the other changes data, not code.

## 3. Current scheme for workers

Decided by Peter on 2026-10-30: option A of v0.2 (variable skill pay, SI base 3,700,000), with the 800,000 that v0.2 paid as travel and housing support folded into the same variable component.

### 3.1 Components

| Component | Amount `[P]` | SI base | OT base | PIT | Paid by |
| --- | --- | --- | --- | --- | --- |
| Base salary | 3,700,000 | Yes | Yes | Taxable | Paid days |
| Productivity pay | Level amount (§3.2) × attainment | No | Yes, at the amount earned | Taxable | Days worked and attainment |
| Efficiency bonus | Output above the target: IE units × rate; an entered amount until IE is live | No | No | Taxable | Monthly result |
| Piece pay | Output × piece rates, entered monthly; alone or beside a monthly amount | No | No | Taxable | Monthly output |
| One-time bonus | Entered, approved by the director | No | No | Taxable | Per decision |
| Annual (13th-month) bonus | §9 | No | No | Taxable | Once a year |

- **Base salary** equals the Region IV minimum. When the minimum rises, the base rises with it, and the level amounts are reviewed then, by decision, not by formula. For 1 Jan 2027 the decision is to absorb the rise: the base becomes 4,040,000 and the level totals stay (§14.7).
- **The base stays 3,700,000** for every group at go-live (Peter, 2026-11-27). The rise to 4,500,000 planned in v0.6 is not made (OPEN-23 decided). A later rise is a new dated version of the base scale (§14.5); each level's total stays, so productivity pay falls by the same amount.
- **Piece pay** pays for output by piece rates: for workers paid only by what they produce (casual output work, §14.1), or beside a monthly amount (Peter, 2026-11-30). It is not in the OT base. Output above a target, for workers on a level, is the efficiency bonus, never piece pay.
- No travel or housing support, no OT supplement and no attendance bonus in the current scheme: none is part of today's pay. Each stays available as configuration (Requirements FR-63; target policy §12).

### 3.2 Productivity pay

```latex
\text{Productivity pay} = (\text{level total} - \text{base}) \times \frac{\text{days worked}}{\text{standard days}} \times a
\qquad a = \min\!\left(1,\ \frac{\text{output}}{\text{target}}\right)
```

| Level | Level total `[P]` | Productivity pay at target (total − 3,700,000) |
| --- | --- | --- |
| Entry | 4,500,000 | 800,000 |
| S1 | 5,000,000 | 1,300,000 |
| S2 | 5,500,000 | 1,800,000 |
| S3 | 6,000,000 | 2,300,000 |
| S4 | 6,500,000 | 2,800,000 |

- **Level:** HR certifies each worker's level and reviews it every `[P 6 months]`. IE skill data is a suggestion; the decision is HR's. New workers start at Entry. A worker whose agreed pay is not a level total keeps it exactly (§2).
- **Attainment a:** the month's output against target over the worker's **measured work**, capped at 100% `[P cap]`. Days on unmeasured work (training others, samples, off-site work, maintenance stops) are left out of both output and target, so they neither raise nor lower *a*. Absence does not lower *a* either; the days worked handle it.
- **Until IE is live, attainment is entered as 100% for every worker** (Peter, 2026-11-28). The piece counts kept by hand pay the efficiency bonus above the target, not attainment. **Once IE is live:** IE's monthly figures over net available minutes (IE spec §11), so off-standard time is already excluded `[OPEN-18]`. Until then productivity pay does not vary, which is the risk §3.4 describes; the 6-month check (below) reports it from the sixth month.
- **Target:** set where an experienced worker at her certified level normally arrives, and **at or below the IE incentive threshold**, so that productivity pay covers output up to target and the efficiency bonus covers output above it, with no overlap `[OPEN-18]`.
- **Overrides:** HR may correct a month's attainment with a recorded reason (for example a machine breakdown not booked as off-standard). Overrides are visible in the run review.
- **OT base:** base salary + (level total − base) × *a*. That is the month's actual wage for the job (Decree 145 Art. 55), so a worker at target earns OT on the full 4,500,000 to 6,500,000, as today.
- **SI base:** excluded, because it varies with productivity (Decree 158/2025 Art. 7). That holds only if it actually varies: a target that every worker always reaches turns it into a fixed amount, which belongs in the SI base. The module warns when a worker is paid at 100% for `[P 6]` months running (Requirements §7).

### 3.3 Worked examples

From the acceptance test cases (group G), full month unless stated.

| Case | Entry, at target (G01) | S4, at target (G02) | S4, a = 80% (G03) | Entry, 2 days absent (G04) |
| --- | --- | --- | --- | --- |
| Base salary | 3,700,000 | 3,700,000 | 3,700,000 | 3,415,385 |
| Productivity pay | 800,000 | 2,800,000 | 2,240,000 | 738,462 |
| OT (20 h or 30 h on workdays) | 649,038 | 1,406,250 | 1,285,096 | 649,038 |
| Efficiency bonus | 300,000 | 1,000,000 | 0 | 300,000 |
| Gross pay | 5,449,038 | 8,906,250 | 7,225,096 | 5,102,885 |
| Employee insurance (on 3,700,000) | 388,500 | 388,500 | 388,500 | 388,500 |
| Net pay | 5,060,538 | 8,517,750 | 6,836,596 | 4,714,385 |
| Employer cost | 6,318,538 | 9,775,750 | 8,094,596 | 5,972,385 |

At target, pay and OT match today's to the dong (4,500,000 ÷ 208 × 150% × 20 = 649,038). Annual leave and public holidays pay the base salary only: two leave days cost an Entry worker 61,538 of productivity pay (TC-G05).

### 3.4 Assessment

| Part | Strength | Risk |
| --- | --- | --- |
| Base at the minimum wage | Lawful | No headroom: it must follow each minimum-wage rise |
| Productivity pay | The law's own category for pay that counts for OT but not SI; one component instead of three | Holds only if it varies. If the target is never missed, it is a fixed amount and the SI base should include it, with back-payment and fines (Decree 274/2025) if an inspector finds so |
| Efficiency bonus | Art. 104 bonus above target | The bonus regulation must be written and published |
| Leave and holidays at the base salary | As today; the contract states only the base as an amount | Leave and holiday pay follows the contract salary at the time (Decree 145 Art. 67.2). While productivity pay is always 100% it looks like fixed contract salary, and leave should then include it |
| SI base at 3,700,000 | Lawful for this structure | Workers' sickness, maternity and pension benefits follow 3,700,000, not their full pay |

This is an analysis of the rules for system design, not legal advice. The accountant or a labour lawyer reviews the pay regulation before workers sign.

### 3.5 What changes for workers

- **At normal output, nothing:** the same monthly pay and the same OT pay.
- **Until IE is live, nothing at any output:** attainment is entered as 100% (§3.2).
- **Below target, once attainment is measured, pay is lower**, down to the 3,700,000 base at zero attainment. This is the change the contract and the pay regulation must explain: today's 4,500,000 is in practice guaranteed; under the scheme, the part above 3,700,000 is earned by output.
- **Leave and holidays** pay the base salary only, as today: 3,700,000 ÷ 26 = 142,308 a day (142,000 until now; Peter, 2026-11-30). Which components a leave day pays is configuration (§7).

### 3.6 Putting it in place

- **The labour contract**, printed from the payroll module (§14.6): base salary 3,700,000 as an amount; productivity pay named, *theo Quy chế trả lương*, with no level and no amount (Circular 10/2020 Art. 3.5.c2; Peter, 2026-11-20); the efficiency bonus and other bonuses by reference to the bonus regulation. The level is set and reviewed under the pay regulation (§3.2), so a level change needs no annex. Contract, SI declaration and payslip then agree.
- **Consent:** the contract needs each worker's signature. Because the part above the base becomes output-dependent once attainment is measured, explain the target and how attainment is measured, and show a payslip example.
- **Pay regulation and bonus regulation:** written, discussed with the worker representative organisation and published (Labor Code Arts. 93, 102, 104). The targets per operation or line are part of the pay regulation's annex.

### 3.7 Today's pay items in the scheme

| Today | Becomes |
| --- | --- |
| Base salary 4,500,000 and up | Base salary 3,700,000 + productivity pay at the worker's level |
| Pieces pay: per piece above a threshold, counted by hand | Efficiency bonus: entered amount until IE is live, then IE units × rate |
| Pay of workers paid only by output (contract wage 0) | Piece pay, entered monthly (§3.1) |
| Bonus hours: off-site work and forgotten scans | Not a pay item. Attendance corrections and off-site work registrations (Attendance §5.4, §8.3); the hours are then paid as normal time or OT |
| Bonus pay: paid holidays | Attendance: the public holiday status counts as paid days |
| Bonus pay: director-approved one-time bonus, project completion bonus | One-time bonus (§3.1), with the approver recorded |
| Bonus pay: 13th-month bonus | Annual bonus (§9) |
| Bonus pay: uniform deductions | Damage compensation for unreturned company property, after the work-rules process (§10) |
| Skill bonus on skill levels (`x_bonus_amount`) | Productivity pay levels S1–S4 |

## 4. Current scheme for production support, office and management

Decided by Peter on 2026-10-30: the same structure as workers. Each role's step sets its monthly amount; the amount is paid as the 3,700,000 base salary plus performance pay scored monthly.

### 4.1 Step amounts

The ladders are today's pay (Peter, 2026-11-28); they replace v0.7's grade table G1–G6, whose amounts were placeholders.

| Ladder | Who | Step 1 | Step 2 | Step 3 | Step 4 | Step 5 |
| --- | --- | --- | --- | --- | --- | --- |
| Line leaders | Line leaders in production, quality management and facility | 6,000,000 | 7,000,000 | 8,000,000 | 9,000,000 | |
| Office | HR, warehouse, administration | 5,000,000 | 5,500,000 | 6,000,000 | 6,500,000 | 7,000,000 |
| Management | Managers | Individual | | | | |

- Amounts are `[P]`. A person whose agreed pay is not a step keeps it exactly, on the contract (§2), and is on HR's review list `[OPEN-20]`. That includes, for now, the line QC and facility staff of production support, who have no ladder of their own. Management amounts are set individually on the contract.
- **Line leaders** are outside the IE incentive (Peter, 2026-10-30).
- New hires start at step 1 unless HR records a reason for a higher step. Steps do not move down.

### 4.2 Components

| Component | Amount `[P]` | SI base | OT base | PIT | Paid by |
| --- | --- | --- | --- | --- | --- |
| Base salary | 3,700,000 | Yes | Yes | Taxable | Paid days |
| Performance pay | (step amount − 3,700,000) × score | No | Yes, at the amount earned | Taxable | Days worked and the month's score |
| One-time bonus, annual bonus | As for workers (§3.1, §9) | No | No | Taxable | Per decision |

```latex
\text{Performance pay} = (\text{step amount} - \text{base}) \times \frac{\text{days worked}}{\text{standard days}} \times s
```

- **Score s:** the month's performance score, capped at 100% `[P cap]`, entered by the employee's manager; the director scores managers. Until written KPIs exist per role, the manager enters the score directly, which in practice will usually be 100% `[OPEN-21]`.
- **OT base:** base salary + (step amount − base) × *s*, so a full score pays OT on the full amount, as today.
- **The contract** states the base salary as an amount and names performance pay *theo Quy chế trả lương*, without a step or an amount, as for workers (§3.6).
- **SI base:** 3,700,000.
- **The 6-month check** (a variable component paid at 100% for 6 months running) has its own level for staff, set to *note* while no KPI scoring exists `[P]`, so it does not stop every run. Workers keep it at *warning*.
- Duty allowances, the phone lump-sum and the KPI bonus are not part of today's pay; they belong to the target policy (§12).

### 4.3 Assessment

The structure is the same as the workers' productivity pay, and the law's category is the same: salary that varies with performance. It is weaker here, and the weakness grows with pay:

- **No output measure.** A monthly score that is always 100% makes performance pay a fixed salary, which belongs in the SI base.
- **The share outside the SI base is large.** Contributions that would be due if it were reclassified, about 34% of the excluded amount (SI, HI, UI and union fee; SI and HI capped at 50,600,000), per person per month:

| Role | Pay | Outside the SI base | Due if reclassified |
| --- | --- | --- | --- |
| Office, step 5 | 7,000,000 | 3,300,000 (47%) | 1,122,000 |
| Line leader, step 3 | 8,000,000 | 4,300,000 (54%) | 1,462,000 |
| Factory manager (individual) | 45,000,000 | 41,300,000 (92%) | 14,042,000 |
| General manager (individual) | 70,000,000 | 66,300,000 (95%) | 16,334,000 |

- **It is visible from outside.** PIT returns declare the full income; for a manager they show 45,000,000 against an SI base of 3,700,000 (TC-G13).
- **A flat scale.** A published salary scale (Art. 93) that gives every job the same 3,700,000 salary does not reflect job differences.

This is the current reality, recorded as it is. The target policy (§12) is where it gets corrected.

## 5. Daily-paid workers

Not in use: no one is paid by the day at go-live (Peter, 2026-11-28). The rules below apply if the company hires on a daily rate later.

- Paid a daily rate `[P]` × paid days. A daily rate must be at least the hourly minimum wage (17,800) × the day's normal hours.
- OT hourly base = daily rate ÷ 8, at the statutory factors.
- No productivity pay `[OPEN-15]`.
- Contracts of 1 month or more join SI, HI and UI; the base for a daily-paid contract is the time-based monthly wage it implies `[to confirm with the SI office]`.
- PIT: flat 10% on payments of 5,000,000 or more for contracts under 3 months, unless the employee has filed the commitment form.

## 6. Owners and managers without a labour contract

- Salary set by the owners, entered on the person's pay profile.
- They contribute as enterprise managers: SI and HI, no UI, on a declared base `[P per person]` that need not equal the salary paid, floored at the reference level `[to confirm with the SI office]`.
- PIT on the salary as employment income, progressive, with family deductions.
- Everything that differs from an employee lives in the person's contribution profile; no special pay rule is needed.

## 7. Attendance and paid days

Everyone is paid by the same formula; only the source of days differs between groups.

```latex
\text{Salary for the month} = \text{salary} \times \frac{\text{paid days}}{\text{standard days}}
```

- **Standard days:** `[P 26]`, fixed, as in today's contracts. The module can instead use each month's scheduled working days; changing it needs the employees' consent, because it changes pay.
- **Each component has its own days:** the base salary is paid by paid days; productivity pay, performance pay and the training allowance by days worked. Paid leave, public holidays and paid breaks therefore pay the base salary only. Who has paid leave and holidays is set per participant type; casual work has none (§14.1).
- **Paid days** = days worked (including registered off-site work) + paid leave days + public holidays on working days + statutory paid break minutes, less late minutes beyond the grace period (Attendance §9).
- **Unpaid days** (unpaid leave, unexcused absence) and SI-paid leave (sickness, sick child, maternity) reduce paid days; the SI fund pays the SI-paid leave.
- Sources of days: scans. Employees the company names are paid for every scheduled day except registered leave, without scanning; until they are named, office and management are paid by scans too (Peter, 2026-11-30).
- **Attendance corrections:** a forgotten check-in or check-out, off-site work or other time added by hand is entered as an attendance with its reason. The payroll review lists each employee's corrected days, and the reviewer's note is their approval. This replaces the *bonus hours* of the previous payroll.

## 8. Overtime and night work

OT is paid on the OT base at the statutory rates, for hours approved in advance and attended.

```latex
\text{OT pay} = \frac{\text{OT base}}{208} \times \text{factor} \times \text{hours}
```

| Situation | Factor |
| --- | --- |
| OT on a workday | 150% |
| OT on a weekly rest day | 200% |
| OT on a public holiday or paid leave day | 300% |
| Normal hours at night (22:00–06:00) | +30% |
| Night OT, workday | 200%; 210% after daytime OT that day |
| Night OT, rest day / holiday | 270% / 390% |

- **OT base** = the components flagged *in OT base*: base salary + productivity pay earned for workers (§3.2); base salary + performance pay earned for other roles (§4.2). Piece pay, bonuses and welfare items are excluded. The OT base is not prorated by paid days.
- **Paid OT hours** = the lower of approved and attended OT hours. Approval records the employee's agreement.
- **Hour limits:** 40 hours a month and 300 hours a year (textile and garment); the attendance system blocks requests beyond them by default. Notify the provincial labour authority within 15 days of passing 200 hours a year.
- OT worked beyond the limits is still paid; the excess is taxable.
- Office and management roles are eligible when approved `[OPEN-10]`.

## 9. Welfare, annual bonus and other benefits

| Benefit | Who | Amount | Notes |
| --- | --- | --- | --- |
| Canteen meal | All | In kind | Not on the payslip; PIT-free |
| Childcare support | Workers with children under 6 | `[P]` | Whether to offer it `[OPEN-11]` |
| Life-event support (wedding, bereavement, sickness) | All | `[P]` per event | Outside SI and OT |
| Annual (13th-month, Tet) bonus | All | `[P about one month's salary]`, scaled by months worked in the year | Art. 104 bonus, in the bonus regulation |
| One-time bonus (project completion, director's award) | Named employees | Per decision | Art. 104 bonus; each payment records the approver |

- No cash meal allowance: meals are provided in kind.

## 10. Deductions and contributions

Only statutory deductions, union dues for members and damage compensation may be taken from pay (Labor Code Art. 102). Fines are forbidden (Art. 127).

| Item | Employee | Employer | Base |
| --- | --- | --- | --- |
| Social insurance | 8% | 17.5% | SI base, capped at 20 × reference level |
| Health insurance | 1.5% | 3% | SI base, same cap |
| Unemployment insurance | 1% | 1% | SI base, capped at 20 × regional minimum wage |
| Union fee | – | 2% | SI base; owed with or without a grassroots union |
| Union dues | 0.5%, members only, capped `[P 253,000]` | – | SI base |
| Personal income tax | Withheld monthly | – | Taxable income after deductions |
| Damage compensation | At most 30% of the month's pay after insurance and PIT | – | Work-rules decision (Art. 129) |

- **SI base** = the components flagged *in SI base*, never below the regional minimum wage, from each person's contribution profile. Probation *contracts* are outside compulsory SI; probation written into a labour contract is not.
- **Union:** there is no grassroots union yet, so no employee is a member and no dues are deducted. Membership is a flag on the employee, ready for when a union is formed. The 2% employer fee applies now.
- **Uniforms:** a uniform is company property issued for work. The work rules require its return on leaving and set its value per set `[P]`. A uniform not returned is a loss of company property: after the work-rules process, the decided amount is deducted as damage compensation, within the 30% cap, with any excess carried to the next payment. A charge made *because* the worker resigned early is a penalty and is not deducted.
- **PIT:** the employee registers dependents with HR; the company withholds monthly and handles year-end finalisation for employees who authorise it.
- No other deductions are taken from pay. Salary advances are not deductions: they are part of the month's pay paid early, settled on the payslip (§11).

## 11. Pay administration

Each month's pay is calculated from closed attendance and IE figures, approved, then paid by bank transfer with a written payslip.

- **Probation:** paid at `[P 100%]` of the salary for the job, for every pay group (Peter, 2026-11-21); the law's floor is 85%. Probation lasts no longer than the law allows for the job (Labor Code Art. 25): 6 working days for jobs without a required qualification, 30 days for jobs needing vocational or technical qualifications, 60 days for jobs needing a college degree or higher, 180 days for enterprise managers. A separate probation contract has no compulsory SI; a probation clause inside the labour contract does. The rate applies to the base salary and to productivity or performance pay.
- **Monthly close:** attendance exceptions cleared, OT approvals complete, attainment recorded for every worker (100% until IE is live, §3.2) and a score for every other employee, efficiency bonuses and piece pay entered, IE incentive units final before calculation. Payroll is reviewed by HR and approved by `[P director]` before payment.
- **Payslip:** every employee receives a written payslip each month showing each earning, the attainment or score behind variable pay, OT and night pay, each deduction and net pay (Art. 95).
- **Payment:** monthly, by bank transfer on payday, for every labour, probation and training contract; each such employee needs a bank account in their own name (a checklist item for the go-live). Casual work may be paid in cash. Cash payments of 5,000,000 or more are not deductible for corporate income tax.
- **Identification:** every employee needs their personal identification number (CCCD), which is also their SI number and tax code. For labour, probation and training contracts a payslip without it cannot be approved; for casual work a missing CCCD is reported in the payroll review without blocking the pay, and HR keeps collecting it, since it is needed to report the income paid (Peter, 2026-12-02).
- **Salary advances** (Labor Code Art. 101): an employee may ask for part of the month's pay in advance, interest-free.
  - **Who:** employees of the pay groups the company names `[P workers]`. Others receive no advance.
  - **Limit:** at most `[P 50%]` of the pay earned in the month up to the day before the advance is paid: the monthly amount (base + productivity or performance pay at 100%) × days worked ÷ standard days, less advances already taken in the month. Days worked come from attendance, so attendance up to that day is imported before advances are approved. A larger request needs a note from the approver.
  - **Approval:** `[P HR manager]`; batch advances for a group (for example all workers on a fixed day) are approved together.
  - **Payment:** through the same payment list as payday, on `[P the 15th]` or on request: by bank transfer, or in cash where the employee's work is paid in cash (casual work).
  - **Settlement:** the advance is part of the month's pay, not a deduction. The payslip shows the net pay, the advances already paid and the remainder to pay on payday. SI and PIT are calculated on the month's pay as usual.
  - **An advance larger than the month's net pay** is settled up to the net pay; the rest is settled first in the next month. For a leaver, an unsettled remainder is agreed with the employee in writing.
- **Corrections:** an error found after payment is corrected in the next month's payroll as a separate line, with the period it belongs to. Closed months are not recalculated.
- **Leavers:** final pay, including the partial month's productivity pay and efficiency bonus and pay for untaken annual leave (contract salary of the previous month ÷ standard days, per day), within 14 working days of the last day. Unreturned uniforms per §10.
- **Go-live:** November 2026 is the first month calculated and paid in the module (OPEN-16, decided 2026-11-11); October 2026 was paid by the previous method. Before go-live, October is calculated on a copy of the production database as a trial, with the same go-live data, and compared with the previous payroll per employee; its pay stays as paid (Peter, 2026-11-29). Then the whole November cycle is rehearsed on a fresh copy taken once November's attendance, corrections, deductions and bonuses are complete: the go-live data, the new contracts, and November's payroll calculated, reviewed, approved, paid and posted (Peter, 2026-11-28). Year-to-date figures from before November are loaded as opening data.
- **Changes to this policy** follow the same consultation and publication as the original. Parameter values change by effective date and are kept in the module's history.

## 12. Target policy (undecided)

The ideal structure, to be designed and brought up for a business decision later. Nothing in it applies until then. Its direction:

- **Base salary per position:** a salary scale built by job evaluation (knowledge, complexity, responsibility, working conditions), so the base differs by job, with headroom above the minimum wage (v0.1 §3.1, §4).
- **Steps by skill and seniority** within each position.
- **Allowances in balance and classified by nature:** fixed job allowances (duty, responsibility, skill) in the SI base; genuine welfare support outside it.
- **KPI scoring** for office and management, with written KPIs per role and a KPI bonus under the bonus regulation (Art. 104) `[OPEN-08]`.
- **For workers:** the efficiency incentive as an Art. 104 bonus, and an attendance bonus `[P 300,000]` conditional on no unexcused absence and at most `[P 2]` late arrivals (v0.1 §3.5) `[OPEN-05]`.
- **The phone lump-sum** per role `[P]`, within the company rule.

The decision weighs the SI cost, the legal position, what employees expect and what they want. The module supports this policy without code changes; the acceptance test cases in groups A–F are written against a version of it, to prove the engine.

## 13. Open decisions

| ID | Decision | Current proposal |
| --- | --- | --- |
| OPEN-01 | Role bonus for production support | Not in v1; a new component later |
| OPEN-02 | One worker base salary, or one per work area | One base salary |
| OPEN-03 | Level criteria, review cycle and downgrade rule | HR decides; IE data as a suggestion; 6-month review |
| OPEN-04 | Incentive rate per unit, and whether it is one rate for all | One rate, set from shadow-mode data and the self-funding report |
| OPEN-05 | Attendance bonus: whether and when to introduce it | Target policy only; not in the current scheme |
| OPEN-06 | Job evaluation method and grade boundaries | Simple four-factor scoring |
| OPEN-07 | Line leaders as a grade or as workers with a duty allowance | **Decided: their own ladder** in production support (Peter, 2026-10-30; ladder 2026-11-28, §4.1) |
| OPEN-08 | KPI bonus period and size | Target policy |
| OPEN-09 | Standard days: fixed 26, or the month's scheduled days | **Fixed 26 for now**; the module supports both (Peter, 2026-10-30) |
| OPEN-10 | OT eligibility for office and management | Eligible when approved; management may be excluded |
| OPEN-11 | Childcare support for workers with young children | To decide |
| OPEN-12 | How today's pay items map into the current scheme | **Decided** (§3.7; Peter, 2026-10-30) |
| OPEN-13 | Travel and housing support basis | **Withdrawn**: no support in the current scheme |
| OPEN-14 | How production support, office and management are paid and declared for SI today | **Decided**: as workers, base and SI base 3,700,000 and the rest variable (§4; Peter, 2026-10-30) |
| OPEN-15 | Whether daily-paid workers get productivity pay | No: daily rate and statutory OT only. No daily-paid workers at go-live (§5) |
| OPEN-16 | First month calculated in the module | **Decided:** November 2026 (Peter, 2026-11-11); rehearsed as a full dry run of November on a copy (Peter, 2026-11-28), after a trial of October on a copy compared with the previous payroll (Peter, 2026-11-29) |
| OPEN-17 | Worker scheme: option A or option B | **Decided: option A, as productivity pay** (Peter, 2026-10-30) |
| OPEN-18 | Targets per operation or line, the attainment measure after IE, and the full-pay point against the IE incentive threshold | Until IE: attainment 100% for every worker (decided, Peter 2026-11-28); then IE's monthly figures; target at or below the IE threshold |
| OPEN-19 | Level totals and the uniform value per set | Level totals Entry 4,500,000 to S4 6,500,000 in 500,000 steps; uniform value from purchase cost |
| OPEN-20 | Each person's level or step, so the amount matches today's pay | Ladders decided (§3.2, §4.1; Peter 2026-11-28); people whose pay is not on a step keep their exact amount, and HR reviews their placement after go-live |
| OPEN-21 | How managers score performance until written KPIs exist | Manager enters the score monthly; KPIs per role in the target policy |
| OPEN-22 | Advance limit, approver and payment dates | **Decided:** 50% of the pay earned to date, for workers; HR manager approves; the 15th or on request (Peter, 2026-11-19) |
| OPEN-23 | Workers' base salary at 4,500,000 and the re-based level amounts | **Decided: the base stays 3,700,000** for every group at go-live (Peter, 2026-11-27) |
| OPEN-24 | Base salaries for production support, office and management by ladder, to raise their SI base | Later; per ladder, set by HR; performance pay remains the rest of the step amount |
| OPEN-26 | A probation clause in the labour contracts signed at go-live | No clause for employees already working for the company; the clause stays for new hires (§14.3) |
| OPEN-25 | PIT on casual work | **Decided: not withheld** (Peter, 2026-11-28); each casual payment of 5,000,000 or more is reported in the payroll review (§14.1) |

## 14. Contracts and hiring (from November 2026)

Decided by Peter on 2026-11-11. The legal rules for each type are in the Regulation Reference (v0.4, *Contract types*).

### 14.1 Contract types

| Type | Used for | SI | PIT | Paid |
| --- | --- | --- | --- | --- |
| Labour contract | Official employment: fixed-term (one renewal, then indefinite) or indefinite; may carry a probation clause | Yes (14-day rule) | Progressive | Bank transfer |
| Probation contract | A separate probation before a labour contract (office and management) | No | Under 3 months: flat 10% on a payment of 5,000,000 or more; otherwise progressive | Bank transfer |
| Training contract | Learners and unskilled workers trained to work for the company, 2–3 months, practice at most 3 months | No | Flat 10% on a payment of 5,000,000 or more | Bank transfer |
| Casual | Work without a written contract: calculated like the others, not posted in the accounts | No | Not withheld | Cash allowed |

- An employee who files the commitment form 08/CK-TNCN for the year is not withheld at the flat rate; the company does not plan to use it, but the module honours it.
- **Casual work** (Peter, 2026-11-28 and 2026-11-30): no SI, no PIT withheld, no paid leave or public holidays, no CCCD required for payment (§11) and no posting in the accounts are the company's decisions. The law would withhold 10% on a payment of 5,000,000 or more; the payroll review reports each such payment, with the amount that would have been withheld, without blocking the run. A casual-work contract in Odoo has no end date: it ends when the employee leaves (Peter, 2026-12-05; the go-live contracts, which inherited 31 December 2026 from the old ones, are made open-ended before 1 January 2027).

### 14.2 Contracts at go-live

Decided by Peter on 2026-11-27 and 2026-11-28.

- **Employees who sign in November** (marked by HR) get a new labour contract from 1 November 2026. Whether it carries a probation clause is not decided `[OPEN-26]`. Their previous contract ends on 31 October 2026. The contract is printed from the payroll module (§14.6).
- **Everyone else is casual work** from November (§14.1): temporary and seasonal staff, and employees on an official contract today who do not sign in November. They are paid monthly, in cash (§11).
- **Pay groups** are set on every contract: workers in production, production support, office (§1).
- **Pay at go-live** is each person's current agreed pay, read from their current contract: base salary 3,700,000, and the rest as productivity or performance pay at the level or step it matches, or as the exact amount when it matches none (§2). Workers paid only by output get piece pay instead.

### 14.3 Hiring paths

- **Office and management:** a separate probation contract, then a fixed-term labour contract, at most one renewal, then an indefinite contract, or an indefinite one earlier when the company decides to commit. At go-live, office staff who sign get the labour contract instead (§14.2).
- **Skilled workers:** after screening, a 12-month labour contract with a probation clause of 6 working days. The probation rate is `[P 100%]` of the salary (at least 85%). The company may end the contract within those 6 days without consequence; after them the worker continues on the labour contract. SI follows the labour contract from its first day under the 14-day rule, so a contract ended within its first days incurs none.
- **Learners and unskilled workers:** a training contract of 2–3 months, with pay of about `[P 4,500,000]` a month, as the base salary 3,700,000 by paid days and a training allowance for the rest by days worked (800,000; 460,000 from 1 Jan 2027, when the base is 4,040,000, §14.7), so a leave day pays the base salary as for workers (both lines are always entered), and output pay as for workers (efficiency bonus, later IE). The company may end it during or at the end of the training when the trainee does not reach the standard. With allowance and output pay under 5,000,000 a month, no PIT is withheld; at 5,000,000 or more, 10% of the whole payment is.
- **Training cost** recovered from a trainee who leaves early is claimed outside payroll, not deducted from pay.

### 14.4 Leaving

An employee who leaves is archived with the departure date and reason; the contract ends on that date and the last month is paid for the days worked. A contract that never took effect is cancelled. Contracts cancelled before November for employees who had worked are corrected to end on their departure date (go-live checklist).

### 14.5 Base salaries by group

The base salary is kept as a dated scale by group: workers, and each ladder of production support, office and management. Every group's base is 3,700,000 at go-live (OPEN-23), and 4,040,000 from 1 Jan 2027 (§14.7). Raising a group's base is a new dated version of the scale; productivity and performance pay remain the rest of each person's agreed amount (OPEN-24).

### 14.6 The written contract

Labour, probation and training contracts, and their annexes, are printed from the contract in the payroll module, in the company's wording, which HR keeps (Contract Documents design note v0.2). A contract is approved by the HR manager before it runs, the director signs the paper, and its printed terms are then locked. A change to them is an annex with an effective date. The salary terms print as §3.6 says: amounts for the base salary and fixed allowances, productivity and performance pay by name with reference to the pay regulation. Casual work has no written contract.

### 14.7 Minimum wage from 1 January 2027

Decree 399/2026/NĐ-CP raises the Region IV minimum wage to 4,040,000 a month and 19,400 an hour from 1 January 2027 (Regulation Reference v0.5). Decided by Peter on 2026-12-05:

- **The rise is absorbed, not added.** Every group's base salary becomes 4,040,000, as a new version of the base scale dated 1 January 2027 (§14.5). Productivity and performance pay are the rest of each person's level or step total, or of the exact amount agreed (§2, §14.2), so they fall by 340,000 and the monthly total stays the same. The level and step totals do not change.
- **Monthly amounts below the new minimum rise to it.** An amount agreed below 4,040,000 (casual workers at 4,000,000) becomes 4,040,000 from 1 January 2027, all of it base salary. A base salary agreed above the minimum (the director's 7,000,000) does not change.
- **The training allowance absorbs the rise too:** 460,000 instead of 800,000, so a trainee's monthly amount stays 4,500,000 (§14.3).
- **Piece pay** does not change.

What changes although the totals do not:

| Effect | From 1 January 2027 |
| --- | --- |
| SI base of labour contracts | 4,040,000. The employee's 10.5% is 424,200 instead of 388,500, so net pay falls by 35,700 a month; the employer's 21.5% and the 2% union fee add 79,900 a month per person |
| Paid leave and public holidays (base salary only, §3.5) | 4,040,000 ÷ 26 = 155,385 a day instead of 142,308, so a month with leave pays slightly more than before |
| Attainment or score below 100% | The variable part is 340,000 smaller, so the same shortfall costs less (§3.5) |
| OT base and the salary advance limit | Unchanged at full attendance: both follow the monthly total |
| PIT | Taxable income falls by the extra employee insurance |

- **Contracts.** The base salary printed in each labour, probation and training contract changes, so each gets an annex effective 1 January 2027 (Labor Code Art. 90; *Annexes for a Date*, §14.6). Productivity and performance pay are printed by name only (§3.6), so their change needs no annex. Casual work has no written contract.
- **New contracts** from 1 January 2027 start at the new base salary and training allowance.

## Change log

| Version | Date | Changes |
| --- | --- | --- |
| 0.1 | 2026-10-29 | First draft (filed as "Pay Policy Draft v0.1"). |
| 0.2 | 2026-10-30 | Actual pay, current scheme and target policy; worker options A and B; daily-paid; owners and managers; Region IV; line leaders G2; OT supplement; union position; probation limits; go-live. |
| 0.3 | 2026-10-30 | Option A decided, as **productivity pay**: Entry 800,000 to S4 2,800,000 × paid days × attainment, in the OT base at the amount earned, outside the SI base (§3.1–§3.6). Travel and housing support, OT supplement and attendance bonus removed from the current scheme (the attendance bonus moves to the target policy). Today's pay items mapped (§3.7). One-time bonus added (§3.1, §9). Uniforms handled as damage compensation for unreturned property; fines excluded (§10). Off-site work counts as days worked (§7). Probation rate applies to the Entry productivity amount (§11). OPEN-12 and OPEN-17 decided; OPEN-13 withdrawn; OPEN-05 and OPEN-15 reworded; OPEN-18 and OPEN-19 added. |
| 0.4 | 2026-10-30 | Framing stated: the current scheme is the company's real pay, legally questionable, and the base; the target policy is the ideal, decided later (intro, §2). Production support, office and management on the same structure as workers: grade and step amount = base 3,700,000 + performance pay × monthly score (§4). Assessment with the exposure per role (§4.3). OT base, probation, payslip and close updated for performance pay (§8, §11). Target policy rewritten as the ideal structure (§12); duty allowances, phone lump-sum and KPI bonus move there. OPEN-14 decided; OPEN-20 and OPEN-21 added. |
| 0.5 | 2026-10-31 | Salary advances replace "no mid-month advance": limit, approval, payment, settlement on the month's payslip, carry-forward (§1, §11). OPEN-22 added. |
| 0.6 | 2026-11-12 | November 2026 as the first cycle in the module (OPEN-16 decided); contract types and hiring paths (§14: labour contract with one fixed-term renewal and a probation clause, separate probation contract, training contract, casual); payment by bank transfer and the CCCD for every official contract (§11); attendance corrections reviewed with the payroll (§7); planned base salary of 4,500,000 for workers and raised bases by grade (§3.1, §14.4, OPEN-23, OPEN-24) (Peter, 2026-11-11 and 2026-11-12). |
| 0.7 | 2026-11-19 | Salary advances (§11, OPEN-22 decided): the limit on pay earned to date, the pay groups that may take an advance (workers), paid through the same payment list as payday, in cash for casual work (Peter, 2026-11-19). |
| 0.8 | 2026-11-29 | Go-live decisions (Peter, 2026-11-21, 11-27 and 11-28). Base salary stays 3,700,000 for every group (§3.1, §14.5; OPEN-23 decided). Productivity pay as the level total less the base; attainment entered as 100% until IE is live (§3.2, §3.5; OPEN-18). Piece pay, alone or beside a monthly amount, outside the OT base; the efficiency bonus is output above the target (§3.1, §3.7, §8). Paid leave and public holidays pay the base salary only, productivity and performance pay and the training allowance being by days worked (§3.1–§3.5, §4.2, §7, §14.3; Peter, 2026-11-30); casual work has no paid leave and can be paid without a CCCD (§11, §14.1). Attendance by scans except for employees the company names (§7). Pay groups workers, production support and office; no daily-paid workers (§1, §5). Step ladders for line leaders and office, replacing the placeholder grades; pay that is not on a level or step kept exactly (§2, §4.1, §4.3; OPEN-20). The contract names productivity and performance pay without a level or amount (§3.6, §4.2). Probation at 100% (§11). Contracts at go-live: a labour contract from 1 November 2026 for those who sign, its probation clause undecided (OPEN-26), casual work for everyone else (§14.2); casual work without SI, PIT withholding or posting (§14.1; OPEN-25); the written contract printed from the module (§14.6); §14.2–§14.4 renumbered. A trial of October on a copy, compared with the previous payroll, then the rehearsal as a full dry run of November on a copy (§11; OPEN-16). |
| 0.9 | 2026-12-05 | Minimum wage from 1 January 2027, Decree 399/2026/NĐ-CP (Peter, 2026-12-05): base salary 4,040,000 for every group, absorbed by productivity and performance pay so totals stay; amounts below the new minimum raised to it; training allowance 460,000; the effects on SI, leave pay and variable pay; annexes for the printed base salary (§14.7; §1, §3.1, §14.3, §14.5 updated). Casual-work contracts have no end date (§14.1). |

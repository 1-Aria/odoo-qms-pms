# HR and Payroll — How the System Works

Draft in English for testing; Vietnamese after review. This document explains what the system does and decides by
itself, who does what, and what changed from the old payroll. The step-by-step procedures (the monthly pay run,
salary advances, employees and contracts, attendance and time off, month-end statements) come in separate guides and
use the words defined here. Menu and button names are those on the screen; the payroll screens show English names
even in the Vietnamese interface.

The rules come from the company's Pay Policy (v0.8). The system applies them; it does not decide them.

---

## 1. The parts of the system

| Part | Menu | What it holds |
|---|---|---|
| Employees | *Employees* | The person: CCCD, birth date, ID issue date and place, permanent address, bank account. Tab *Payroll*: pay group, attendance mode, minimum wage region, union member |
| Contracts | *Employees → Contracts* | The terms: contract type, start and end, pay group, **pay lines** (what the person is paid), probation, cost group. Prints the labour, probation and training contracts |
| Attendance | *Attendances* | Check-ins and check-outs, imported from the fingerprint machines; corrections made by hand |
| Time off | *Time Off* | Leave requests and their approval; public holidays |
| Monthly inputs | *Payroll → Monthly Inputs* | Per month: the period, each employee's monthly summary (days, hours, attainment, entered amounts), damage decisions, salary advances, check results, statements |
| Pay runs | *Payroll → Payslips Batches* | The month's payslips, calculated, reviewed, approved and paid as one batch |
| Payment lists | *Payroll → Monthly Inputs → Payment Lists* | Who is paid how much, by transfer or in cash: the bank file and the cash list |
| Accounting | *Accounting* | The pay run's journal entry and the payment entries, posted by the payroll |

---

## 2. Who does what

| Role (in *Settings → Users*) | Who | Does |
|---|---|---|
| Payroll **Officer** | Payroll staff | Monthly inputs, damage decisions, advance requests, calculating the run, payment lists and *Mark as Paid* |
| Payroll **Reviewer** | HR manager | Reviews the run: a note on every warning, then *Review*. Approves salary advances |
| Payroll **Approver** | Director | Approves entered amounts (output pay, piece pay, bonuses) and the run. **Cannot approve a run they calculated** |
| Payroll **Reader** | Accountant | Reads runs, payslips and totals |
| Payroll **Manager** | Administrator | Pay components, scales, parameters, checks; reopening a closed attendance month |
| Contracts **Administrator** + a payroll role | HR | Approves contracts, amendments and annexes. Both rights are needed, because a contract shows pay |

One person may hold several roles, except that the one who calculates a run cannot approve it.

---

## 3. The month at a glance

| When | What | Who |
|---|---|---|
| During the month | Attendance imported; corrections with their reason; leave requested and approved; new contracts | HR, line leaders |
| 15th | Salary advances for workers who ask: requested, approved, paid through a payment list | Officer, Reviewer |
| 1st–3rd of the next month | The period built from attendance; attainment and scores; entered amounts (output pay, piece pay, bonuses); damage decisions | Officer |
| | Entered amounts approved | Approver |
| 3rd–7th | Attendance closed; the run calculated; check results worked through; calculated again until clean | Officer |
| | Review | Reviewer |
| | Approve: payslips confirmed, journal entry posted, payment list made | Approver |
| By the 10th | Bank transfers and cash paid; *Mark as Paid* | Officer |
| After payday | Payslips printed; SI, PIT and union statements | Officer, Accountant |

---

## 4. What the system decides by itself

### 4.1 Pay comes from the contract and the month's inputs only

Nobody types an amount on a payslip. A payslip is calculated from:
- the contract's **pay lines** (base salary, productivity pay, performance pay, training allowance);
- the month's **summary**: days and hours from attendance and time off, attainment or score, entered amounts;
- **parameters**: standard days (26), minimum wages, insurance rates, overtime factors, PIT brackets.

To change a payslip, change its source and calculate again.

### 4.2 Contract types decide insurance, tax, leave and payment

| Contract type | Social insurance | PIT | Paid leave and public holidays | CCCD | Paid by | Posted in accounting |
|---|---|---|---|---|---|---|
| Labour contract | Yes | Withheld, progressive (flat 10% if the contract is shorter than 3 months) | Yes, at the base salary | Required: the payslip is blocked without it | Bank transfer | Yes |
| Probation contract | No | Progressive, or flat 10% under 3 months | Yes, at the base salary | Required | Bank transfer | Yes |
| Training contract | No | Flat 10% on a payment of 5,000,000 or more | Yes, at the base salary | Required | Bank transfer | Yes |
| Casual work | No | Not withheld (reported in the review) | **No** | Not required (reported in the review) | Cash | **No** |

A bank account is needed for every labour, probation and training contract.

### 4.3 Pay groups

| Pay group | Who | Variable pay | Time from |
|---|---|---|---|
| Worker | Production | Productivity pay: level total − base, × attainment | Scans |
| Production support | Line leaders, line QC, facility | Performance pay: step amount − base, × score | Scans |
| Office | HR, warehouse, administration, the director | Performance pay, × score | Scans, or the calendar for those set to *Present unless on leave* |

Only workers may take a salary advance.

### 4.4 Time

- **Days are paid against 26 standard days.** A month with 25 working days pays 25/26 to someone present every day; a
  month with 27 pays 27/26.
- **Attendance mode** (employee, tab *Payroll*): *Scans decide time*, or *Present unless on leave* (paid for every
  scheduled day except leave; only the director now).
- **Lateness:** up to 5 minutes late is forgiven. Beyond that, the minutes are not paid.
- **Overtime** counts only beyond 48 minutes past the shift and is paid on the full amount earned for the job (base +
  productivity or performance pay): 150% on a workday, 200% on a weekly rest day, 300% on a public holiday, with the
  night rates. It is approved automatically when the attendance is saved.
- **A corrected attendance** (added or changed by hand) must have its *Correction Reason*. It is then listed on the
  payslip for the reviewer, who approves it with a note. A correction without a reason is not listed.
- **Paid leave and public holidays pay the base salary only** (3,700,000 ÷ 26 = 142,308 a day), not productivity or
  performance pay. Casual work has none.
- **Leave counts only when fully approved.** A request waiting for a second approval is not paid.

### 4.5 Variable pay needs attainment or a score each month

Every worker needs an attainment and every other employee with performance pay a score, for every month. Until IE is
live, it is 100% for everyone. A payslip without one is blocked.

### 4.6 Entered amounts need the Approver

Output pay (*Efficiency bonus*), piece pay, one-time and annual bonuses are entered on the monthly summary. **An entered
amount is paid only once the Approver has approved it**; until then the payslip shows an error.

### 4.7 Deductions

Only these are taken from pay: social, health and unemployment insurance; PIT; union dues (members, none yet); and
**damage compensation on a recorded decision** (*Damage Decisions*), at most 30% of the month's pay after insurance and
PIT, the rest carried to the next month. **No other deduction is possible**, and fines are forbidden by law. A
uniform not returned, a lost ID card or damaged equipment is a damage decision, not a timesheet entry.

A salary advance is not a deduction: it is part of the month's pay paid early, and payday pays the rest.

### 4.8 Salary advances

For workers only. The limit is 50% of the pay earned in the month up to the day before the advance (days worked ÷ 26
× the monthly amount), less advances already taken. Above the limit, the Reviewer must write a note to approve.
Advances are paid through a payment list, by transfer or in cash like the payslip, and payday settles them.

---

## 5. Checks: what blocks, what needs a note

Every time a run is calculated, the system checks every payslip. Each finding has a level:

| Level | Means | What to do |
|---|---|---|
| **Error** | The payslip is wrong or incomplete. **Review is blocked.** | Fix the source and calculate again |
| **Warning** | Allowed, but someone must look. **Review is blocked until the Reviewer writes a note.** | The Reviewer checks it and writes a note |
| **Note** | For information. Nothing is blocked | Read it |

All findings of a run: *Payroll → Monthly Inputs → Check Results* (or the run's *Errors / Warnings* button). Group by *Check*
to see them in blocks; the filter *Without note* shows what is left.

| Check | Level | Means | Usual fix |
|---|---|---|---|
| Attendance or IE period not closed | Error | The month's attendance is still open | *Payroll Periods → Close Attendance* |
| Payslip cannot be calculated | Error | Something needed is missing; the message names it | As the message says |
| Attainment or score missing | Error | No attainment or score for the month | Enter it on the monthly summary |
| Entered amount without an approver | Error | An entered amount is not approved and not paid | Approver: approve it, or remove it |
| Negative net pay | Error | Deductions exceed pay | Check the damage decision or the entered amounts |
| Bank account, personal ID or SI number missing | Error | No CCCD (labour, probation, training), or no bank account where pay is by transfer | Complete the employee |
| Accounts for posting missing | Error | A cost group or account is missing for posting | Accountant: the department's cost group |
| Salary below the regional minimum wage | Error | Pay lines in the SI base below the minimum | Correct the pay lines |
| Probation longer than the legal limit | Warning | The probation exceeds the law's limit for the job | Correct the contract, or note why |
| Overtime above the daily, monthly or yearly limit | Warning | More than 40 hours in the month, 300 in the year, or over the day's limit | Note; reduce overtime |
| Contract term beyond the legal limit | Warning | A third fixed-term labour contract, or training over 3 months | Correct the contract, or note |
| Variable pay unchanged at 100% for months | Warning (workers), note (staff) | Productivity pay at 100% for 6 months in a row: a legal risk for SI (Pay Policy §3.4) | Note. With attainment at 100% until IE, this appears for every worker from the sixth month |
| Net pay changed sharply from last month | Warning | Net pay moved more than 30% | Note why (leave, start, end, output) |
| Level past its review date | Warning | A pay line's review date has passed | Review the level |
| Dependent without registration document | Warning | A PIT dependent without its document | Complete the dependent |
| Attendance corrected by hand | Warning | Days with attendance corrected by hand, with their reasons | Reviewer: check and note |
| Advance larger than net pay, carried forward | Warning | An advance exceeds the month's pay | Note; the rest is settled next month |
| Days with more than 12 hours of work | Note | Long days (double shifts) | — |
| Personal ID missing | Note | A casual worker without CCCD | HR collects it |
| PIT not withheld on a large payment | Note | A casual payment of 5,000,000 or more, not withheld | — |

---

## 6. What gets locked, and when

| When | What is locked | To change it |
|---|---|---|
| *Close Attendance* on the period | The month's days and hours | A payroll Manager: *Reopen Attendance*, then *Build Summaries* and close again. Not possible once the run is approved |
| The run is **calculated** or **reviewed** | Nothing: fix and calculate again as often as needed; a reviewed run goes back to calculated | — |
| The run is **approved** | The payslips, their inputs, entered amounts and check results; the pay lines they used | Nothing in that month changes. A mistake is corrected next month as an adjustment line ("belongs to month") |
| A contract is **approved** | Its printed terms: job, workplace, dates, pay lines, probation, individual terms | An amendment with an effective date, printed as an annex |
| A statement is **done** | Its lines | A payroll Manager sets it back to draft |

**The run's point of no return is *Approve*, not *Mark as Paid*.** *Mark as Paid* only records the payment date and
posts the payment.

---

## 7. Contracts

- **Types:** *Labour contract*, *Probation contract*, *Training contract*, *Casual work*. Casual work has no written
  contract.
- **The contract runs without approval.** Approval is for the paper: it gives the contract its number (e.g.
  *0001/2026/HĐLĐ-QP*), locks the printed terms and allows the final print. The director signs the paper.
- **What prints:** the base salary and fixed allowances as amounts; productivity and performance pay by name, "according
  to the pay regulation", without a level or amount.
- **The wording** (*Employees → Configuration → Contract Wording*: the company's clauses and extra articles) is read **each time a contract
  prints**. Settle it before printing for signature: changing it later changes every reprint.
- **Changes after approval:** *Amend* with an effective date, change the terms, *Approve Amendment*: an annex is
  printed. *Annexes for a Date* does this for many contracts at once (e.g. a base salary rise).
- **Renewal:** *Next Contract* makes the next contract, with the same pay lines, from the day after the current one
  ends.
- **Leaving:** archive the employee with the departure date; the contract ends on that date and the last month is paid
  for the days worked.

---

## 8. Accounting

- **At the run's approval**, one entry is posted for the labour, probation and training payslips: pay as expense by
  cost group (6220 production, 6271 factory support, 6421 administration), insurance and union fee to 338x, PIT to
  33351, gross pay to 3341. **Casual work is not posted.**
- **At *Mark as Paid***, the transfers are posted from 3341 against the bank's outstanding payments account; each
  employee's 3341 is reconciled to zero.
- **Damage compensation** of a posted employee goes to 7110 *Thu nhập khác*.

---

## 9. What changed from the old payroll

| Before | Now |
|---|---|
| The salary was the contract's wage × days | Base salary 3,700,000 + productivity or performance pay, from the contract's pay lines |
| Pay items typed in timesheets (*Pieces Pay*, *Bonus Pay*, *Bonus Hour*) | Entered amounts on the monthly summary, each approved by the Approver |
| Bonus hours for forgotten scans, power cuts, deliveries | An attendance correction with its reason, checked in the review |
| Insurance typed as a deduction for each insured person | Calculated by the system, for labour contracts only |
| Advances and uniforms typed as deductions | Advances as salary advances; uniforms as damage decisions |
| Owner loans deducted | Not deducted: not allowed by law |
| Paid leave and holidays at 142,000 a day, *Employee* contracts only | At the base salary (142,308 a day), all except casual work |
| Overtime on a rest day at 150% | At 200%, as the law requires |
| No checks, no review | Checks on every payslip; review and approval by different people |
| Payslips could be changed at any time | Locked once the run is approved |
| No contract printing | Labour, probation and training contracts printed from the contract, approved and numbered |
| Payroll not posted per run | Labour payslips posted at approval; payments posted at *Mark as Paid* |
| Bank file from NET | Bank file and cash list from the payment list, after advances |

---

## 10. Where to find things

| To | Go to |
|---|---|
| Build the month's summaries, close attendance | *Payroll → Monthly Inputs → Payroll Periods* |
| Enter attainment, scores and entered amounts | *Payroll → Monthly Inputs → Monthly Inputs* |
| Record a damage decision | *Payroll → Monthly Inputs → Damage Decisions* |
| Request or approve an advance | *Payroll → Monthly Inputs → Salary Advances* (or *Advance Batches*) |
| Calculate, review, approve the month | *Payroll → Payslips Batches* |
| Work through the findings | *Payroll → Monthly Inputs → Check Results* |
| Pay | *Payroll → Monthly Inputs → Payment Lists* (or the run's *Payment List*) |
| See totals by department and component | *Payroll → Monthly Inputs → Payroll Analysis* |
| Statements for SI, PIT, union, overtime | *Payroll → Monthly Inputs → Statements* |
| Contract wording | *Employees → Configuration → Contract Wording* |
| Pay components, scales, parameters | *Payroll → Configuration* |

# Employees and Contracts — Step-by-step Guide

Draft in English for testing; Vietnamese after review. Hiring, the contract and its pay lines for each kind of
employee, approving and printing, changing pay, renewing and leaving. The words are explained in *HR and Payroll —
How the System Works*. **Who:** HR with *Contracts: Administrator* and a payroll role (approving needs both).

---

## 1. A new employee

1. *Employees* → **New**. **Name**, **Department**, **Job Position**, **Work Address** (the factory).
2. Tab **Private Information**:
   - **Personal ID No. (CCCD)** (after *Passport No*): 12 digits. Also the SI number and tax code.
   - **ID Issue Date**, **ID Issued By** (e.g. *Cục Cảnh sát quản lý hành chính về trật tự xã hội*).
   - **Permanent Address**.
   - **Date of Birth**, **Gender**.
   - **Bank Account**: in the employee's own name. Required for labour, probation and training contracts.
3. Tab **Payroll**: **Minimum Wage Region** *IV*; **Union Member** if so; **Attendance Mode** is set from the contract's
   pay group (see 2.2).
4. Tab **Relatives**: dependents for PIT, with the month they count from and the registration document.
5. Save.

Casual workers need the same, but the CCCD, ID and address are needed only to report their income; their pay is not
blocked without them.

---

## 2. The contract

### 2.1 Create it

1. The employee → **Contracts** (smart button), or *Employees → Contracts* → **New**.
2. **Contract Type**: *Labour contract*, *Probation contract*, *Training contract* or *Casual work*.
3. **Contract Start Date**; **Contract End Date** (fixed term: 12 months for a labour contract; casual work may have none).
4. **Working Schedule**: the employee's shift calendar. Not a flexible schedule.
5. **Salary Structure**: *Vietnamese pay — current scheme*.
6. **Workplace**: fills from the employee's work address.

### 2.2 Tab Pay Lines — the pay profile

- **Participant Type** fills from the contract type (e.g. *Labour contract of 1 month or more*, *Casual work without a
  written contract*). Leave it.
- **Pay Group**: *Worker* (production), *Production support* (line leaders, line QC, facility) or *Office* (HR, warehouse,
  administration). It sets the employee's attendance mode: *Worker* and *Production support* → *Scans decide time*;
  *Office* → *Present unless on leave*. **For office staff other than the director**, after saving the contract: the
  employee → tab *Payroll* → **Attendance Mode** → set back to *Scans decide time*. Check it again whenever an
  *Office* contract is created or its pay group changes (renewals included).
- **Probation**: *No probation*, *Clause in this contract* (then **End of Trial Period** and **Probation Job Category**), or
  *Separate probation contract*.
- **Payroll Cost Group**: leave empty; the department's cost group applies. Only line leaders in production
  departments take *Factory staff*, and the director *Administration*.

### 2.3 Tab Pay Lines — the pay lines

One line per component, from the contract's start date (**Date From**). The base salary is a **scale key**, not an
amount: it reads 3,700,000 from the scale, so a future raise changes it everywhere.

| Employee | Line 1 | Line 2 |
|---|---|---|
| Worker on a level (4.5M, 5.0M, 5.5M, 6.0M, 6.5M) | *Base salary*, **Scale Key** `WORKER`, **Part of the scale cell** ticked | *Productivity pay*, **Scale Key** `Entry`, `S1`, `S2`, `S3` or `S4` |
| Worker paid a total that is not a level (e.g. 4,700,000) | *Base salary*, `WORKER`, ticked | *Productivity pay*, **Amount** = the total (4,700,000) |
| Line leader (6, 7, 8, 9M) | *Base salary*, `SUPPORT`, ticked | *Performance pay*, **Scale Key** `LEAD-1` … `LEAD-4` |
| Other production support (line QC, facility) | *Base salary*, `SUPPORT`, ticked | *Performance pay*, **Amount** = the total |
| Office (5.0–7.0M) | *Base salary*, `OFFICE`, ticked | *Performance pay*, `OFF-1` … `OFF-5`, or **Amount** = the total |
| Director | *Base salary*, `OFFICE`, ticked, **Amount** 7,000,000 | — |
| Trainee (training contract, 4.5M) | *Base salary*, `WORKER`, ticked | *Training allowance*, **Amount** 800,000 |
| Casual worker paid only by output | No pay lines | Piece pay is entered each month (pay run guide, step 4) |

The total is the full monthly amount; the system pays it as base 3,700,000 + the rest as productivity or performance
pay. **Review Date** on the productivity line: when the level is due for review (a warning appears in the pay run
after that date).

You should see: **Wage** at the top shows the base salary (3,700,000), not the total. That is normal; the pay run
reads the pay lines.

### 2.4 Tab Contract Document

- **Before Approval** lists what is still missing for the printed contract (CCCD, ID date, address, workplace, the
  company's representative …). It must be empty to approve.
- **Individual Terms** (*Thỏa thuận khác*): anything agreed with this employee only. Printed as its own article.
- Tab **Training** (training contracts): kind, commitment months, training cost.

**Print → Contract** prints a draft (marked *BẢN NHÁP*) to check with the employee.

---

## 3. Approve, print, sign

1. One contract: **Approve**. Several: *Employees → Contracts*, select them → *Action* → **Approve Contracts**; the ones
   that cannot be approved are listed with their reasons, the others are approved.
2. You should see: **Contract Number** (e.g. *0012/2026/HĐLĐ-QP*), **Approved** ticked, tab **Versions** with version 0.
3. **Print → Contract**: the final contract, numbered, without the draft mark. Two copies.
4. The director and the employee sign. Enter the **Signing Date**. Keep the paper.

After approval the printed terms are locked: job, workplace, dates, probation, individual terms, and **every pay
line** (base salary, productivity and performance pay, allowances): any pay change goes through an amendment
(section 4). **The company's wording** (*Employees → Configuration → Contract Wording*) is not locked: it is
read each time a contract prints. Settle it before printing for signature.

Casual work has no written contract to print or sign. Approve it all the same to lock its pay lines: it gets no
number, and its changes go through an amendment like any other contract.

---

## 4. A change to an approved contract: an annex

For one employee (a new job, a pay rise, a new workplace):

1. The contract → **Amend** → **Effective Date** (on or after the next unpaid month; the 1st of the month to change
   the whole month) and **Reason** → **Open Amendment**. A banner shows *Amendment in progress*.
2. Make the change. For pay: end the old pay line on the day before the effective date (**Date To**) and add the new
   line from the effective date. Lines cannot be deleted or edited otherwise.
3. **Approve Amendment**. Refused if nothing has changed.
4. If a printed term changed: tab **Versions** → the new version → **Print**: the annex (*Phụ lục hợp đồng*), numbered
   *01/0012/2026/HĐLĐ-QP*. Signed like the contract. A change that prints nowhere, such as a new productivity level, is
   approved **without an annex**: its version has no number and no *Print*, and nothing is signed.
5. **Cancel Amendment** instead, to undo everything changed since **Amend**.

For many employees at once (e.g. a base salary rise from a date): change the scale, then
*Employees → Contracts*, select the contracts → *Action* → **Annexes for a Date** → **Date**, **Reason** → **Find
Changes** (lists the contracts whose printed terms change) → **Confirm**. The annexes print from each contract's
*Versions*.

An annex never changes the start, the end or the type of a contract: that is a new contract (section 5).

---

## 5. Renewal: the next contract

1. The contract → **Next Contract**.
2. **Date Start** (the day after the current one ends), **Contract Type** (a probation contract proposes a labour
   contract), **Date End** → **Create Contract**.

You should see: a new draft contract with the same pay lines from its start date; the current contract ends the day
before. Check it, then approve, print and sign (section 3).

A labour contract may be renewed once for a fixed term; the third must be indefinite (a warning in the pay run
otherwise).

---

## 6. Leaving

1. The employee → *Action* → **Archive** → the departure window: **Departure Reason**, **Departure Date**, and
   **Contract** ticked (*Set Contract End Date*) → **Apply**.
2. You should see: the contract ends on the departure date and becomes *Expired*. The last month is paid for the days
   worked, in that month's run.
3. Final pay items, entered in the month's summary: **Untaken leave pay** (pay run guide, step 4); a damage decision
   for property not returned (step 5).

A contract that ends while the employee stays (a move to another contract): set its **End Date** to the last day,
or use **Next Contract** (section 5). An earlier end date is allowed on an approved contract.

Do not cancel the contract of someone who has worked: *Cancelled* means it never took effect, and payroll then
ignores it.

## 7. A contract made by mistake

- **Not approved:** delete it.
- **Approved:** the contract → **Cancel Contract** → confirm. Refused once a payslip covers the contract's period
  (the contract has been paid, or a pay run is being prepared): end it with its **End Date** instead.
- **Approved and paid, with wrong terms:** an amendment (section 4); a wrong type or start date: end it and make the
  right one with **Next Contract** (section 5).

The status bar at the top of the contract cannot be clicked: contracts start through **Approve**, end through their
end date or the employee's departure, and are cancelled only through **Cancel Contract**.

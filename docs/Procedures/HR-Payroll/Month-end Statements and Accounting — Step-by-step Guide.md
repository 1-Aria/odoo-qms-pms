# Month-end Statements and Accounting — Step-by-step Guide

Draft in English for testing; Vietnamese after review. After the month's run is approved: the statements for social
insurance, PIT, the union and overtime, and the accounting checks. The words are explained in *HR and Payroll — How
the System Works*. **Who:** the accountant (payroll **Reader**, with accounting rights) and the payroll Officer.

**The rule:** statements read the **approved and paid payslips** as they were approved. Nothing is recalculated, so a
statement always matches what was paid. A month appears only once its run is approved.

---

## 1. Make a statement

1. *Payroll → Monthly Inputs → Statements* → **New**.
2. **Kind** (table below), **Date From** (the first day of a month) and **Date To** (the last day of a month: the same
   month, a quarter, or the year).
3. **Generate**.
4. **Lines** opens the list. To keep or send it: select all → *Action* → **Export** → the columns → Excel.
5. When it has been filed: **Done**. A done statement cannot change; a payroll Manager can set it **Back to Draft**.

Generating again (while draft) replaces the lines: use it after an off-cycle run was approved.

| Kind | One line per | Contents | For |
|---|---|---|---|
| **SI contributions** | Insured payslip | SI base, UI base; the employee's SI, HI, UI; the employer's pension, sickness, accident, HI, UI; union fee; dues | Checking the SI agency's monthly notice before paying it; reconciling 33831, 33841, 33861 |
| **SI changes** | Employee whose insurance changed from the month before | *Joins*, *Leaves*, *Long absence* (no contribution that month: 14 working days or more without pay), *Returns*, *SI base change*, with the date and base | The increase and decrease report to the SI agency |
| **PIT for a period** | Payslip | Income, exempt income, insurance, family deduction, dependents, taxable income, PIT, method (*Progressive*, *Flat*, *Not withheld*) | The monthly or quarterly PIT return. Casual work is listed with *Not withheld* |
| **Annual PIT finalisation** | Employee | The year's totals, including the **Opening Data** of months paid before the new payroll | Year-end finalisation |
| **OT schedule** | Employee and month | Overtime hours by category, overtime pay, PIT-exempt overtime | The overtime register; the report to the labour authority after 200 hours in a year |
| **Union fee and dues** | Payslip | The employer's union fee (2% of the SI base) and members' dues | Paying the union fee |

**SI changes compares with the month before in the new payroll.** For November 2026, the first month, it shows the
labour contracts as *Joins* and does not show the employees who stopped being insured because they became casual
work: list those from the old insured list. From December it compares two months of the new payroll.

---

## 2. Opening data (once a year, before the annual statement)

For the months of the year paid before the new payroll (January–October 2026):

1. *Payroll → Monthly Inputs → Opening Data* → **New**, one per employee and year.
2. **Year**, **Months** (months paid outside the new payroll), and their totals: **Income**, **Exempt Income**,
   **Insurance**, **Family Deduction**, **Taxable Income**, **PIT**, **OT Hours**.

They are added to the *Annual PIT finalisation* and to the year's overtime hours (the 300-hour limit).

---

## 3. Accounting checks (accountant)

### 3.1 The run's entry

The run → **Journal Entry** (posted at approval, dated the month's last day, journal *Payroll*). Only labour, probation
and training payslips are posted; casual work is not.

| Account | Side | What |
|---|---|---|
| 6220 / 6271 / 6421 | Debit | Gross pay and employer contributions, by cost group (production / factory support / administration) |
| 3341 | Credit | Each employee's gross pay |
| 3341 | Debit | Each employee's insurance, PIT, dues, damage |
| 33831, 33841, 33861 | Credit | SI, HI and UI, employee and employer |
| 33821 | Credit | Union fee |
| 338212 | Credit | Union dues |
| 33351 | Credit | PIT withheld |
| 7110 | Credit | Damage compensation |

Check: the entry balances; the expense by cost group is as expected; the employer contributions match the *SI
contributions* statement.

### 3.2 The payments

At **Mark Transfers as Paid**, an entry in the bank journal per payment list: Debit 3341 per employee, Credit the
bank's outstanding payments account (1132). Each posted employee's 3341 is then reconciled to zero. Reconcile 1132
with the bank statement as usual.

Check: *Accounting → Reporting → OCA accounting reports → Open Items* → **Date At** (a day after payday) → **Filter
accounts**: 3341 → **View**. Once paid, the month's employees have no open balance.

### 3.3 Not in the payroll's accounting

- **Casual work**: its pay and cash payments are not posted by the payroll. The accountant decides how they are
  booked.
- **Salary advances** paid outside the payroll (before go-live): booked as they were paid; the payroll only settles
  them on the payslip.
- **The SI and union payments** to the agencies, and the PIT payment: booked by the accountant against 338x and 33351
  as usual.

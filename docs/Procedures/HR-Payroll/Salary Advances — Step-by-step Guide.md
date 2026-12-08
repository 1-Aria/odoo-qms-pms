# Salary Advances — Step-by-step Guide

Draft in English for testing; Vietnamese after review. A salary advance is part of the month's pay paid early, on the
15th or when a worker asks. It is not a loan and not a deduction: payday pays the rest of the month's pay. The words
are explained in *HR and Payroll — How the System Works*.

**Who:** **O** = payroll Officer (requests, payment list, *Mark as Paid*), **R** = Reviewer, the HR manager (approves).

**The rules the system applies**
- **Workers only** (pay group *Worker*). For anyone else the advance is refused, note or not.
- **The limit:** 50% of the pay earned in the month up to the day before the advance's date, less advances already
  taken in the month. *Earned to Date* = the monthly amount × days worked so far ÷ 26. Days worked come from
  attendance, so **import attendance up to the day before the advances first**.
- **Above the limit**, the advance can be approved only with a **Limit Note** (the reason).
- Paid by **bank transfer** (labour contracts) or **in cash** (casual work), like the payslip.
- **On payday**, the month's payslip settles the advance: the payslip shows *Advance settled* and the *Amount to pay*
  is the rest. An advance larger than the month's net pay is settled up to the net pay; the rest is settled the next
  month.

---

## 1. The 15th: advances for many workers at once (a batch)

### 1.1 Make the batch (O)

1. *Payroll → Monthly Inputs → Advance Batches* → **New**.
2. **Requested Payment Date**: the day the advance is paid (e.g. 15/12/2026). **Reason**: e.g. *Tạm ứng lương 15/12*.
3. Who: **Pay Group** *Worker*; **Departments** to limit it to some departments (empty = all).
4. How much:
   - **Amount Mode** *Fixed Amount* and **Fixed Amount** (e.g. 1,000,000): the same for everyone; or
   - **Amount Mode** *Share of Monthly Amount* and **Share** (e.g. 0.5): each person's amount is worked out from
     their pay, rounded down to **Round Down To** (1,000).
5. **Generate**.

You should see, tab **Advances**: one line per eligible worker, with **Earned to Date**, **Limit Left** and, ticked,
**Above Limit** where the amount is over the limit.

6. Remove the workers who do not want an advance (delete the line). Change an amount on its line if needed.
7. For a line **Above Limit** that should still be paid: write the **Limit Note**. Otherwise lower the amount or delete
   the line.

### 1.2 Approve (R)

The batch → **Approve**.

You should see: the lines *Approved*. Refused, with the names, for lines above the limit without a note.

### 1.3 Pay (O)

1. The batch → **Create Payment List**.
2. The payment list opens: *Action* → **Export Excel** → **Template** *Bank Transfer (Agribank)* → **Export** for the
   bank (open the file in Excel and save it once before uploading); **Print Cash List** for cash.
3. After paying: **Mark Transfers as Paid** and **Mark Cash as Paid**, with the **Payment Date**.

You should see: the advances *Paid*, each with its **Payment Date**. Transfers are posted in accounting.

---

## 2. Any day: one worker asks (a single advance)

1. *Payroll → Monthly Inputs → Salary Advances* → **New** (O).
2. **Employee**, **Requested Payment Date**, **Amount**, **Reason**.
3. Check **Eligible** (ticked: a worker), **Earned to Date** and **Limit Left**. Above the limit: a **Limit Note**, or a
   lower amount.
4. **Approve** (R).
5. **Create Payment List** (O), pay, **Mark … as Paid**, as in 1.3. Several single advances can be handled together: select
   them in the *Salary Advances* list and use the buttons at the top of the list, **Approve** (R) and **Create
   Payment List** (O), to pay them with one payment list.

---

## 3. Cancel an advance

- **Not yet paid:** the advance → **Cancel** (O). It leaves its payment list.
- **Already paid:** only the Reviewer can cancel it, and only while no approved payslip has settled it. Use it when the
  money was returned.

---

## 4. On payday

Nothing to do: when the month's run is calculated, each payslip settles the worker's paid advances, oldest first.

You should see:
- on the payslip: *Advance settled* and *Amount to pay*;
- on the advance, tab **Settlements**: the payslip and the amount settled; **Balance** 0 once the run is approved;
- an advance larger than the month's net pay: the check *Advance larger than net pay, carried forward* (a warning
  for the reviewer); the **Balance** is settled the next month.

Do not: record an advance as a deduction or in a timesheet. Advances paid outside Odoo must be entered as advances
and marked paid, or payday pays them a second time.

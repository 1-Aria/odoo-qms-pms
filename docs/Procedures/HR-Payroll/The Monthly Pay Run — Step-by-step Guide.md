# The Monthly Pay Run — Step-by-step Guide

Draft in English for testing; Vietnamese after review. From the first day of the next month to payday: which screen
to open, what to fill in, which button to press, and what you should see. The words (pay lines, monthly summary,
entered amount, check levels, roles) are explained in *HR and Payroll — How the System Works*. Salary advances have
their own guide.

**Who:** **O** = payroll Officer, **R** = Reviewer (HR manager), **A** = Approver (director). The person who calculates
the run cannot approve it.

| Step | When | Who |
|---|---|---|
| 1. Attendance and time off complete | Last days of the month, 1st | HR, line leaders |
| 2. Build the month | 1st–2nd | O |
| 3. Attainment and scores | 1st–2nd | O |
| 4. Entered amounts | 1st–3rd | O |
| 5. Damage decisions | 1st–3rd | O |
| 6. Approve entered amounts | 3rd | A |
| 7. Close attendance | 3rd | O |
| 8. Calculate | 3rd–4th | O |
| 9. Work through the check results | 3rd–6th | O, R |
| 10. Review | 6th | R |
| 11. Approve | 7th | A |
| 12. Pay | By the 10th | O |
| 13. Payslips and reports | After payday | O |
| 14. A mistake found after approval | Next month | O |

---

## 1. Attendance and time off complete (HR)

Before the month is built, everything about time must be in Odoo:

1. **Attendance imported** for the whole month (*Attendances*).
2. **Every correction made by hand has its reason.** *Attendances* → the attendance → **Correction Reason** (e.g.
   *Quên chấm công*, *Cúp điện*, *Đi giao hàng*). A forgotten scan, a power cut, work outside the factory: add or change
   the attendance and write the reason. Without a reason, the correction is not shown to the reviewer.
3. **Leave fully approved.** *Time Off → Management → Time Off*, filter *Waiting For Me* (on when the list opens): approve every request of the
   month. A request with only its first approval is not paid.
4. **Public holidays** of the month entered as whole days (*Time Off → Configuration → Public Holidays*, from 00:00 to
   23:59).

To see every correction of the month: *Attendances*, list view, filter **Correction Reason is set** (add it once with
*Add Custom Filter* and save it as a favourite).

Do not: type pay for time in timesheets (*Bonus Hour*). Time is paid from attendance only.

---

## 2. Build the month (O)

1. *Payroll → Monthly Inputs → Payroll Periods* → **New**.
2. **Date From**: the first day of the month (e.g. 01/12/2026). Save.
3. **Build Summaries**.

You should see: the button **Inputs** at the top shows one summary per employee with a contract in the month. Open
it: days worked, paid days, leave, overtime by category, late arrivals.

Building again is safe as long as attendance is open: it recalculates days and hours from attendance and keeps the
attainment and entered amounts. Build again after any attendance or leave change.

---

## 3. Attainment and scores (O)

Every worker needs an attainment and every employee with performance pay a score. **Until IE is live, it is 100%.**

1. *Payroll → Monthly Inputs → Monthly Inputs*, filter **Attainment missing**, *Group By → Department*.
2. Workers (departments under *Production*): select all rows of the group → in one row set **Attainment** `1` and
   **Attainment Source** *Supervisor* → confirm the change for all selected rows.
3. The other departments: the same with **Attainment Source** *Manager*.
4. A different value for one person: change it on that row; with source *Override*, the **Attainment Note** is
   required (the reason).

You should see: the filter *Attainment missing* is empty, except people with no variable pay (piece workers, the
director), who need none.

---

## 4. Entered amounts (O)

Output pay, piece pay and bonuses are entered on each employee's summary.

1. *Payroll → Monthly Inputs → Monthly Inputs* → the employee → tab **Entered Lines** → **Add a line**.
2. **Component**, then **Amount**, and a **Description** (what it pays, e.g. *Sản lượng chằn gòn*):

| Component | For |
|---|---|
| Efficiency bonus | Output above the target |
| Piece pay | Work paid by pieces: alone (casual output work) or beside the salary |
| One-time bonus | A bonus decided by the director |
| Annual bonus | The 13th-month bonus |
| Untaken leave pay | A leaver's annual leave not taken |

3. Save. The line shows **Approved By** empty: it is not paid until the Approver approves it (step 6).

Do not: enter deductions here (uniforms, damage: step 5; advances: the advance guide; insurance: calculated by the
system). Do not enter Bonus Hours: they are attendance corrections (step 1).

---

## 5. Damage decisions (O)

Only for a written decision under the work rules: a uniform not returned, a lost ID card, damaged equipment.

1. *Payroll → Monthly Inputs → Damage Decisions* → **New**.
2. **Employee**, **Decision** (the decision's number), **Decision Date** (within the month or before), **Reason**,
   **Amount decided**. Save.

You should see, after the run is calculated: tab **Deductions** with the payslip and the amount taken, at most 30% of
the month's pay after insurance and PIT. The rest is taken the next month. After the run's approval, **Deducted** and
**Balance** are updated, and the state becomes *Settled* when nothing is left.

---

## 6. Approve entered amounts (A)

1. *Payroll → Monthly Inputs → Monthly Inputs* → the employee → tab **Entered Lines**.
2. Check the amount and description; **Approve** (✓) at the end of the line. **Reset** (↺) takes the approval back.

To find the lines still to approve: calculate the run once (step 8) and look at *Check Results* → check *Entered
amount without an approver*: each line is listed with the employee and amount.

---

## 7. Close attendance (O)

*Payroll → Monthly Inputs → Payroll Periods* → the month → **Close Attendance**.

You should see: **Attendance Closed** ticked. Days and hours are frozen; the run can now be calculated.

To change attendance after closing: a payroll Manager presses **Reopen Attendance**, the change is made, then
**Build Summaries** and **Close Attendance** again. Not possible once the run is approved.

---

## 8. Calculate (O)

1. *Payroll → Payslips Batches* → **New**.
2. **Payroll Period**: the month. **Kind**: *Regular*. Save. The name is filled in (*Payroll 2026-12*).
3. **Calculate**. It takes 2–3 minutes.

You should see:
- the state *Calculated*, and one payslip per employee with a contract in the month;
- at the top, the button with the number of **errors** and **warnings**;
- *Workflow*: who calculated and when.

Calculating again is always possible before approval: after any change (attendance reopened, an amount approved, a
damage decision, a contract corrected), press **Calculate** again.

---

## 9. Work through the check results (O, R)

1. On the run: the button with the errors and warnings, or *Payroll → Monthly Inputs → Check Results*.
2. *Group By → Check*.
3. **Errors first** (the Officer): fix the source and calculate again until there are none.

| Error | Fix |
|---|---|
| Entered amount without an approver | Approver: step 6 |
| Attainment or score missing | Step 3 |
| Bank account, personal ID or SI number missing | Complete the employee (CCCD; bank account for a labour, probation or training contract) |
| Attendance or IE period not closed | Step 7 |
| Payslip cannot be calculated | As the message says |
| Negative net pay | Check the damage decision and entered amounts |
| Accounts for posting missing | Accountant: the department's cost group |

4. **Warnings** (the Reviewer): read each one, check it, and type a note in the list's **Reviewer's note** column (e.g. *Đã kiểm tra: cúp điện
   25/11, có xác nhận tổ trưởng*). Filter **Without note** shows what is left. Usual warnings:

| Warning | Check |
|---|---|
| Attendance corrected by hand | The days and reasons listed: true, and agreed by the line leader? |
| Overtime above the limit | Hours over 40 in the month or over the day's limit |
| Net pay changed sharply from last month | The reason: leave, start or end, output |
| Variable pay unchanged at 100% for months | Expected until IE is live |

5. **Notes** need nothing: casual workers without CCCD, PIT not withheld on casual pay, days over 12 hours.

**A note is lost when the run is calculated again**, because the findings are made anew. Write notes last, after the
final calculation.

---

## 10. Review (R)

On the run: **Review**.

You should see: the state *Reviewed*. Refused, with the names of the first payslips concerned, while an error remains
or a warning has no note.

To change something after review: **Back to Calculated**, fix, **Calculate**, notes again, **Review**.

---

## 11. Approve (A)

**This is the point of no return.** After approval, nothing in the month's payslips can change (step 14).

1. Check the run's totals and a few payslips.
2. **Approve**.

You should see:
- the state *Approved*, and the Approver and time under *Workflow*;
- the button **Journal Entry**: the month's entry for labour, probation and training payslips;
- the button **Payment List**: who is paid how much, by transfer or in cash.

Refused when the Approver also calculated the run, or an error remains.

---

## 12. Pay (O)

1. On the run: **Payment List**.
2. *Action* → **Export Excel** → **Template** *Bank Transfer (Agribank)* → **Export** → the file: the bank file (one
   line per bank transfer, the amount after advances). Open it in Excel and save it once, then upload it to the bank.
   The template *Cash File* gives the cash payments as Excel.
3. **Print Cash List**: the list of cash payments, with a column for each employee's signature.
4. After the bank has paid: **Mark Transfers as Paid** → check the **Payment Date** → confirm.
5. After the cash is handed out: **Mark Cash as Paid** → the payment date → confirm. To pay part of the list first,
   remove the lines not yet paid from the window before confirming; mark them later.

You should see: the payment list *Paid* and the run *Paid*. The bank payment is posted in accounting.

---

## 13. Payslips and reports (O)

| What | Where |
|---|---|
| Payslips for every employee (PDF) | The run → **Print Payslips** |
| One employee's payslip | The run → the payslip → **Print** → *Payslip (Vietnam)* |
| Payroll register (Excel) | The run → *Action* → **Export Excel** → template *Payroll Register* → **Export**. A payroll Manager adds the action once, in developer mode: *Settings → Technical → Excel Import/Export → Templates → Payroll Register → Add Export Action* |
| Attendance sign-off sheet (Excel) | The period → *Action* → **Export Excel** → template *Attendance Sign-off* (the action added once the same way) |
| Totals by department, component, employee | *Payroll → Monthly Inputs → Payroll Analysis* (pivot; download to Excel) |
| The month's journal entry | The run → **Journal Entry** |

Statements for SI, PIT and the union: the month-end statements guide.

---

## 14. A mistake found after approval (O)

The approved month never changes. The correction goes into the next month's payslip, as an entered amount that
**belongs to** the month it corrects:

1. The next month's summary of the employee → **Entered Lines** → **Add a line**.
2. **Component**: the one that was wrong (e.g. *Base salary*, *Productivity pay*, *Efficiency bonus*).
3. **Amount**: the difference; negative to take back an overpayment.
4. **Belongs to month**: the first day of the month it corrects (e.g. 01/11/2026).
5. **Description**: what was wrong.
6. The Approver approves it, like any entered amount.

You should see on the next payslip: the line, with the month it belongs to after its name.

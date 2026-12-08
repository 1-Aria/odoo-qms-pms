# Attendance and Time Off — Step-by-step Guide

Draft in English for testing; Vietnamese after review. How time gets into Odoo so that the pay run pays it right:
attendance, corrections, time off, public holidays, and the month-end check. The words are explained in *HR and
Payroll — How the System Works*. **Who:** HR, line leaders for corrections and leave, the payroll Officer for the
month-end check.

**The rule:** the pay run pays time **only from attendance and approved time off**. Nothing typed elsewhere
(timesheets, notes) is paid.

---

## 1. Attendance

1. Import the fingerprint data as usual, at least every week, and **up to the 14th before the 15th** (salary advances
   use the days worked so far).
2. *Attendances → Management*: every employee's check-in and check-out per day.

What the system does with it:
- **Early check-ins are moved to the shift start** automatically, once the attendance has both times: at the import,
  or at the kiosk when the employee checks out. A 07:05 scan for the 07:30 shift becomes 07:30. The scanned time stays
  in **Original Check In** (an optional column of the list). A check-in during a shift (a late arrival) is not moved.
  Nobody needs to run *Normalize Attendance* any more.
- **Lateness** up to 5 minutes is forgiven; beyond that the late minutes are not paid.
- **Overtime** counts when the employee stays more than 48 minutes beyond the shift, and then counts in full. It is
  approved automatically on saving.
- **A day without check-out** is not counted until it is corrected (section 2).
- **Days are counted on the employee's working schedule** (on the contract). A double-shift schedule with *Hours per
  Paid Day* 8 pays two days for a 16-hour day.

Do not: change the two tolerances (*Attendances → Configuration*: *Tolerance Time In Favor Of Company* 48 minutes and
*Tolerance Time In Favor Of Employee* 5 minutes). Changing them recalculates every past attendance and takes a long
time. Do not change *Normalize Attendance Times* either (*Early Check-In Window* 1440, the other three 0), and keep
**Control Corrections** on (*Attendances → Configuration*, block *Corrections*).

---

## 2. Corrections

Any attendance added or changed by hand is a correction: a forgotten scan, a power cut, a machine fault, work outside
the factory (deliveries, errands), overtime not agreed.

1. *Attendances → Management* → the employee's day → **New** (a missing day) or open the attendance (wrong times).
2. **Check In**, **Check Out**: the real times.
3. **Correction Reason**: why (e.g. *Quên chấm công*, *Cúp điện, không chấm công được*, *Đi giao hàng*, *Tăng ca không
   được duyệt*). Required for every correction, even small ones: Odoo refuses to save a correction without it.
4. Save.

Odoo marks every attendance added or changed by hand as **Changed by Hand** (an optional column of the list), whatever
the reason says. Nobody can remove the mark. Imported scans and kiosk scans are not marked.

A missing day added with **New** is treated like an import: an early check-in is moved to the shift start. A time
changed on an existing attendance is kept exactly as typed.

You should see, after the month is calculated: the payslip's check *Attendance corrected by hand*, listing the days
and reasons for the reviewer.

To see every correction of the month: *Attendances → Management*, filter **Changed by Hand**.

Deleting: only an attendance *Administrator* can delete an attendance. Correct a wrong attendance instead (times and
reason). A closed month cannot be changed at all (section 6).

Overtime not agreed: set the check-out to the shift's end, reason *Tăng ca không được duyệt*. Overtime agreed for work
outside the factory: add the hours as an attendance after the day's check-out, reason *Đi giao hàng*.

---

## 3. Time off

1. *Time Off → Management → Time Off* → **New** (or the employee asks from their own access): the employee, **Time Off
   Type**, dates, **Description**.
2. Approve it to the end: *Time Off → Management → Time Off*, filter *Waiting For Me* (on when the list opens), **Approve** (and **Validate** where
   a second approval is needed). **Only a fully approved request counts.**

| Time Off Type | Paid |
|---|---|
| Paid Time Off (annual leave) | Yes, at the base salary (3,700,000 ÷ 26 a day). Not for casual work |
| Unpaid | No |
| Sick Time Off | Paid by social insurance, not the company, when the type has **Paid by social insurance** ticked (*Time Off → Configuration → Time Off Types*) |

Time off on a day the employee also scanned in counts as worked, not as leave.

Sick leave: the company does not pay these days; the employee claims the benefit from social insurance through the
company, outside Odoo. Attach the hospital paper to the request: set the type to require it (*Time Off →
Configuration → Time Off Types* → *Sick Time Off* → **Supporting Document**).

---

## 4. Public holidays

1. *Time Off → Configuration → Public Holidays* → **New**.
2. **Name**, **Start Date** 00:00, **End Date** 23:59 of the same day (or the last day). **Working Hours** empty, so it
   applies to every schedule.

What it pays: a public holiday on a working day is a paid day at the base salary, for everyone except casual work.
Work on a public holiday is overtime at 300%.

---

## 5. Leaving and joining mid-month

- **Joining:** the contract's start date; attendance before it is not paid.
- **Leaving:** archive the employee with the departure date (*Employees and Contracts*, section 6); attendance after it
  is not paid.

---

## 6. The month-end check (payroll Officer)

Before closing attendance (pay run guide, step 7):

1. *Payroll → Monthly Inputs → Payroll Periods* → the month → **Build Summaries**.
2. **Inputs** → the list of summaries. Look for unusual figures; open a summary for its detail:

| Field | Look at |
|---|---|
| **Days without check-out** | Must be 0: correct them (section 2) and build again |
| **Unexcused absences** | Scheduled days without attendance or leave. Leave missing, or a scan lost? |
| **Late arrivals** | As expected? |
| **Days over 12 hours** | Long days: double shifts, or a check-out forgotten for a day? |
| **OT over the daily limit** | Overtime beyond the legal daily limit |
| **Days corrected by hand** | The corrections of the month (the reasons are on the attendances) |
| **Leave** | The leave counted, by type |

3. Print the **Attendance Sign-off** sheet if the line leaders sign their teams' days: the period → *Action* → **Export
   Excel** → template *Attendance Sign-off*.
4. When everything is right: **Close Attendance**. Import every scan of the month first: once closed, the month's
   attendances cannot be added (late scans included), changed or deleted.

A change after closing needs a payroll Manager (**Reopen Attendance**), then **Build Summaries** and **Close
Attendance** again. Not possible once the month's run is approved: the change then goes into the next month as an
adjustment (pay run guide, step 14).

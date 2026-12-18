Give line leaders *Industrial Engineering: Line Leader*, and the production managers who decide grants
*Industrial Engineering: Grant Approver*. Leaders request grants under *Industrial Engineering → Time*, one at
a time or for several workers at once; approvers approve or refuse them under *Grant Requests*, and can send a
decided grant back while its period is open. The IE sets a cap per worker-day on the codes that need one.

After each attendance import, an IE manager sets the period's *Attendance Complete Through*. Set it to the
period's last day when payroll closes attendance, and close the IE period only after that: attendance
corrected after the IE close never reaches the closed period. A period closes only when attendance is complete
through its last day and no grant request in it is waiting.

Worker-days are rebuilt every night, up to yesterday, and at once when *Attendance Complete Through* changes or
an IE manager clicks *Recompute Period*. The filter *Grants above Paid Minutes* lists days whose approved grants
exceed the paid minutes once attendance is in.

*Industrial Engineering → Reporting* holds Lost Time (approved off-standard minutes by code, line and worker),
Idle Time, Grant Audit (approved grants by code and line; group by requester or approver) and Pace (by family,
over credits with bundle minutes). Ratios in grouped lists and pivots are ratios of sums.

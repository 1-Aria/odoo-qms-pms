In *Attendances → Configuration*, block *Normalize Attendance Times*, set the windows in minutes:

- *Early Check-In Window*: a check-in this long or less before the start of the shift it begins is
  moved to that start. 1440 moves any earlier check-in of the day.
- *Late Check-In Window*: a check-in this long or less after the start of the shift it falls in is
  moved to that start.
- *Early Check-Out Window*: a check-out this long or less before the end of the shift it falls in is
  moved to that end.
- *Late Check-Out Window*: a check-out this long or less after the end of its shift is moved to that
  end; a later one is kept, overtime included.

0 turns a window off; all four are 0 by default. Scripts that load times on purpose can pass the
context key `attendance_normalize_skip`.

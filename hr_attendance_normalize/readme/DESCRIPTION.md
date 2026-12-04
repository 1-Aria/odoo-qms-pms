Moves scanned attendance times to the start or end of their shift in the working schedule when
they fall within a window set per company: an early check-in to the shift start, a short overstay
to the shift end, and so on. Each end has an early and a late window.

Each end finds its own shift by where it falls. A check-in inside a shift belongs to that shift (on
time or late); one before the first shift or in a gap such as lunch is early for the next shift. A
check-out inside a shift is an early leave from it; one after a shift is a late check-out of it. A
scan inside a shift is never moved to another shift, except between two shifts that touch (one ends
when the next begins), where the attendance goes to the shift it covers longer.

An attendance is normalized once it has both times: at creation when both are given (an import),
else when its check-out is first recorded (the kiosk, the systray, closing it by hand), both ends
together. Times changed by hand on a complete attendance are left alone. The time as recorded is
kept in *Original Check In* / *Original Check Out*.

The shift times are those of the calendar lines in force that day, in the employee's time zone,
with lunch breaks left out. Rest days, public holidays and flexible schedules are not changed.
Because the times are normalized before they are saved, Odoo computes overtime once, on the
normalized times.

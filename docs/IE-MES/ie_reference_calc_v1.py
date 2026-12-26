#!/usr/bin/env python3
"""
IE module - reference calculator for the v1 acceptance cases.

Companion to IE_Acceptance_Test_Cases_v1.1.md, which is based on
IE_Business_Logic_Spec_v1.1.md (rules of record) and IE_Framework_Rationale_v1.1.md.
Replaces ie_reference_calc.py (spec v0.6, test cases v0.3), which is kept as history.

What it does
  1. Implements the spec's formulas in plain Python (no Odoo), as a readable reference.
  2. Computes every calculated case from its inputs.
  3. Compares each result with the expected value written in the case document.

Usage
  python3 ie_reference_calc_v1.py                                       run all calculated cases
  python3 ie_reference_calc_v1.py --doc IE_Acceptance_Test_Cases_v1.1.md
                                                                        also check that the document
                                                                        shows the same expected values

Expected values are written as they appear in the document ("76.4%", "1,168", "20.1").
A computed value passes when it rounds to the displayed value (tolerance = half a unit of
the last displayed digit). Percentages are compared on the percent scale.

The Odoo implementation is correct when its results for the same inputs pass the same checks.
"""
import re
import sys

# --------------------------------------------------------------------------------------
# Parameter set P1: the spec's starting values (spec v1.1 §12).
# --------------------------------------------------------------------------------------
P1 = {
    "theta": 0.70, "theta_floor": 0.30,          # §8.4
    "k_def": 1.0,                                # §6.3
    "eff_min": 0.80, "dr_max": 0.015,            # §9.4
    "min_volume": 600.0, "window_days": 60,      # §9.3
    "inactive_days": 365,                        # §9.7
    "family_a": (5, 2), "family_c": 3,           # §3.5: A = H + J >= 5 and Q >= 2; C = H + J <= 3
    # §9.5: (grade, families, of which Grade A, of which Grade B or A)
    "grades": [("G4", 6, 2, 0), ("G3", 4, 1, 0), ("G2", 2, 0, 1)],
    "ramp": {                                    # §8.3: r(d) per day of the operation; r = 1 after the list
        "R1": [0.75, 0.90],
        "R2": [0.500, 0.6875, 0.875],
        "R3": [0.40, 0.55, 0.70, 0.85, 0.95],
    },
    "run_break_days": 2, "repeat_days": 90,      # §8.1, §8.2 (no ramp within the repeat window)
    "return_days": 365,                          # §8.1 (labels only)
    "bundle_cap": 3.0, "combined_gap_min": 2.0,  # §9.2
    "repeat_window_s": 30, "undo_window_s": 60,  # §4.2, MES-12
    "identity_timeout_h": 2.0,                   # MES-11
}
P = P1

# --------------------------------------------------------------------------------------
# Fixture F1: style PS-01 (rationale §2.1). op: (name, family, grade, skill-evaluated, SAM)
# --------------------------------------------------------------------------------------
PS01 = {
    1: ("Placket attach", "Placket setting", "A", True, 1.60),
    2: ("Shoulder join", "Seam join", "C", True, 0.60),
    3: ("Collar attach", "Collar setting", "A", True, 1.80),
    4: ("Sleeve attach", "Sleeve setting", "B", True, 1.40),
    5: ("Side seam", "Seam join", "C", True, 1.20),
    6: ("Sleeve hem", "Hemming", "C", True, 0.90),
    7: ("Bottom hem", "Hemming", "C", True, 0.80),
    8: ("Buttonhole & button sew", "Buttonholing", None, False, 1.70),
}
DAY = 480                       # paid minutes per normal day (fixture F2)
DAYS = 26                       # working days in the fixture month
LUNCH = (12 * 60, 13 * 60)      # calendar break, minutes from midnight


def hm(s):
    """'08:27' -> minutes from midnight."""
    h, m = s.split(":")
    return int(h) * 60 + int(m)


# --------------------------------------------------------------------------------------
# Formulas
# --------------------------------------------------------------------------------------
def overlap(a0, a1, b0, b1):
    return max(0, min(a1, b1) - max(a0, b0))


def nam(paid, grants):
    """§5.3: NAM = max(0, A - OS)."""
    return max(0.0, paid - sum(grants))


def em(pieces, sam):
    return pieces * sam


def dd(qty, sam, p=P):
    return qty * sam * p["k_def"]


def book_defects(bundle_qty, records):
    """§6.4: a record taking a bundle operation's defects above its quantity is rejected (None)."""
    booked, total = [], 0
    for q in records:
        if total + q > bundle_qty:
            booked.append(None)
        else:
            booked.append(q)
            total += q
    return booked


def bundle_minutes(start, end, std, breaks=(LUNCH,), p=P):
    """§9.2: elapsed minutes less calendar breaks inside, capped at bundle_cap x standard minutes.
    start/end in minutes; end may be on a later day (minutes past the start day's midnight)."""
    elapsed = end - start
    brk = 0
    for day in range(0, int(end // 1440) + 1):
        for b0, b1 in breaks:
            brk += overlap(start, end, day * 1440 + b0, day * 1440 + b1)
    return min(p["bundle_cap"] * std, elapsed - brk)


def combined_split(minutes, stds):
    """§9.2: a combined group's minutes split in proportion to standard minutes."""
    total = sum(stds)
    return [minutes * s / total for s in stds]


def family_nam(day_nam, bundle_min_by_family, em_by_family=None):
    """§9.2: NAM shared per worker-day by bundle minutes; by EM_g if there are none; none without credits."""
    total = sum(bundle_min_by_family.values())
    if total > 0:
        return {f: day_nam * m / total for f, m in bundle_min_by_family.items()}
    if em_by_family and sum(em_by_family.values()) > 0:
        t = sum(em_by_family.values())
        return {f: day_nam * e / t for f, e in em_by_family.items()}
    return {}


def efficiency(emn, nam_f):
    return emn / nam_f


def family_result(eff, dr, volume, pieces, last, p=P):
    """§9.3-9.4: 'proven' or 'below' when evaluated; otherwise the last result stands.

    Evaluated: enough volume and credited production pieces (repairs alone do not count)."""
    if volume < p["min_volume"] or pieces <= 0:
        return last
    return "proven" if eff >= p["eff_min"] and dr <= p["dr_max"] else "below"


def grade_proposal(profile_grade, approved_grade):
    """§9.6: proposed at every close while the profile's grade differs from the approved one."""
    if profile_grade == approved_grade:
        return None
    return "upgrade" if profile_grade > approved_grade else "downgrade"


def inactive(days_without_credits, p=P):
    """§9.7: no credits at all for the inactivity days."""
    return days_without_credits >= p["inactive_days"]


def family_grade(q, h, j, p=P):
    """§3.5 (DEC-11 revised 2026-12-26): a family's grade from its scores; None without scores."""
    if None in (q, h, j):
        return None
    hj_a, q_a = p["family_a"]
    if h + j >= hj_a and q >= q_a:
        return "A"
    return "C" if h + j <= p["family_c"] else "B"


def grade(families, p=P):
    """§9.5, the profile's grade. families: list of (proven, grade, skill_evaluated)."""
    q = [g for ok, g, se in families if ok and se]
    n, a, ba = len(q), sum(1 for g in q if g == "A"), sum(1 for g in q if g in ("A", "B"))
    for name, nmin, amin, bamin in p["grades"]:
        if n >= nmin and a >= amin and ba >= bamin:
            return name
    return "G1"


def r_of(curve, day, p=P):
    """§8.3: r on the operation's production day in the run; None: no approved ramp."""
    values = p["ramp"][curve] if curve else []
    return values[day - 1] if day <= len(values) else 1.0


def theta_day(shares, p=P):
    """§8.4. shares: list of (s_o, r_o) for the ramped operations the worker earned in that day."""
    s = sum(x for x, _ in shares)
    raw = p["theta"] * (sum(x * r for x, r in shares) + (1 - s))
    return max(p["theta_floor"], raw)


def excess(emn, tm):
    """§10.3 (no leeway since 2026-12-26)."""
    return max(0.0, emn - tm)


def ramp_requestable(days_since_style, p=P):
    """§8.2: refused by rule when the line made the style within the repeat window.

    days_since_style: days from the line's last production day of the style; None: never, or unknown."""
    return days_since_style is None or days_since_style > p["repeat_days"]


def run_label(days_since_style, days_after_start=None, p=P):
    """§8.1: information for the approver; it decides nothing."""
    if days_after_start is not None and days_after_start < p["repeat_days"]:
        return "start"
    if days_since_style is None or days_since_style > p["return_days"]:
        return "new"
    return "repeat" if days_since_style <= p["repeat_days"] else "return"


def ramp_minutes(curve, share, line_nam, p=P):
    """§8.2: the approver's estimate: the threshold minutes a ramp gives away on an operation with
    this share of the garment SAM, on a line with this NAM per day."""
    return sum((p["theta"] - theta_day([(1.0, r)], p)) * share * line_nam for r in p["ramp"][curve])


def sam_in_force(versions, date):
    """§3.3: the latest approved version dated on or before the date; 0 without one.
    versions: list of (date, SAM, approved)."""
    dated = [(d, sam) for d, sam, approved in versions if approved and d <= date]
    return max(dated)[1] if dated else 0.0


def parameter_change(date_from, today):
    """§12.1: a version may be added, corrected or withdrawn only while it lies ahead, on the first
    day of a month. date_from, today: (year, month, day)."""
    return date_from > today and date_from[2] == 1


def grant_approvable(paid, approved, minutes, cap=None, approved_in_code=0.0):
    """§5.2 (DEC-31 revised 2026-12-18): approval is refused when the day's approved grants would
    exceed its paid minutes, or the code's approved minutes would exceed the code's cap per
    worker-day where the IE has set one (cap None: no cap)."""
    if approved + minutes > paid:
        return False
    if cap is not None and approved_in_code + minutes > cap:
        return False
    return True


# --------------------------------------------------------------------------------------
# Cases: each returns {label: computed value}; EXPECTED holds the document's values.
# --------------------------------------------------------------------------------------
CASES = {}


def case(cid):
    def deco(fn):
        CASES[cid] = fn
        return fn
    return deco


# ---- 1. Capture ----------------------------------------------------------------------
@case("TC-CAP-01")
def _():
    std = 20 * 1.20
    b101 = bundle_minutes(hm("08:02"), hm("08:27"), std)
    b102_nofinish = bundle_minutes(hm("08:28"), hm("09:11"), std)
    b102_finish = bundle_minutes(hm("08:28"), hm("08:51"), std)
    idle_gap = hm("09:11") - hm("08:51")
    return {"credit": std, "credits 3": 3 * std, "b101": b101, "b102 no finish": b102_nofinish,
            "b102 finish": b102_finish, "gap": idle_gap}


@case("TC-CAP-02")
def _():
    # rule checks: repeat within the window is ignored; a finish needs the window to have passed
    assert 10 < P["repeat_window_s"]
    assert 45 > P["repeat_window_s"]
    return {}


@case("TC-CAP-04")
def _():
    assert 40 <= P["undo_window_s"] and not 75 <= P["undo_window_s"]
    return {}


@case("TC-CAP-07")
def _():
    stds = [20 * 0.90, 20 * 0.80]
    a, b = combined_split(38, stds)
    return {"group std": sum(stds), "sleeve hem": a, "bottom hem": b}


@case("TC-CAP-08")
def _():
    std = 20 * 1.20
    start, end = hm("16:50"), 1440 + hm("07:35")
    return {"elapsed": end - start, "cap": P["bundle_cap"] * std,
            "counted": bundle_minutes(start, end, std),
            "across lunch": bundle_minutes(hm("11:50"), hm("13:10"), std)}


@case("TC-CAP-09")
def _():
    assert P["identity_timeout_h"] == 2.0
    return {}


# ---- 2. Time --------------------------------------------------------------------------
@case("TC-TA-01")
def _():
    g = [25, 20]
    assert grant_approvable(480, 0, 25) and grant_approvable(480, 25, 20)
    return {"OS": sum(g), "NAM": nam(480, g)}


@case("TC-TA-02")
def _():
    assert grant_approvable(480, 0, 480)            # OS-04 has no cap
    return {"NAM": nam(480, [480])}


@case("TC-TA-03")
def _():
    # only approved grants count: a waiting or refused request leaves NAM at A
    waiting = nam(480, [])
    approved = nam(480, [40])
    assert grant_approvable(480, 40, 20)            # the approver's own entry
    with_own = nam(480, [40, 20])
    return {"NAM waiting": waiting, "NAM approved": approved, "NAM with own": with_own}


@case("TC-TA-04")
def _():
    assert not grant_approvable(300, 0, 360)        # attendance complete: A = 300
    assert grant_approvable(300, 0, 300)
    assert grant_approvable(480, 0, 360)            # provisional: the calendar's 480
    return {"NAM": nam(300, [360]), "above paid": 360 - 300}


@case("TC-TA-05")
def _():
    normal, ot_approved = 480, 60
    return {"A": normal + ot_approved, "provisional A": DAY}


@case("TC-TA-08")
def _():
    cap = 120.0                                     # OS-03, set by the IE for this case
    assert not grant_approvable(480, 0, 150, cap=cap)
    assert grant_approvable(480, 0, 120, cap=cap)
    assert not grant_approvable(480, 120, 30, cap=cap, approved_in_code=120)
    assert grant_approvable(480, 120, 60)           # OS-01, no cap
    assert grant_approvable(480, 0, 480)            # OS-04 on another day, no cap
    return {"NAM capped": nam(480, [120]), "NAM with breakdown": nam(480, [120, 60])}


@case("TC-TA-06")
def _():
    paid, os_, bm = 480, 45, 390
    idle = max(0, paid - os_ - bm)
    idle_nofinish = max(0, paid - os_ - 435)
    return {"idle": idle, "M8": idle / paid * 100, "idle no finish": idle_nofinish}


# ---- 3. Earned minutes, defects, repair, SAM ----------------------------------------
@case("TC-EM-01")
def _():
    g, d = em(280, 1.20), dd(3, 1.20)
    return {"EM_g": g, "DD": d, "EM_n": g - d}


@case("TC-EM-03")
def _():
    first = book_defects(20, [15, 10])
    assert first == [15, None], first
    corrected = book_defects(20, [15, 5])
    assert corrected == [15, 5], corrected
    line = book_defects(4, [3, 2])          # spec §6.4: a line's attributions <= its failed quantity
    assert line == [3, None], line
    return {"first": first[0], "DD": dd(15, 1.20), "DD corrected": dd(sum(corrected), 1.20),
            "line first": line[0]}


@case("TC-EM-05")
def _():
    return {"DD": dd(5, 1.70)}


@case("TC-EM-06")
def _():
    a_dd = dd(3, 1.20)
    b_credit = 3 * 1.20
    own = -dd(3, 1.20) + 3 * 1.20
    return {"A DD": a_dd, "B repair credit": b_credit, "own repair net": own}


@case("TC-EM-10")
def _():
    # only final results count (DEC-42): waiting counts nothing; approved, then corrected by reset to 2 pieces
    waiting = 0.0
    return {"waiting DD": waiting, "DD": dd(3, 1.20), "DD corrected": dd(2, 1.20)}


@case("TC-EM-07")
def _():
    # late: 100 pieces dated 31 October (closed), booked in November at its credit date's SAM
    return {"before": em(100, 1.40), "after": em(100, 1.55), "late": em(100, 1.40)}


@case("TC-EM-11")
def _():
    def sleeve(approved):
        return sam_in_force([((2026, 10, 1), 1.40, True), ((2026, 11, 1), 1.55, approved)], (2026, 11, 5))
    new = [((2026, 11, 1), 0.90, False)]
    new_approved = [((2026, 11, 1), 0.90, True)]
    return {"waiting": em(100, sleeve(False)), "approved": em(100, sleeve(True)),
            "no SAM": em(50, sam_in_force(new, (2026, 11, 5))),
            "new approved": em(50, sam_in_force(new_approved, (2026, 11, 5)))}


# ---- 4. Metrics -------------------------------------------------------------------------
@case("TC-MET-01")
def _():
    A, OS, NAM, EMg, EMn, bm = 480, 45, 435, 336.0, 332.4, 390
    return {"M1": EMn / NAM * 100, "M3": EMg / A * 100, "gross": EMg / NAM * 100,
            "M5": OS / A * 100, "M6": EMg / bm * 100, "M7": bm / NAM * 100,
            "M8": max(0, A - OS - bm) / A * 100, "identity": (EMg / NAM) * (1 - OS / A) * 100}


@case("TC-MET-02")
def _():
    A, OS, NAM, EMg, EMn, bm = 480, 45, 435, 336.0, 332.4, 435
    return {"M6": EMg / bm * 100, "M7": bm / NAM * 100, "M8": max(0, A - OS - bm) / A * 100,
            "M1": EMn / NAM * 100}


@case("TC-MET-03")
def _():
    a = [13680, 12480, 12480]
    os_ = [400, 300, 250]
    g = [10500, 8960, 8280]
    d = [36, 56, 18]
    A_, OS_, G, D = sum(a), sum(os_), sum(g), sum(d)
    N = A_ - OS_
    return {"A": A_, "OS": OS_, "NAM": N, "EM_g": G, "DD": D, "EM_n": G - D,
            "M4": G / N * 100, "M1 pooled": (G - D) / N * 100, "M3": G / A_ * 100,
            "M5": OS_ / A_ * 100, "identity": (G / N) * (1 - OS_ / A_) * 100}


# ---- 5. Skill -------------------------------------------------------------------------
@case("TC-SK-01")
def _():
    N = nam(DAYS * DAY, [300])
    shares = family_nam(N, {"Hemming": 6800, "Sleeve setting": 3800})
    hem, slv = shares["Hemming"], shares["Sleeve setting"]
    eff_hem = efficiency(6300, hem)
    eff_slv = efficiency(2660 - 56, slv)
    dr_slv = 40 / 1900
    assert family_result(eff_slv, dr_slv, 2660, 1900, "not yet") == "below"
    assert family_result(eff_hem, 0.0, 6300, 7000, "proven") == "proven"
    return {"share hem": hem / N * 100, "share slv": slv / N * 100, "NAM hem": hem, "NAM slv": slv,
            "Eff hem": eff_hem * 100, "Eff slv": eff_slv * 100, "DR slv": dr_slv * 100,
            "weighted": (6300 + 2604) / N * 100}


@case("TC-SK-02")
def _():
    a = family_nam(435, {"Collar setting": 300})["Collar setting"]
    b = family_nam(435, {"Collar setting": 435})["Collar setting"]
    return {"NAM scans 300": a, "NAM scans 435": b}


@case("TC-SK-03")
def _():
    s1 = family_nam(435, {"Collar": 200, "Hemming": 200})
    s2 = family_nam(435, {"Collar": 100, "Hemming": 200})
    return {"collar as worked": s1["Collar"], "eff collar as worked": 180 / s1["Collar"] * 100,
            "eff hem as worked": 150 / s1["Hemming"] * 100,
            "collar hidden": s2["Collar"], "eff collar hidden": 180 / s2["Collar"] * 100,
            "hem hidden": s2["Hemming"], "eff hem hidden": 150 / s2["Hemming"] * 100,
            "total": s2["Collar"] + s2["Hemming"]}


@case("TC-SK-04")
def _():
    s = family_nam(12000, {"Collar setting": 6000, "Buttonholing": 4000})
    return {"share": s["Collar setting"] / 12000 * 100, "NAM collar": s["Collar setting"],
            "Eff": 4500 / s["Collar setting"] * 100}


@case("TC-SK-05")
def _():
    s = family_nam(480, {}, {"Collar setting": 200, "Hemming": 100})
    return {"NAM collar": s["Collar setting"], "NAM hem": s["Hemming"]}


@case("TC-SK-06")
def _():
    assert family_nam(480, {}, {}) == {}
    return {}


@case("TC-SK-07")
def _():
    for last in ("proven", "below", "not yet"):
        assert family_result(0.40, 0.0, 500, 400, last) == last
        assert family_result(0.90, 0.0, 500, 400, last) == last
    assert family_result(0.95, 0.0, 900, 0, "not yet") == "not yet"   # repairs only
    return {"volume": 500}


@case("TC-SK-08")
def _():
    assert family_result(0.83, 0.010, 1200, 860, "not yet") == "proven"
    profile = grade([(True, "C", True), (True, "B", True)])            # Hemming, Sleeve setting
    assert profile == "G2" and grade_proposal(profile, "G1") == "upgrade"
    assert grade_proposal(profile, "G1") == "upgrade"                  # again at the next close
    assert grade_proposal(profile, "G2") is None
    return {}


@case("TC-SK-09")
def _():
    slv = family_result(0.75, 0.010, 2000, 1430, "proven")
    assert slv == "below"
    profile = grade([(True, "C", True), (slv == "proven", "B", True)])  # Hemming, Sleeve setting
    assert profile == "G1" and grade_proposal(profile, "G2") == "downgrade"
    slv = family_result(0.82, 0.010, 2000, 1430, slv)
    assert grade_proposal(grade([(True, "C", True), (slv == "proven", "B", True)]), "G2") is None
    return {}


@case("TC-SK-10")
def _():
    assert family_result(0.0, 0.0, 0, 0, "proven") == "proven"           # a year without collar work
    assert not inactive(364) and inactive(365)
    return {}


@case("TC-SK-11")
def _():
    assert family_result(0.96, 0.020, 3000, 2500, "not yet") == "below"
    assert family_result(0.96, 0.020, 3000, 2500, "proven") == "below"
    return {}


@case("TC-SK-12")
def _():
    A = [(True, "C", True), (True, "C", True)]                       # Seam join, Hemming
    B = [(True, "C", True), (False, "B", True)]                      # Hemming; Sleeve setting not yet
    B_later = [(True, "C", True), (True, "B", True)]
    C = [(True, "A", True), (True, "A", True), (True, "B", True),
         (True, "B", True), (True, "B", True), (True, "C", True),   # Placket, Collar, Sleeve, Pocket, Cuff, Hemming
         (True, None, False)]                                        # Buttonholing, not skill-evaluated
    C5 = C[:5] + [C[6]]
    four_one_a = [(True, "A", True), (True, "B", True), (True, "B", True), (True, "C", True)]
    four_one_b = [(True, "B", True)] + [(True, "C", True)] * 3
    six_c = [(True, "C", True)] * 6
    nse = [(True, None, False), (True, "C", True)]
    got = [grade(f) for f in (A, B, B_later, C, C5, four_one_a, four_one_b, six_c, nse)]
    assert got == ["G1", "G1", "G2", "G4", "G3", "G3", "G2", "G1", "G1"], got
    return {}


@case("TC-SK-15")
def _():
    scores = {"Placket setting": (3, 3, 2), "Collar setting": (3, 3, 3), "Sleeve setting": (2, 2, 2),
              "Seam join": (2, 1, 1), "Hemming": (2, 1, 1)}
    got = {f: family_grade(*s) for f, s in scores.items()}
    for __, family, g, skill_evaluated, __ in PS01.values():          # fixture F1 shows the same grades
        assert (got[family] if skill_evaluated else None) == g, family
    assert family_grade(1, 3, 3) == "B"                               # hard, but nobody sees a defect
    assert family_grade(2, 3, 2) == "A" and family_grade(1, 3, 2) == "B"
    assert family_grade(3, 2, 2) == "B"
    assert family_grade(3, 1, 1) == family_grade(3, 2, 1) == "C"      # consequence alone lifts nothing
    return {}


@case("TC-SK-16")
def _():
    def profile(sleeve):
        return grade([(True, family_grade(2, 1, 1), True), (True, sleeve, True)])   # Seam join, Sleeve setting
    assert profile(family_grade(2, 2, 2)) == "G2"
    rescored = profile(family_grade(2, 2, 1))                         # J from 2 to 1: Grade C
    assert rescored == "G1" and grade_proposal(rescored, "G2") == "downgrade"
    december = dict(P, family_c=4)                                    # Grade C threshold from 1 December
    assert family_grade(2, 2, 2) == "B" and family_grade(2, 2, 2, december) == "C"
    assert profile(family_grade(None, None, None)) == "G1"            # not scored yet
    return {}


# ---- 6. Bonus -------------------------------------------------------------------------
@case("TC-INC-01")
def _():
    N = nam(DAYS * DAY, [300, 150])
    g = em(9000, 0.80) + em(1500, 1.20)
    d = dd(50, 0.80)
    tm = P["theta"] * N
    return {"NAM": N, "EM_g": g, "DD": d, "EM_n": g - d, "M1": (g - d) / N * 100,
            "M3": g / (DAYS * DAY) * 100, "TM": tm, "X": excess(g - d, tm)}


def month_A():
    a = DAYS * DAY + 1200
    N = nam(a, [150, 250])
    g = em(7800, 1.20) + em(950, 1.20)
    d = dd(30, 1.20)
    return a, N, g, d


@case("TC-INC-02")
def _():
    a, N, g, d = month_A()
    tm = P["theta"] * N
    return {"A": a, "NAM": N, "EM_g": g, "DD": d, "EM_n": g - d, "M1": (g - d) / N * 100,
            "TM": tm, "X": excess(g - d, tm)}


@case("TC-INC-03")
def _():
    N = nam(DAYS * DAY, [200, 100])
    g = em(7000, 0.90) + em(1900, 1.40)
    d = dd(40, 1.40)
    tm = P["theta"] * N
    return {"NAM": N, "EM_g": g, "DD": d, "EM_n": g - d, "TM": tm, "X": excess(g - d, tm),
            "M1": (g - d) / N * 100}


@case("TC-INC-04")
def _():
    N = nam(DAYS * DAY, [150, 100])
    g = em(1500, 1.80) + em(1600, 1.60) + em(1200, 1.70) + em(700, 1.40)
    n = g - dd(10, 1.80)
    tm = P["theta"] * N
    return {"NAM": N, "EM_g": g, "EM_n": n, "TM": tm, "short": tm - n, "X": excess(n, tm)}


@case("TC-INC-07")
def _():
    return {"d1": theta_day([(1, r_of("R2", 1))]) * 100, "d2": theta_day([(1, r_of("R2", 2))]) * 100,
            "d3": theta_day([(1, r_of("R2", 3))]) * 100, "d4": theta_day([(1, r_of("R2", 4))]) * 100,
            "other operation": theta_day([]) * 100, "half": theta_day([(0.5, r_of("R2", 1))]) * 100,
            "R3 raw": P["theta"] * r_of("R3", 1) * 100, "R3": theta_day([(1, r_of("R3", 1))]) * 100,
            "mixed": theta_day([(0.3, r_of("R2", 1)), (0.2, r_of("R1", 2))]) * 100}


@case("TC-INC-08")
def _():
    n = 465
    ramp_eff = [0.40, 0.55, 0.70]
    normal = DAYS * n * 0.79
    new = (DAYS - 6) * n * 0.79 + 2 * sum(n * e for e in ramp_eff)
    tm_flat = DAYS * P["theta"] * n
    tm_ramp = (DAYS - 6) * P["theta"] * n + 2 * sum(theta_day([(1, r_of("R2", d))]) * n for d in (1, 2, 3))
    x_n, x_f, x_r = excess(normal, tm_flat), excess(new, tm_flat), excess(new, tm_ramp)
    return {"EM_n normal": normal, "EM_n new styles": new, "TM flat": tm_flat, "TM ramp": tm_ramp,
            "X normal": x_n, "X flat": x_f, "X ramp": x_r,
            "flat change": (x_f / x_n - 1) * 100, "ramp share": x_r / x_n * 100}


@case("TC-INC-09")
def _():
    emn, n = [250, 450], 480
    tm = sum(P["theta"] * n for _ in emn)
    return {"TM": tm, "X": excess(sum(emn), tm),
            "daily sum": sum(excess(e, P["theta"] * n) for e in emn)}


@case("TC-INC-10")
def _():
    a, N, g, d = month_A()
    today = (2026, 11, 10)
    assert parameter_change((2026, 12, 1), today)
    assert not parameter_change((2026, 11, 1), today)       # in force: locked
    assert not parameter_change((2026, 11, 15), today)      # not the first day of a month
    assert not parameter_change((2026, 12, 15), today)
    assert not parameter_change((2026, 12, 1), (2026, 12, 1))
    x_nov = excess(g - d, 0.70 * N)
    tm_dec = 0.72 * N
    return {"X Nov": x_nov, "TM Dec": tm_dec, "X Dec": excess(g - d, tm_dec)}


# ---- 7. Runs and ramps -----------------------------------------------------------------
def bar(curve, day=1, p=P):
    """The bar of a full day on one operation, in percent."""
    return theta_day([(1.0, r_of(curve, day, p))], p) * 100


@case("TC-CO-01")
def _():
    # Collar attach: R2 requested, waiting, then approved. Placket attach: R1 requested, refused.
    return {"waiting": bar(None), "collar day 1": bar("R2", 1), "collar day 3": bar("R2", 3),
            "placket refused": bar(None)}


@case("TC-CO-02")
def _():
    # Mon, Tue: style S; Wed, Thu: another style; Fri: S again -> 2 production days without S.
    assert 2 <= P["run_break_days"] < 3
    shoulder = ["Mon", "Tue", "Fri"]            # production days of each operation in the run
    hem = ["Tue", "Fri"]                        # its first bundle arrives on Tuesday
    out = {"shoulder Fri": bar("R2", shoulder.index("Fri") + 1),
           "hem Tue": bar("R2", hem.index("Tue") + 1), "hem Fri": bar("R2", hem.index("Fri") + 1)}
    # Variants: a 3-day break ends the run. The new run is a repeat, so no ramp can be requested.
    assert run_label(5) == run_label(4) == "repeat"
    assert not ramp_requestable(5) and not ramp_requestable(4)
    out["new run"] = bar(None)
    return out


@case("TC-CO-04")
def _():
    assert [ramp_requestable(d) for d in (60, 90, 91, 400, None)] == [False, False, True, True, True]
    assert [run_label(d) for d in (60, 90, 91, 365, 366, None)] == [
        "repeat", "repeat", "return", "return", "new", "new"]
    return {"no request": bar(None)}


@case("TC-CO-05")
def _():
    # Collar attach: day 1 Fri 30 October, so Mon 2 November is its day 3, on October's curve.
    # Bottom hem: day 1 Mon 2 November, on the curve dated 1 November.
    november = dict(P, ramp=dict(P["ramp"], R2=[0.60, 0.80]))
    return {"collar 2 Nov": bar("R2", 3), "hem 2 Nov": bar("R2", 1, november)}


@case("TC-CO-06")
def _():
    # IE start date Fri 1 January 2027 (day 0): 20 January is day 19, 15 April is day 104.
    assert run_label(None, days_after_start=19) == "start"
    assert run_label(None, days_after_start=104) == "new"
    assert ramp_requestable(None)
    return {"not requested": bar(None), "approved": bar("R2", 1)}


@case("TC-CO-07")
def _():
    # R3 on collar attach of S on Line 1: Fri 30 Oct is its day 1, Sat 31 Oct day 2; October closed.
    # A collar credit dated 31 Oct arrives on 3 Nov and is booked on Sun 1 Nov: it counts at day 2's r
    # and adds no production day, so Mon 2 Nov is day 3.
    return {"late credit": bar("R3", 2), "2 Nov": bar("R3", 3), "no ramp": bar(None)}


@case("TC-CO-08")
def _():
    garment = sum(op[4] for op in PS01.values())
    line = 30 * DAY
    two = theta_day([(0.5, r_of("R2", 1)), (0.5, r_of("R2", 2))])
    return {"placket": ramp_minutes("R2", PS01[1][4] / garment, line),
            "collar": ramp_minutes("R2", PS01[3][4] / garment, line),
            "every operation": ramp_minutes("R2", 1.0, line),
            "one worker": (P["theta"] - theta_day([(1.0, r_of("R2", 1))])) * DAY,
            "two ramps bar": two * 100, "two ramps allowance": (P["theta"] - two) * DAY}


# ---- 8. Payroll feed ------------------------------------------------------------------
@case("TC-PAY-01")
def _():
    a, N, g, d = month_A()
    tm = P["theta"] * N
    return {"A": a, "NAM": N, "EM_g": g, "DD": d, "EM_n": g - d, "TM": tm,
            "X": excess(g - d, tm), "M1": (g - d) / N * 100, "M3": g / a * 100}


EXPECTED = {
    "TC-CAP-01": {"credit": "24.0", "credits 3": "72.0", "b101": "25", "b102 no finish": "43",
                  "b102 finish": "23", "gap": "20"},
    "TC-CAP-07": {"group std": "34.0", "sleeve hem": "20.1", "bottom hem": "17.9"},
    "TC-CAP-08": {"elapsed": "885", "cap": "72.0", "counted": "72.0", "across lunch": "20"},
    "TC-TA-01": {"OS": "45", "NAM": "435"},
    "TC-TA-02": {"NAM": "0"},
    "TC-TA-03": {"NAM waiting": "480", "NAM approved": "440", "NAM with own": "420"},
    "TC-TA-04": {"NAM": "0", "above paid": "60"},
    "TC-TA-08": {"NAM capped": "360", "NAM with breakdown": "300"},
    "TC-TA-05": {"A": "540", "provisional A": "480"},
    "TC-TA-06": {"idle": "45", "M8": "9.4%", "idle no finish": "0"},
    "TC-EM-01": {"EM_g": "336.0", "DD": "3.6", "EM_n": "332.4"},
    "TC-EM-03": {"first": "15", "DD": "18.0", "DD corrected": "24.0", "line first": "3"},
    "TC-EM-05": {"DD": "8.5"},
    "TC-EM-06": {"A DD": "3.6", "B repair credit": "3.6", "own repair net": "0.0"},
    "TC-EM-07": {"before": "140.0", "after": "155.0", "late": "140.0"},
    "TC-EM-11": {"waiting": "140.0", "approved": "155.0", "no SAM": "0", "new approved": "45.0"},
    "TC-EM-10": {"waiting DD": "0", "DD": "3.6", "DD corrected": "2.4"},
    "TC-MET-01": {"M1": "76.4%", "M3": "70.0%", "gross": "77.2%", "M5": "9.4%", "M6": "86.2%",
                  "M7": "89.7%", "M8": "9.4%", "identity": "70.0%"},
    "TC-MET-02": {"M6": "77.2%", "M7": "100.0%", "M8": "0.0%", "M1": "76.4%"},
    "TC-MET-03": {"A": "38,640", "OS": "950", "NAM": "37,690", "EM_g": "27,740", "DD": "110",
                  "EM_n": "27,630", "M4": "73.6%", "M1 pooled": "73.3%", "M3": "71.8%", "M5": "2.46%",
                  "identity": "71.8%"},
    "TC-SK-01": {"share hem": "64.15%", "share slv": "35.85%", "NAM hem": "7,813.6", "NAM slv": "4,366.4",
                 "Eff hem": "80.6%", "Eff slv": "59.6%", "DR slv": "2.11%", "weighted": "73.1%"},
    "TC-SK-02": {"NAM scans 300": "435", "NAM scans 435": "435"},
    "TC-SK-03": {"collar as worked": "217.5", "eff collar as worked": "82.8%", "eff hem as worked": "69.0%",
                 "collar hidden": "145.0", "eff collar hidden": "124.1%", "hem hidden": "290.0",
                 "eff hem hidden": "51.7%", "total": "435"},
    "TC-SK-04": {"share": "60.0%", "NAM collar": "7,200", "Eff": "62.5%"},
    "TC-SK-05": {"NAM collar": "320", "NAM hem": "160"},
    "TC-SK-07": {"volume": "500"},
    "TC-INC-01": {"NAM": "12,030", "EM_g": "9,000", "DD": "40", "EM_n": "8,960", "M1": "74.5%", "M3": "72.1%",
                  "TM": "8,421", "X": "539"},
    "TC-INC-02": {"A": "13,680", "NAM": "13,280", "EM_g": "10,500", "DD": "36", "EM_n": "10,464",
                  "M1": "78.8%", "TM": "9,296", "X": "1,168"},
    "TC-INC-03": {"NAM": "12,180", "EM_g": "8,960", "DD": "56", "EM_n": "8,904", "TM": "8,526", "X": "378",
                  "M1": "73.1%"},
    "TC-INC-04": {"NAM": "12,230", "EM_g": "8,280", "EM_n": "8,262", "TM": "8,561", "short": "299", "X": "0"},
    "TC-INC-07": {"d1": "35.0%", "d2": "48.1%", "d3": "61.3%", "d4": "70.0%", "other operation": "70.0%",
                  "half": "52.5%", "R3 raw": "28.0%", "R3": "30.0%", "mixed": "58.1%"},
    "TC-INC-08": {"EM_n normal": "9,551.1", "EM_n new styles": "8,881.5", "TM flat": "8,463.0",
                  "TM ramp": "7,852.7", "X normal": "1,088.1", "X flat": "418.5", "X ramp": "1,028.8",
                  "flat change": "-61.5%", "ramp share": "94.6%"},
    "TC-INC-09": {"TM": "672", "X": "28", "daily sum": "114"},
    "TC-INC-10": {"X Nov": "1,168", "TM Dec": "9,561.6", "X Dec": "902.4"},
    "TC-CO-01": {"waiting": "70.0%", "collar day 1": "35.0%", "collar day 3": "61.3%", "placket refused": "70.0%"},
    "TC-CO-02": {"shoulder Fri": "61.3%", "hem Tue": "35.0%", "hem Fri": "48.1%", "new run": "70.0%"},
    "TC-CO-04": {"no request": "70.0%"},
    "TC-CO-05": {"collar 2 Nov": "61.3%", "hem 2 Nov": "42.0%"},
    "TC-CO-06": {"not requested": "70.0%", "approved": "35.0%"},
    "TC-CO-07": {"late credit": "38.5%", "2 Nov": "49.0%", "no ramp": "70.0%"},
    "TC-CO-08": {"placket": "1,512", "collar": "1,701", "every operation": "9,450", "one worker": "168.0",
                 "two ramps bar": "41.6%", "two ramps allowance": "136.5"},
    "TC-PAY-01": {"A": "13,680", "NAM": "13,280", "EM_g": "10,500", "DD": "36", "EM_n": "10,464",
                  "TM": "9,296.00", "X": "1,168.00", "M1": "78.8%", "M3": "76.8%"},
}


# --------------------------------------------------------------------------------------
# Runner
# --------------------------------------------------------------------------------------
def parse(display):
    s = display.replace(",", "").replace("%", "").strip()
    dec = len(s.split(".")[1]) if "." in s else 0
    return float(s), 0.5 * 10 ** (-dec) + 1e-6


def run():
    fails = 0
    for cid, fn in CASES.items():
        try:
            got = fn()
        except AssertionError as e:
            print(f"FAIL {cid}: assertion {e}")
            fails += 1
            continue
        exp = EXPECTED.get(cid, {})
        bad = []
        for k, disp in exp.items():
            if k not in got:
                bad.append(f"{k}: not computed")
                continue
            v, tol = parse(disp)
            if abs(got[k] - v) > tol:
                bad.append(f"{k}: expected {disp}, computed {got[k]:.4f}")
        extra = [k for k in got if k not in exp]
        if extra:
            bad.append(f"no expected value for {extra}")
        if bad:
            fails += 1
            print(f"FAIL {cid}: " + "; ".join(bad))
        else:
            print(f"pass {cid}" + ("" if exp else " (rule checks only)"))
    return fails


def check_doc(path):
    text = open(path, encoding="utf-8").read()
    parts = re.split(r"^### (TC-[A-Z]+-\d+)", text, flags=re.M)
    sections = {parts[i]: parts[i + 1] for i in range(1, len(parts), 2)}
    fails = 0
    for cid in CASES:
        if cid not in sections:
            print(f"DOC  {cid}: section missing")
            fails += 1
    for cid, exp in EXPECTED.items():
        sec = sections.get(cid, "")
        missing = [d for d in exp.values() if d not in sec]
        if missing:
            fails += 1
            print(f"DOC  {cid}: values not shown in the document: {missing}")
    return fails


if __name__ == "__main__":
    f = run()
    if "--doc" in sys.argv:
        f += check_doc(sys.argv[sys.argv.index("--doc") + 1])
    print(f"\n{len(CASES)} calculated cases, {f} failure(s)")
    sys.exit(1 if f else 0)

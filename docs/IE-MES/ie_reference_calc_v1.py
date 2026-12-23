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
    "k_learn": 1.20, "leeway_cap": 2400.0,       # §10.1
    "eff_min": 0.80, "dr_max": 0.015,            # §9.4
    "min_volume": 600.0, "window_days": 60,      # §9.3
    "inactive_days": 365,                        # §9.7
    "grades": [("G4", 6, 2), ("G3", 4, 1), ("G2", 2, 0)],   # §9.5: (grade, families, of which Grade A)
    "ramp": {                                    # §8.3: r(d) per run day; r = 1 after the list
        "R0": [],
        "R1": [0.75, 0.90],
        "R2": [0.500, 0.6875, 0.875],
        "R3": [0.40, 0.55, 0.70, 0.85, 0.95],
    },
    "default_class": "R1",                       # §8.2
    "run_break_days": 2, "repeat_days": 90,      # §8.1, §8.2 (the repeat window is also the start window)
    "return_days": 365,                          # §8.2 (DEC-13 amended 2026-12-15)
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
    8: ("Buttonhole & button sew", "Buttonholing", "C", False, 1.70),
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


def grade(families, p=P):
    """§9.5, the profile's grade. families: list of (proven, grade, skill_evaluated)."""
    q = [g for ok, g, se in families if ok and se]
    n, a = len(q), sum(1 for g in q if g == "A")
    for name, nmin, amin in p["grades"]:
        if n >= nmin and a >= amin:
            return name
    return "G1"


def leeway(em_this, em_before, p=P):
    """§10.1, for one family not yet proven by the period's first day."""
    return (p["k_learn"] - 1) * min(em_this, max(0.0, p["leeway_cap"] - em_before))


def r_of(cls, day, p=P):
    curve = p["ramp"][cls]
    return curve[day - 1] if day <= len(curve) else 1.0


def theta_day(shares, p=P):
    """§8.4. shares: list of (s_k, r_k) for ramping runs that day."""
    s = sum(x for x, _ in shares)
    raw = p["theta"] * (sum(x * r for x, r in shares) + (1 - s))
    return max(p["theta_floor"], raw)


def excess(im, tm):
    return max(0.0, im - tm)


LOWER = {"R3": "R2", "R2": "R1", "R1": "R0", "R0": "R0"}


def run_class(style_class, earlier_run_ends=(), days_after_start=None, p=P):
    """§8.2 (DEC-13 amended 2026-12-15): difficulty lowered by familiarity.

    style_class       the style's class R1-R3, or None for the default class
    earlier_run_ends  for each earlier run of the style on this line, the days from its
                      last production day to the new run's first day
    days_after_start  days from the company's IE start date to the run's first day;
                      the first repeat_days days (0 to repeat_days - 1) have no ramp
    """
    if days_after_start is not None and days_after_start < p["repeat_days"]:
        return "R0"
    if earlier_run_ends and min(earlier_run_ends) <= p["repeat_days"]:
        return "R0"
    cls = style_class or p["default_class"]
    for _ in [d for d in earlier_run_ends if d <= p["return_days"]]:
        cls = LOWER[cls]
    return cls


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
    hem = family_result(0.75, 0.010, 2000, 2200, "proven")
    assert hem == "below"
    profile = grade([(True, "C", True), (hem == "proven", "C", True)])  # Seam join, Hemming
    assert profile == "G1" and grade_proposal(profile, "G2") == "downgrade"
    hem = family_result(0.82, 0.010, 2000, 2200, hem)
    assert grade_proposal(grade([(True, "C", True), (hem == "proven", "C", True)]), "G2") is None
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
    C = [(True, "A", True), (True, "A", True), (True, "B", True),
         (True, "B", True), (True, "B", True), (True, "C", True),   # Placket, Collar, Sleeve, Pocket, Cuff, Hemming
         (True, "C", False)]                                         # Buttonholing, not skill-evaluated
    C5 = C[:5] + [C[6]]
    four_one_a = [(True, "A", True), (True, "B", True), (True, "B", True), (True, "C", True)]
    nse = [(True, "C", False), (True, "C", True)]
    got = [grade(A), grade(B), grade(C), grade(C5), grade(four_one_a), grade(nse)]
    assert got == ["G2", "G1", "G4", "G3", "G3", "G1"], got
    return {}


# ---- 6. Bonus -------------------------------------------------------------------------
@case("TC-INC-01")
def _():
    N = nam(DAYS * DAY, [300, 150])
    g = em(9000, 0.80) + em(1500, 1.20)
    d = dd(50, 0.80)
    lw = leeway(em(1500, 1.20), 0)
    im = g - d + lw
    tm = P["theta"] * N
    return {"NAM": N, "EM_g": g, "DD": d, "EM_n": g - d, "LW": lw, "IM": im,
            "M1": (g - d) / N * 100, "M2": im / N * 100, "M3": g / (DAYS * DAY) * 100,
            "TM": tm, "X": excess(im, tm)}


def month_A():
    a = DAYS * DAY + 1200
    N = nam(a, [150, 250])
    g = em(7800, 1.20) + em(950, 1.20)
    d = dd(30, 1.20)
    return a, N, g, d


@case("TC-INC-02")
def _():
    a, N, g, d = month_A()
    im = g - d
    tm = P["theta"] * N
    return {"A": a, "NAM": N, "EM_g": g, "DD": d, "EM_n": g - d, "M1": (g - d) / N * 100,
            "IM": im, "TM": tm, "X": excess(im, tm)}


@case("TC-INC-03")
def _():
    N = nam(DAYS * DAY, [200, 100])
    g = em(7000, 0.90) + em(1900, 1.40)
    d = dd(40, 1.40)
    lw = leeway(em(1900, 1.40), 0)
    im = g - d + lw
    tm = P["theta"] * N
    return {"NAM": N, "EM_g": g, "LW": lw, "IM": im, "TM": tm, "X": excess(im, tm),
            "X without leeway": excess(g - d, tm), "M1": (g - d) / N * 100, "M2": im / N * 100}


@case("TC-INC-04")
def _():
    N = nam(DAYS * DAY, [150, 100])
    g = em(1500, 1.80) + em(1600, 1.60) + em(1200, 1.70) + em(700, 1.40)
    d = dd(10, 1.80)
    im = g - d
    tm = P["theta"] * N
    return {"NAM": N, "EM_g": g, "IM": im, "TM": tm, "short": tm - im, "X": excess(im, tm)}


@case("TC-INC-05")
def _():
    return {"leeway": leeway(1500, 2000), "family IM": 1500 + leeway(1500, 2000),
            "after cap": leeway(1500, 2400)}


@case("TC-INC-06")
def _():
    th = P["theta"]
    bar1 = theta_day([(1.0, r_of("R2", 1))])
    learner_normal = th / P["k_learn"]
    learner_day1 = bar1 / P["k_learn"]
    return {"normal margin": (0.80 - th) * 100, "learner normal": learner_normal * 100,
            "learner normal IM": learner_normal * P["k_learn"] * 100, "bar day1": bar1 * 100,
            "day1 margin": (0.40 - bar1) * 100, "learner day1": learner_day1 * 100,
            "learner day1 IM": learner_day1 * P["k_learn"] * 100}


@case("TC-INC-07")
def _():
    return {"d1": theta_day([(1, r_of("R2", 1))]) * 100, "d2": theta_day([(1, r_of("R2", 2))]) * 100,
            "d3": theta_day([(1, r_of("R2", 3))]) * 100, "d4": theta_day([(1, r_of("R2", 4))]) * 100,
            "half": theta_day([(0.5, r_of("R2", 1))]) * 100,
            "R3 raw": P["theta"] * r_of("R3", 1) * 100, "R3": theta_day([(1, r_of("R3", 1))]) * 100,
            "mixed": theta_day([(0.3, r_of("R2", 1)), (0.2, r_of("R1", 2))]) * 100}


@case("TC-INC-08")
def _():
    n = 465
    ramp_eff = [0.40, 0.55, 0.70]
    im_normal = DAYS * n * 0.79
    im_co = (DAYS - 6) * n * 0.79 + 2 * sum(n * e for e in ramp_eff)
    tm_flat = DAYS * P["theta"] * n
    tm_ramp = (DAYS - 6) * P["theta"] * n + 2 * sum(theta_day([(1, r_of("R2", d))]) * n for d in (1, 2, 3))
    x_n, x_f, x_r = excess(im_normal, tm_flat), excess(im_co, tm_flat), excess(im_co, tm_ramp)
    return {"IM normal": im_normal, "IM changeovers": im_co, "TM flat": tm_flat, "TM ramp": tm_ramp,
            "X normal": x_n, "X flat": x_f, "X ramp": x_r,
            "flat change": (x_f / x_n - 1) * 100, "ramp share": x_r / x_n * 100}


@case("TC-INC-09")
def _():
    ims, n = [250, 450], 480
    tm = sum(P["theta"] * n for _ in ims)
    return {"TM": tm, "X": excess(sum(ims), tm),
            "daily sum": sum(excess(i, P["theta"] * n) for i in ims)}


@case("TC-INC-10")
def _():
    a, N, g, d = month_A()
    x_nov = excess(g - d, 0.70 * N)
    tm_dec = 0.72 * N
    return {"X Nov": x_nov, "TM Dec": tm_dec, "X Dec": excess(g - d, tm_dec)}


# ---- 7. Ramp-up -----------------------------------------------------------------------
@case("TC-CO-01")
def _():
    def bar(cls):
        return theta_day([(1, r_of(cls, 1))]) * 100
    # style S, class R2: the line's earlier runs given as days since their last production day
    s = {"first": run_class("R2", []), "after 60": run_class("R2", [60]),
         "after 120": run_class("R2", [120]), "after year": run_class("R2", [400]),
         "unset": run_class(None, [])}
    assert tuple(s.values()) == ("R2", "R0", "R1", "R2", "R1")
    # style H, class R3
    h = {"H first": run_class("R3", []), "H one": run_class("R3", [182]),
         "H two": run_class("R3", [120, 240]), "H three": run_class("R3", [120, 240, 330]),
         "H year": run_class("R3", [400, 520])}
    assert tuple(h.values()) == ("R3", "R2", "R1", "R0", "R3")
    out = {f"bar {k}": bar(c) for k, c in s.items()}
    out.update({f"bar {k}": bar(c) for k, c in h.items()})
    return out


@case("TC-CO-02")
def _():
    # Mon, Tue: style S (days 1, 2); Wed, Thu: another style; Fri: S again -> 2 production days
    # without S, so the run continues and Friday is ramp day 3.
    gap = 2
    day = 3 if gap <= P["run_break_days"] else 1
    cls_new = run_class("R2", [5])   # variant: a 3-day break ends the run; S ran 5 days ago -> R0
    # Variant, another style's late credit: S Mon, Tue; T Wed, Thu; no production Fri; S Sat.
    # Sat continues the run (2 production days without S) until a T credit dated Fri arrives:
    # then 3 production days without S, so Sat starts a new run; S's last day was 4 days before.
    gap_before, gap_after = 2, 3
    assert gap_before <= P["run_break_days"] < gap_after
    sat_before = theta_day([(1, r_of("R2", 3))]) * 100
    sat_after = theta_day([(1, r_of(run_class("R2", [4]), 1))]) * 100
    return {"day3 bar": theta_day([(1, r_of("R2", day))]) * 100,
            "new run bar": theta_day([(1, r_of(cls_new, 1))]) * 100,
            "sat before": sat_before, "sat after": sat_after}


@case("TC-CO-06")
def _():
    # IE start date Fri 1 January 2027 (day 0)
    start_run = run_class("R2", [], days_after_start=19)        # S starts on Line 1 on 20 January
    later_run = run_class("R2", [], days_after_start=104)       # S starts on Line 2 on 15 April
    assert (start_run, later_run) == ("R0", "R2")
    return {"start bar": theta_day([(1, r_of(start_run, 1))]) * 100,
            "override bar": theta_day([(1, r_of("R2", 1))]) * 100,
            "later bar": theta_day([(1, r_of(later_run, 1))]) * 100}


@case("TC-CO-07")
def _():
    # R3 run of S on Line 1: Fri 30 Oct day 1, Sat 31 Oct day 2; October closed.
    # A credit dated 31 Oct arrives on 3 Nov and is booked on Sun 1 Nov: it counts at day 2's r
    # and adds no production day, so Mon 2 Nov is day 3.
    late_day = theta_day([(1, r_of("R3", 2))]) * 100
    next_day = theta_day([(1, r_of("R3", 3))]) * 100
    no_run = theta_day([(1, 1.0)]) * 100       # a late credit whose date was not a run day
    return {"late credit bar": late_day, "2 Nov bar": next_day, "no run bar": no_run}


# ---- 8. Payroll feed ------------------------------------------------------------------
@case("TC-PAY-01")
def _():
    a, N, g, d = month_A()
    im = g - d
    tm = P["theta"] * N
    return {"A": a, "NAM": N, "EM_g": g, "DD": d, "EM_n": g - d, "IM": im, "TM": tm,
            "X": excess(im, tm), "M1": (g - d) / N * 100, "M2": im / N * 100}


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
    "TC-INC-01": {"NAM": "12,030", "EM_g": "9,000", "DD": "40", "EM_n": "8,960", "LW": "360", "IM": "9,320",
                  "M1": "74.5%", "M2": "77.5%", "M3": "72.1%", "TM": "8,421", "X": "899"},
    "TC-INC-02": {"A": "13,680", "NAM": "13,280", "EM_g": "10,500", "DD": "36", "EM_n": "10,464",
                  "M1": "78.8%", "IM": "10,464", "TM": "9,296", "X": "1,168"},
    "TC-INC-03": {"NAM": "12,180", "EM_g": "8,960", "LW": "480", "IM": "9,384", "TM": "8,526", "X": "858",
                  "X without leeway": "378", "M1": "73.1%", "M2": "77.0%"},
    "TC-INC-04": {"NAM": "12,230", "EM_g": "8,280", "IM": "8,262", "TM": "8,561", "short": "299", "X": "0"},
    "TC-INC-05": {"leeway": "80.0", "family IM": "1,580.0", "after cap": "0"},
    "TC-INC-06": {"normal margin": "10.0", "learner normal": "58.3%", "learner normal IM": "70.0%",
                  "bar day1": "35.0%", "day1 margin": "5.0", "learner day1": "29.2%",
                  "learner day1 IM": "35.0%"},
    "TC-INC-07": {"d1": "35.0%", "d2": "48.1%", "d3": "61.3%", "d4": "70.0%", "half": "52.5%",
                  "R3 raw": "28.0%", "R3": "30.0%", "mixed": "58.1%"},
    "TC-INC-08": {"IM normal": "9,551.1", "IM changeovers": "8,881.5", "TM flat": "8,463.0",
                  "TM ramp": "7,852.7", "X normal": "1,088.1", "X flat": "418.5", "X ramp": "1,028.8",
                  "flat change": "-61.5%", "ramp share": "94.6%"},
    "TC-INC-09": {"TM": "672", "X": "28", "daily sum": "114"},
    "TC-INC-10": {"X Nov": "1,168", "TM Dec": "9,561.6", "X Dec": "902.4"},
    "TC-CO-01": {"bar first": "35.0%", "bar after 60": "70.0%", "bar after 120": "52.5%",
                 "bar after year": "35.0%", "bar unset": "52.5%", "bar H first": "30.0%",
                 "bar H one": "35.0%", "bar H two": "52.5%", "bar H three": "70.0%",
                 "bar H year": "30.0%"},
    "TC-CO-02": {"day3 bar": "61.3%", "new run bar": "70.0%", "sat before": "61.3%", "sat after": "70.0%"},
    "TC-CO-06": {"start bar": "70.0%", "override bar": "35.0%", "later bar": "35.0%"},
    "TC-CO-07": {"late credit bar": "38.5%", "2 Nov bar": "49.0%", "no run bar": "70.0%"},
    "TC-PAY-01": {"A": "13,680", "NAM": "13,280", "EM_g": "10,500", "DD": "36", "EM_n": "10,464",
                  "IM": "10,464", "TM": "9,296.00", "X": "1,168.00", "M1": "78.8%", "M2": "78.8%"},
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

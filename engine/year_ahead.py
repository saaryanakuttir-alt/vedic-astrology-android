"""year_ahead.py - which life areas are in focus in each month of a year, and how much support they have.

Offline rule layer over things the app already computes. The method follows standard Parashari timing as taught in
P.V.R. Narasimha Rao, "Vedic Astrology: An Integrated Approach" (sections 13.4, 16.5, 25.2-25.5), restated here:
  * a dasa / antardasa lord brings up the matters of the houses it rules or occupies, in the Rasi chart and in the
    divisional chart of that subject (D-10 career, D-4 home, D-24 study, D-9 marriage);
  * a slow planet transiting or aspecting a house (or the sign holding its lord) activates that house;
  * whether it goes easily is read from the transit's house from the natal Moon (Gochara with Vedha) and from the
    Sarvashtakavarga points of the sign transited (over 30 helpful, under 25 weak).
The point values and the cut-offs below are this app's own choice, not classical. Health, lifespan, children and
gambling are deliberately not covered.
"""
import datetime as _dt

import transits
from i18n import tbl, tr, tx
from panchanga import SIGNS
from astrology_tables import SIGN_LORD

# key, title, Rasi houses, (divisional chart, house) or None
THEMES = (
    ("career", "Career and work", (10,), ("D10", 10)),
    ("money", "Money and gains", (2, 11), None),
    ("home", "Home and property", (4,), ("D4", 4)),
    ("study", "Study and skills", (4, 5), ("D24", 4)),
    ("partner", "Marriage and partnership", (7,), ("D9", 7)),
)
_ASPECTS = {"Jupiter": (5, 7, 9), "Saturn": (3, 7, 10)}

LEVELS = tbl({2: "Main focus", 1: "Some focus", 0: "Quiet"})
TONES = tbl({1: "Well supported", 0: "Mixed", -1: "Needs effort"})


def _house(sign, asc):
    return (SIGNS.index(sign) - SIGNS.index(asc)) % 12 + 1


def _sign_of_house(asc, house):
    return SIGNS[(SIGNS.index(asc) + house - 1) % 12]


def _sign(chart, body, varga):
    rec = chart["ascendant"] if body == "ASC" else chart["planets"][body]
    return rec["sign"] if varga == "D1" else rec["vargas"][varga]


def _links(chart, lord, houses, varga):
    """Plain reasons why `lord` is connected with `houses` of chart `varga` (empty list if it is not)."""
    asc = _sign(chart, "ASC", varga)
    out = []
    for h in houses:
        if SIGN_LORD[_sign_of_house(asc, h)] == lord:
            out.append(tr("rules house {0} of {1}", h, varga))
        if _house(_sign(chart, lord, varga), asc) == h:
            out.append(tr("sits in house {0} of {1}", h, varga))
    return out


def _touches(chart, planet, sign, houses):
    """True when `planet`, transiting `sign`, occupies or aspects one of `houses` or the sign holding its lord."""
    asc = chart["ascendant"]["sign"]
    reached = {SIGNS[(SIGNS.index(sign) + n - 1) % 12] for n in (1,) + _ASPECTS[planet]}
    for h in houses:
        target = _sign_of_house(asc, h)
        if target in reached or _sign(chart, SIGN_LORD[target], "D1") in reached:
            return True
    return False


def month_reading(chart, when):
    """{theme key: {"level": 0..2, "tone": -1..1, "why": [str]}} for the moment `when` (naive UTC)."""
    running = transits._running_dasha(chart, when)
    now = transits.gochara_now(chart, when)
    sav = chart["ashtakavarga"]["sarvashtakavarga"]
    out = {}
    for key, _title, houses, varga in THEMES:
        activity, support, why = 0, 0, []
        lords = []
        if running:
            lords = [(running["antardasha"], 2, tx("sub-period")), (running["mahadasha"], 1, tx("main period"))]
        for lord, weight, kind in lords:
            reasons = _links(chart, lord, houses, "D1")
            if varga:
                reasons += _links(chart, lord, (varga[1],), varga[0])
            if reasons:
                activity += weight
                why.append(tr("{0} lord {1} {2}", kind, tx(lord), "; ".join(reasons)))
        touching = [p for p in _ASPECTS if _touches(chart, p, now[p]["sign"], houses)]
        for p in touching:
            activity += 1
            why.append(tr("{0} in {1} is activating this area", tx(p), tx(now[p]["sign"])))
        # Support: judged on the planets that are actually bringing the theme up.
        movers = list(dict.fromkeys(touching + ([running["antardasha"]] if running else [])))
        for p in movers:
            good = now[p]["effective"] in ("good", "eased")
            support += 1 if good else -1
            points = sav[now[p]["sign"]]
            support += 1 if points > 30 else -1 if points < 25 else 0
            why.append(tr("{0} transit from your Moon: {1}; Ashtakvarga points there: {2}", tx(p),
                          tx("helpful") if good else tx("effortful"), points))
        level = 2 if activity >= 4 else 1 if activity >= 2 else 0
        tone = 1 if support >= 2 else -1 if support <= -2 else 0
        out[key] = {"level": level, "tone": tone, "why": why}
    return out


def year_ahead(chart, year):
    """[{"key", "title", "windows": [{"start", "end", "level", "tone", "why"}], "best": window or None}].
    Each month is read on its 15th; neighbouring months with the same level and tone are joined."""
    months = [month_reading(chart, _dt.datetime(year, m, 15, 12)) for m in range(1, 13)]
    result = []
    for key, title, _h, _v in THEMES:
        windows = []
        for m, reading in enumerate(months, 1):
            r = reading[key]
            if windows and (windows[-1]["level"], windows[-1]["tone"]) == (r["level"], r["tone"]):
                windows[-1]["end"] = m
            else:
                windows.append({"start": m, "end": m, **r})
        good = [w for w in windows if w["level"] and w["tone"] >= 0]
        best = max(good, key=lambda w: (w["level"], w["tone"], w["end"] - w["start"])) if good else None
        result.append({"key": key, "title": tx(title), "windows": windows, "best": best})
    return result

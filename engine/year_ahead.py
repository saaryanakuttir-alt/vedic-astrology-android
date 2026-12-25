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

import dasha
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
    ("travel", "Travel and relocation", (9, 12), None),
)

# What each area typically looks like in daily life, by how much support it has (house matters: textbook section 7.2).
# Possibilities to watch for, never promises.
SIGNS_OF = {
    "career": {1: "a bigger role or new responsibility, an interview or review going your way, recognition from seniors",
               0: "changes in duties or team, more work before the reward shows, decisions that take longer",
               -1: "heavier workload, delayed approvals or promotion talk, friction with a manager"},
    "money": {1: "a raise or extra income, a pending payment arriving, a good moment to save or clear a bill",
              0: "money coming in and going out together, a sizeable purchase, terms to re-check",
              -1: "unplanned expenses, late payments, a good time to avoid loans and risky bets"},
    "home": {1: "a move, renovation, buying a vehicle or property paperwork going through, a family gathering",
             0: "repairs, discussions about where to live, paperwork that needs a second round",
             -1: "repair costs, delays with a landlord or property papers, tension at home"},
    "study": {1: "finishing a course or exam well, a certificate, picking up a new skill quickly",
              0: "study alongside other duties, progress that depends on a fixed routine",
              -1: "postponed exams or courses, trouble concentrating, needing to revise again"},
    "partner": {1: "a meaningful meeting or commitment, a joint plan, a business partner coming on board",
                0: "serious talks about shared plans, give and take on both sides",
                -1: "misunderstandings, time apart, a partnership that needs clearer terms"},
    "travel": {1: "a long or foreign trip, a relocation or posting, help from a teacher or mentor",
               0: "travel plans that shift, visa or booking follow-ups",
               -1: "delayed or costly travel, postponed relocation"},
}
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


def key_dates(chart, year, houses, varga, months):
    """Shorter date ranges in `year` when the third-level period (pratyantardasha) lord is also linked to the area,
    inside months where the area is already in focus. At most three (start, end) pairs: the most strongly linked
    periods first, shorter ones preferred, returned in date order."""
    first, last = _dt.datetime(year, 1, 1), _dt.datetime(year, 12, 31, 23, 59)
    found = []
    for maha in chart["dasha"]["timeline"]:
        for antar in maha["antardashas"]:
            a = {"lord": antar["lord"], "start": transits._naive_utc(transits._asdt(antar["start"])),
                 "end": transits._naive_utc(transits._asdt(antar["end"]))}
            if a["end"] <= first or a["start"] > last:
                continue
            for p in dasha.compute_pratyantardashas(a):
                links = _links(chart, p["lord"], houses, "D1")
                if varga:
                    links += _links(chart, p["lord"], (varga[1],), varga[0])
                if not links:
                    continue
                day, end, parts = max(p["start"], first), min(p["end"], last), []
                while day <= end:        # keep only the part that falls in months where the area is in focus
                    next_month = _dt.datetime(day.year + day.month // 12, day.month % 12 + 1, 1)
                    if months[day.month - 1]:
                        stop = min(end, next_month - _dt.timedelta(minutes=1))
                        if parts and day - parts[-1][1] <= _dt.timedelta(days=1):
                            parts[-1][1] = stop
                        else:
                            parts.append([day, stop])
                    day = next_month
                found.extend((len(links), s, e) for s, e in parts if e - s >= _dt.timedelta(days=5))
    best = sorted(found, key=lambda f: (-f[0], f[2] - f[1]))[:3]
    spans = []
    for start, end in sorted((s.date(), e.date()) for _n, s, e in best):
        if spans and start - spans[-1][1] <= _dt.timedelta(days=1):      # back-to-back periods read as one range
            spans[-1] = (spans[-1][0], max(spans[-1][1], end))
        else:
            spans.append((start, end))
    return spans


def year_ahead(chart, year):
    """[{"key", "title", "windows": [{"start", "end", "level", "tone", "why", "expect"}], "best", "dates"}].
    Each month is read on its 15th; neighbouring months with the same level and tone are joined."""
    months = [month_reading(chart, _dt.datetime(year, m, 15, 12)) for m in range(1, 13)]
    result = []
    for key, title, houses, varga in THEMES:
        windows = []
        for m, reading in enumerate(months, 1):
            r = reading[key]
            if windows and (windows[-1]["level"], windows[-1]["tone"]) == (r["level"], r["tone"]):
                windows[-1]["end"] = m
            else:
                windows.append({"start": m, "end": m, **r})
        for w in windows:
            w["expect"] = tx(SIGNS_OF[key][w["tone"]]) if w["level"] else ""
        dates = key_dates(chart, year, houses, varga, [months[i][key]["level"] > 0 for i in range(12)])
        good = [w for w in windows if w["level"] and w["tone"] >= 0]
        best = max(good, key=lambda w: (w["level"], w["tone"], w["end"] - w["start"])) if good else None
        result.append({"key": key, "title": tx(title), "windows": windows, "best": best, "dates": dates})
    return result

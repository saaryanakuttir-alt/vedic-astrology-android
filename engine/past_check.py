"""past_check.py - how well did the life-event method match dates that already happened?

The user gives the dates; each is scored with the same rules as engine/life_events.py. To keep the answer honest,
every month of the usual age range up to today is scored too: a method that marks a third of all months will
"match" a third of any dates by luck, and the summary says so."""
import datetime as _dt

import life_events as le
from i18n import tx

EVENT_BY_KEY = {e[0]: e for e in le.EVENTS}
MARKED = ("strong", "good")             # "Very likely" / "Likely"


def score_moment(chart, event, when, cache, linked=None):
    """(strength or None, [(heading, text)]) for one moment: the same conditions and points as life_events.windows()."""
    if linked is None:
        karakas = le._karakas(chart)
        linked = {p: le.links(chart, p, event, karakas) for p in le._ASPECTS}
    for maha, antar, praty, _a, _b in le._periods(chart, when, when + _dt.timedelta(hours=1)):
        break
    else:
        return None, []
    m, an, pr = (min(linked[p][0], 8) for p in (maha, antar, praty))
    pointed = an >= 2 or (m >= 3 and pr >= 3)
    period = 2 * an + m + 1.5 * pr
    t_score, t_why, activated = le._transit_score(chart, event, cache.transit(when))
    y_score, y_why, year = le._yearly_score(event, cache, when)
    total = period + 1.5 * t_score + 1.5 * y_score
    strength = None
    if pointed and period >= 9 and activated:
        strength = "strong" if total >= 37 and y_score >= 2 else "good" if total >= 27 else "possible"
    steps = []
    for label, lord in ((tx("Main period"), maha), (tx("Sub-period"), antar), (tx("Third-level period"), praty)):
        why = linked[lord][1]
        steps.append((label, "{0}: {1}".format(tx(lord), "; ".join(why) if why else tx("no direct link to this event"))))
    steps.append((tx("Transits"), "; ".join(t_why)))
    steps.append((tx("Yearly chart"), y_why or tx("no extra confirmation for this event")))
    return strength, steps


def marked_share(chart, key, today=None, cache=None):
    """Share (0..1) of past months in the event's usual age range that the method marks."""
    event = EVENT_BY_KEY[key]
    cache = cache or le._Cache(chart)
    today = today or _dt.datetime.combine(_dt.date.today(), _dt.time())
    born = le._birth_date(chart)
    first, last = event[2]
    when = born + _dt.timedelta(days=365.25 * first)
    end = min(today, born + _dt.timedelta(days=365.25 * (last + 1)))
    if when >= end:                                   # still younger than the usual range: use life so far
        when = born + _dt.timedelta(days=365.25 * 5)
        end = today
    karakas = le._karakas(chart)
    linked = {p: le.links(chart, p, event, karakas) for p in le._ASPECTS}
    hit = total = 0
    while when < end:
        hit += score_moment(chart, event, when, cache, linked)[0] in MARKED
        total += 1
        when += _dt.timedelta(days=30.44)
    return hit / total if total else 0.0


def check(chart, events, today=None):
    """events: [{"type", "year", "month"}]. Returns {"rows": [...], "matched", "expected", "count", "verdict"}."""
    cache, shares, rows = le._Cache(chart), {}, []
    born = le._birth_date(chart)
    for ev in events:
        key, when = ev["type"], _dt.datetime(ev["year"], ev["month"], 15)
        if key not in EVENT_BY_KEY or when <= born:
            continue
        if key not in shares:
            shares[key] = marked_share(chart, key, today, cache)
        strength, steps = score_moment(chart, EVENT_BY_KEY[key], when, cache)
        rows.append({**ev, "when": when, "strength": strength, "marked": strength in MARKED, "steps": steps,
                     "share": shares[key]})
    matched = sum(r["marked"] for r in rows)
    expected = sum(r["share"] for r in rows)
    count = len(rows)
    if count < 3:
        verdict = "few"
    elif matched - expected >= 1:
        verdict = "better"
    elif expected - matched >= 1:
        verdict = "worse"
    else:
        verdict = "luck"
    return {"rows": rows, "matched": matched, "expected": expected, "count": count, "verdict": verdict}

"""today.py - "today" and "this month" in everyday words, plus the next dates to watch.

Today is read from the Moon's transit counted from the birth Moon (Gochara with Vedha, as elsewhere in the app);
the month from year_ahead.month_reading(); the dates from year_ahead.key_dates()."""
import datetime as _dt

import plain_data as data
import transits
import year_ahead
from i18n import tr, tx


def today(chart, now_utc=None):
    """{"good": bool, "text": str} for the moment `now_utc` (naive UTC)."""
    now_utc = now_utc or _dt.datetime.now(_dt.timezone.utc).replace(tzinfo=None)
    moon = transits.gochara_now(chart, now_utc)["Moon"]
    good = moon["effective"] in ("good", "eased")
    use, care = data.MOON_DAY[moon["house_from_moon"] - 1]
    head = data.DAY_HEAD["good" if good else "slow"]
    return {"good": good, "text": " ".join([tx(head), tx(use), tr("Take care: {0}", tx(care))])}


def month(chart, day=None):
    """[line] for the areas in focus this month, strongest first (empty when the month is quiet)."""
    day = day or _dt.date.today()
    reading = year_ahead.month_reading(chart, _dt.datetime(day.year, day.month, 15, 12))
    titles = {t[0]: t[1] for t in year_ahead.THEMES}
    active = sorted((k for k in reading if reading[k]["level"]),
                    key=lambda k: (-reading[k]["level"], -reading[k]["tone"]))
    return [tr("{0} ({1}): {2}.", tx(titles[k]), year_ahead.TONES[reading[k]["tone"]],
               tx(year_ahead.SIGNS_OF[k][reading[k]["tone"]])) for k in active[:3]]


def upcoming_dates(chart, day=None, limit=3):
    """The next dates to watch, from today on: [{"title", "start", "end"}], soonest first."""
    day = day or _dt.date.today()
    found = []
    for year in (day.year, day.year + 1):
        for row in year_ahead.year_ahead(chart, year):
            found.extend({"title": row["title"], "start": a, "end": b} for a, b in row["dates"] if b >= day)
        if len(found) >= limit:
            break
    return sorted(found, key=lambda f: (f["start"], f["end"]))[:limit]

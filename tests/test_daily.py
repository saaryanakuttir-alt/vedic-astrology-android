"""Today card, past-event check and calendar reminders."""
import datetime as dt
import os
import sys

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(APP, "engine"), APP):
    if p not in sys.path:
        sys.path.insert(0, p)

import birth_chart  # noqa: E402
import past_check  # noqa: E402
import today  # noqa: E402
from ui import calendar_add  # noqa: E402

CHART = birth_chart.compute_birth_chart(name="A", birth_date=(1990, 6, 15), birth_time=(14, 30, 0),
                                        place_name="Mumbai", country_hint="IN")
NOW = dt.datetime(2026, 12, 28)


def test_today_follows_the_moon():
    first = today.today(CHART, NOW)
    assert first["text"] and "Take care:" in first["text"]
    seen = {today.today(CHART, NOW + dt.timedelta(days=d))["text"] for d in range(0, 30, 3)}
    assert len(seen) > 5


def test_upcoming_dates_are_soonest_first_and_not_past():
    items = today.upcoming_dates(CHART, NOW.date())
    assert len(items) <= 3 and items == sorted(items, key=lambda f: (f["start"], f["end"]))
    assert all(f["end"] >= NOW.date() for f in items)


def test_past_check_compares_with_luck():
    events = [{"type": "career", "year": y, "month": 3} for y in (2012, 2016, 2021)]
    result = past_check.check(CHART, events, NOW)
    assert result["count"] == 3 and result["verdict"] in ("better", "luck", "worse")
    assert 0 <= result["expected"] <= 3
    assert all(0 <= r["share"] <= 1 and r["steps"] for r in result["rows"])
    assert past_check.check(CHART, events[:2], NOW)["verdict"] == "few"
    assert past_check.check(CHART, [{"type": "career", "year": 1980, "month": 1}], NOW)["count"] == 0


def test_marked_windows_agree_with_life_events():
    """A window life_events calls Likely or better is marked by the past check at its midpoint."""
    import life_events as le
    cache, checked = le._Cache(CHART), 0
    for event in le.EVENTS:
        for w in le.windows(CHART, event, NOW, cache=cache):
            mid = w["start"] + (w["end"] - w["start"]) / 2
            assert past_check.score_moment(CHART, event, mid, cache)[0] == w["strength"]
            checked += 1
    assert checked


def test_calendar_file(tmp_path):
    state, path = calendar_add.add("Career, work", "note", dt.date(2027, 3, 1), dt.date(2027, 3, 5), str(tmp_path))
    text = open(path, encoding="utf-8").read()
    assert state == "file" and "DTSTART;VALUE=DATE:20270301" in text and "DTEND;VALUE=DATE:20270306" in text
    assert "SUMMARY:Career\\, work" in text

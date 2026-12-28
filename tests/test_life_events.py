"""Major life events (engine/life_events.py), checked against the dated examples in the textbook's Part 6."""
import datetime as dt
import re

import life_events as le
from birth_chart import compute_birth_chart

START = dt.datetime(2026, 12, 1)
CHART = compute_birth_chart(name="S", birth_date=(1992, 5, 29), birth_time=(7, 6, 0), place_name="Howrah")


def _book_chart(date, time, lat, lon):
    return compute_birth_chart(name="x", birth_date=date, birth_time=time, place_name="p", latitude=lat, longitude=lon,
                               tz_name="Asia/Kolkata")


def _marriage(chart, start, years):
    return le.windows(chart, le.EVENTS[0], start, years)


def test_book_example_1_has_a_window_over_the_actual_marriage():
    chart = _book_chart((1973, 7, 26), (21, 41, 0), 16.217, 80.467)          # married at the end of January 1999
    assert any(w["start"] <= dt.datetime(1999, 1, 31) <= w["end"] for w in _marriage(chart, dt.datetime(1997, 1, 1), 6))


def test_book_example_5_has_a_window_in_the_year_given():
    chart = _book_chart((1968, 5, 21), (23, 5, 0), 18.667, 78.167)           # the book: marriage in 1991-92
    assert any(w["years"].startswith("1991") for w in _marriage(chart, dt.datetime(1989, 1, 1), 8))


def test_every_window_has_dates_years_and_five_calculation_steps():
    events = le.life_events(CHART, START)
    assert [e["key"] for e in events] == ["marriage", "child", "career", "property", "travel"]
    for event in events:
        assert len(event["windows"]) <= le.MAX_WINDOWS
        dates = [w["start"] for w in event["windows"]]
        assert dates == sorted(dates)
        for w in event["windows"]:
            assert START <= w["start"] < w["end"] <= START + dt.timedelta(days=365.25 * le.HORIZON_YEARS + 1)
            assert str(w["start"].year) in w["years"] and len(w["steps"]) == 5
            assert w["strength"] in le.STRENGTH


def test_ages_outside_the_usual_range_are_left_out():
    child = compute_birth_chart(name="c", birth_date=(2020, 1, 1), birth_time=(10, 0, 0), place_name="Howrah")
    assert le.life_events(child, START) == [] or all(w["age"] >= 18 for e in le.life_events(child, START) for w in e["windows"])


def test_no_forbidden_topics_in_the_text():
    text = le.events_text(CHART, START)
    banned = r"\b(death|die|maraka|miscarriage|childless|infertil\w*|son|daughter|boy|girl)\b"
    assert not re.search(banned, text, re.I)


def test_year_table_runs_from_birth_and_skips_childhood():
    born = int(CHART["birth_input"]["birth_date"][:4])
    rows = le.year_table(CHART, START)
    assert [r["year"] for r in rows] == list(range(born, START.year + le.HORIZON_YEARS + 1))
    assert all(r["chances"] is None for r in rows if r["age"] < 18)
    assert any(r["chances"] for r in rows if r["year"] < START.year)
    assert all(r["periods"] for r in rows)

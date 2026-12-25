"""Year Ahead: every month is covered, levels stay in range, and no health/gambling wording creeps in."""
import datetime
import os
import sys

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(APP, "engine"), APP]

import birth_chart  # noqa: E402
import year_ahead  # noqa: E402

CHART = birth_chart.compute_birth_chart("T", (1990, 3, 14), (10, 20, 0), "Kolkata", "IN", latitude=22.5726,
                                        longitude=88.3639, tz_name="Asia/Kolkata")


def test_windows_cover_the_twelve_months_without_gaps():
    rows = year_ahead.year_ahead(CHART, 2027)
    assert [r["key"] for r in rows] == [t[0] for t in year_ahead.THEMES]
    for row in rows:
        months = [m for w in row["windows"] for m in range(w["start"], w["end"] + 1)]
        assert months == list(range(1, 13))
        assert all(w["level"] in (0, 1, 2) and w["tone"] in (-1, 0, 1) for w in row["windows"])
        assert row["best"] is None or (row["best"]["level"] and row["best"]["tone"] >= 0)


def test_sub_period_lord_ruling_the_tenth_raises_career():
    when = datetime.datetime(2027, 6, 15)
    reading = year_ahead.month_reading(CHART, when)["career"]
    lord = year_ahead.transits._running_dasha(CHART, when)["antardasha"]
    linked = year_ahead._links(CHART, lord, (10,), "D1") + year_ahead._links(CHART, lord, (10,), "D10")
    assert not linked or reading["level"] >= 1


def test_no_health_death_or_gambling_claims():
    text = " ".join(t for m in (1, 7) for r in year_ahead.month_reading(CHART, datetime.datetime(2027, m, 15)).values()
                    for t in r["why"]).lower()
    assert not any(word in text for word in ("lottery", "death", "disease", "accident", "drown"))


def test_expectations_and_dates_stay_inside_the_year():
    for row in year_ahead.year_ahead(CHART, 2027):
        assert all(bool(w["expect"]) == bool(w["level"]) for w in row["windows"])
        assert len(row["dates"]) <= 3
        assert all(a.year == 2027 and b.year == 2027 and a <= b for a, b in row["dates"])

"""Ashtakavarga contribution tables follow BPHS chapter 66.
Run from android_app/:  python -m pytest tests/test_ashtakvarga.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "engine"))
import ashtakvarga as a  # noqa: E402
from panchanga import SIGNS  # noqa: E402

PLANET_SIGNS = dict(Sun="Taurus", Moon="Aries", Mars="Pisces", Mercury="Taurus",
                    Jupiter="Leo", Venus="Taurus", Saturn="Capricorn")


def test_entries_that_differ_between_classical_texts_follow_bphs():
    t = a._CONTRIBUTIONS
    assert t["Moon"]["Moon"] == [1, 3, 6, 7, 9, 10, 11]
    assert t["Moon"]["Mars"] == [2, 3, 5, 6, 10, 11]
    assert t["Moon"]["Jupiter"] == [1, 2, 4, 7, 8, 10, 11]
    assert t["Venus"]["Mars"] == [3, 4, 6, 9, 11, 12]


def test_sarva_matches_reference_chart():
    """Reference values from independent software, Aries to Pisces, Gemini lagna."""
    sarva = a.compute_ashtakavarga(PLANET_SIGNS, "Gemini")["sarvashtakavarga"]
    assert [sarva[s] for s in SIGNS] == [28, 23, 32, 24, 24, 32, 26, 26, 24, 31, 28, 39]

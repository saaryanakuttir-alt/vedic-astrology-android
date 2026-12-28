import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine"))
import re

import plain
import plain_data as data


def test_every_placement_yoga_and_period_has_plain_words():
    assert set(data.PH) == set(data.PACE) == set(data.PERIOD)
    assert all(len(rows) == 12 for rows in data.PH.values())
    assert len(data.YOGA) == 67
    assert sum(v[0] for v in data.PERIOD.values()) == 120            # the Vimshottari cycle


def test_strength_of_the_calculation_sets_the_firmness():
    strong = plain.meaning("Sun", 10, 3)
    weak = plain.meaning("Sun", 10, -2)
    assert strong.startswith("Your chart is very clear") and strong.index("career is a strong point") < strong.index("Take care")
    assert weak.index("Take care") < weak.index("Strength you have")


def test_why_explains_the_slow_planets():
    text = plain.why("Saturn", 7, "Debilitated", combust=True, retrograde=True)
    for bit in ("two and a half years", "7th house", "marriage", "weakest sign", "close to the Sun", "backwards"):
        assert bit in text


def test_life_predictions_lead_with_the_plain_answer():
    from birth_chart import compute_birth_chart
    from rule_engine import generate_reading
    chart = compute_birth_chart(name="T", birth_date=(1992, 5, 29), birth_time=(7, 6, 0), place_name="Howrah",
                                country_hint="IN", sex="Male")
    entry = generate_reading(chart)["life_predictions"]["career_and_profession"]
    assert entry["text"].startswith("[What this means for you:")
    assert "the native" not in entry["text"] and "dusthana" not in entry["text"]


def test_no_frightening_or_medical_claims():
    everything = repr([getattr(data, n) for n in ("PACE", "PH", "SURE", "DIGNITY", "PERIOD", "YOGA", "WEIGHT")])
    assert not re.search(r"\b(death|die|dies|lifespan|longevity|disease|cancer|lottery|widow|divorce|childless)\b", everything, re.I)


def test_words_are_explained():
    assert ("combust", "a planet so close to the Sun that it loses some strength") in plain.words_used("Mars is combust.")
    assert plain.simplify("The native gains.") == "The person gains."

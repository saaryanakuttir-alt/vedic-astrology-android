"""The Nov 2026 merge of the ChatGPT knowledge-base export (tools/merge_chatgpt_kb.py):
  - classical_yogas.json grows from 24 to 67 yogas, each detected by yogas.py / yogas_more.py
  - every merged record carries a cross_check block; planet_in_sign gains sign_lord_relationship;
    nakshatra gains `nature` and three span fixes
Run from android_app/:  python -m pytest tests/test_chatgpt_merge.py"""
import json
import os
import random
import re
import sys

import pytest

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(APP, "engine"), APP):
    if p not in sys.path:
        sys.path.insert(0, p)

import yogas_more  # noqa: E402
from astrology_tables import SIGN_LORD  # noqa: E402
from maitri import NATURAL_FRIENDSHIP  # noqa: E402
from panchanga import SIGNS  # noqa: E402
from yogas import detect_all_yogas  # noqa: E402

KB = os.path.join(APP, "engine", "kb")
SEVEN = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]


def kb(name):
    with open(os.path.join(KB, name + ".json"), encoding="utf-8") as f:
        return json.load(f)


def fake_chart(houses, asc="Aries", nodes=(6, 12)):
    """A chart dict with each planet in the given whole-sign house (lagna = asc); longitudes mid-sign."""
    first = SIGNS.index(asc)
    sign_of = lambda h: SIGNS[(first + h - 1) % 12]
    planets = {}
    for p, h in list(houses.items()) + [("Rahu", nodes[0]), ("Ketu", nodes[1])]:
        s = sign_of(h)
        planets[p] = {"house": h, "sign": s, "longitude": SIGNS.index(s) * 30 + 15.0, "retrograde": False,
                      "vargas": {"D9": s}}
    return {"planets": planets, "houses": {h: sign_of(h) for h in range(1, 13)},
            "ascendant": {"sign": asc}}


def present(chart):
    return {y["id"] for y in detect_all_yogas(chart) if y["present"]}


# ---------------------------------------------------------------- KB shape
def test_yoga_kb_has_67_contiguous_entries_matching_the_detectors():
    items = kb("classical_yogas")["items"]
    assert [i["id"] for i in items] == [f"YOGA-{n:02d}" for n in range(1, 68)]
    assert kb("classical_yogas")["total_items"] == 67
    from rule_engine import YOGA_COUNT
    assert YOGA_COUNT == 67
    for it in items:
        assert it["formation"] and it["effects"] and it["strength_modifiers_and_cautions"], it["id"]
        assert it["nature"] in {"supportive", "mixed", "challenging"}, it["id"]
    new = [i for i in items if int(i["id"][5:]) > 24]
    assert all(i["verified"] is False and i["status"] == "unverified" for i in new)
    assert all(i["verified"] is True for i in items if int(i["id"][5:]) <= 24)


def test_new_yoga_text_keeps_the_app_policy():
    """No lifespan / death / children predictions (same terms tools/scrub_kb.py removes)."""
    banned = re.compile(r"\b(children|child|sons?|progeny|offspring|longevity|long-lived|long life|lifespan|death|"
                        r"die|dies|maraka)\b", re.I)
    for it in kb("classical_yogas")["items"][24:]:
        for field in ("formation", "effects", "strength_modifiers_and_cautions"):
            assert not banned.search(it[field]), (it["id"], field)


def test_every_merged_record_has_a_cross_check():
    for name in ("planet_in_house", "planet_in_sign", "house_lord_placement", "vimshottari_mahadasha",
                 "vimshottari_antardasha", "nakshatra", "classical_yogas"):
        for it in kb(name)["items"]:
            assert it["cross_check"]["source"].startswith("ChatGPT KB export"), (name, it["id"])


def test_sign_lord_relationship_follows_bphs_natural_friendship():
    for it in kb("planet_in_sign")["items"]:
        p, lord = it["planet"], it["sign_ruler"].split(" ")[0]
        rel = it["sign_lord_relationship"]
        if p in ("Rahu", "Ketu"):
            assert rel.startswith("not classical")
        elif p == lord:
            assert rel == "own"
        else:
            row = NATURAL_FRIENDSHIP[p]
            assert rel == ("friend" if lord in row["friends"] else "enemy" if lord in row["enemies"] else "neutral")


def test_nakshatra_spans_and_nature():
    items = kb("nakshatra")["items"]
    assert not any("19'" in i["degrees_span"] for i in items)
    natures = {i["nature"].split()[0] for i in items}
    assert natures == {"Dhruva", "Chara", "Ugra", "Mishra", "Kshipra", "Mridu", "Tikshna"}
    assert next(i for i in items if i["name"] == "Rohini")["nature"].startswith("Dhruva")


# ---------------------------------------------------------------- detectors on hand-built charts
def test_sunapha_anapha_durudhara():
    base = {"Sun": 5, "Moon": 1, "Mars": 9, "Mercury": 5, "Jupiter": 9, "Venus": 5, "Saturn": 9}
    assert "YOGA-25" in present(fake_chart(dict(base, Jupiter=2)))
    assert "YOGA-26" in present(fake_chart(dict(base, Saturn=12)))
    both = present(fake_chart(dict(base, Jupiter=2, Saturn=12)))
    assert "YOGA-27" in both and "YOGA-25" not in both and "YOGA-26" not in both
    assert not {"YOGA-25", "YOGA-26", "YOGA-27"} & present(fake_chart(dict(base, Sun=2)))   # the Sun never counts


def test_vesi_vasi_ubhayachari_ignore_the_moon():
    base = {"Sun": 4, "Moon": 5, "Mars": 9, "Mercury": 4, "Jupiter": 9, "Venus": 4, "Saturn": 9}
    assert not {"YOGA-28", "YOGA-29", "YOGA-30"} & present(fake_chart(base))
    assert "YOGA-28" in present(fake_chart(dict(base, Venus=5)))
    assert "YOGA-30" in present(fake_chart(dict(base, Venus=5, Mercury=3)))


def test_budha_aditya():
    base = {"Sun": 4, "Moon": 5, "Mars": 9, "Mercury": 4, "Jupiter": 9, "Venus": 4, "Saturn": 9}
    assert "YOGA-31" in present(fake_chart(base))
    assert "YOGA-31" not in present(fake_chart(dict(base, Mercury=5)))


def test_dharma_karmadhipati_aries_lagna():
    # Aries lagna: 9th = Sagittarius (Jupiter), 10th = Capricorn (Saturn)
    base = {"Sun": 1, "Moon": 2, "Mars": 3, "Mercury": 1, "Jupiter": 5, "Venus": 2, "Saturn": 6}
    assert "YOGA-32" not in present(fake_chart(base))
    assert "YOGA-32" in present(fake_chart(dict(base, Saturn=5)))       # conjunct
    assert "YOGA-32" in present(fake_chart(dict(base, Jupiter=10, Saturn=9)))   # exchange


def test_parivartana_classes():
    # Aries lagna. Mars (lord 1) in Cancer (4th) + Moon (lord 4) in Aries (1st): Maha
    base = {"Sun": 5, "Moon": 1, "Mars": 4, "Mercury": 5, "Jupiter": 9, "Venus": 5, "Saturn": 9}
    p = present(fake_chart(base))
    assert "YOGA-33" in p and "YOGA-34" not in p and "YOGA-35" not in p
    # Mercury (lord 3/6) in Leo 5th + Sun (lord 5) in Gemini 3rd: Khala
    p = present(fake_chart(dict(base, Moon=2, Mars=1, Mercury=5, Sun=3)))
    assert "YOGA-34" in p
    # Mercury in Leo 5th + Sun in Virgo 6th: Dainya
    p = present(fake_chart(dict(base, Moon=2, Mars=1, Mercury=5, Sun=6)))
    assert "YOGA-35" in p and "YOGA-33" not in p


@pytest.mark.parametrize("houses,yid", [
    ({"Sun": 1, "Moon": 4, "Mars": 1, "Mercury": 1, "Jupiter": 4, "Venus": 1, "Saturn": 4}, "YOGA-41"),   # Gada
    ({"Sun": 1, "Moon": 7, "Mars": 1, "Mercury": 1, "Jupiter": 7, "Venus": 1, "Saturn": 7}, "YOGA-42"),   # Shakata
    ({"Sun": 1, "Moon": 4, "Mars": 7, "Mercury": 1, "Jupiter": 10, "Venus": 1, "Saturn": 4}, "YOGA-48"),  # Kamala
    ({"Sun": 1, "Moon": 2, "Mars": 3, "Mercury": 1, "Jupiter": 4, "Venus": 2, "Saturn": 4}, "YOGA-50"),   # Yupa
    ({"Sun": 1, "Moon": 2, "Mars": 3, "Mercury": 4, "Jupiter": 5, "Venus": 6, "Saturn": 7}, "YOGA-54"),   # Nauka
    ({"Sun": 2, "Moon": 3, "Mars": 4, "Mercury": 5, "Jupiter": 6, "Venus": 7, "Saturn": 8}, "YOGA-58"),   # Ardha Ch.
    ({"Sun": 1, "Moon": 3, "Mars": 5, "Mercury": 1, "Jupiter": 7, "Venus": 9, "Saturn": 11}, "YOGA-59"),  # Chakra
])
def test_akriti_shapes(houses, yid):
    p = present(fake_chart(houses))
    assert yid in p
    assert not {f"YOGA-{n}" for n in range(61, 68)} & p     # an Akriti yoga supersedes the Sankhya yoga


def test_ashraya_by_sign_type():
    # Aries lagna; houses 1,4,7,10 = Aries, Cancer, Libra, Capricorn (all movable)
    p = present(fake_chart({"Sun": 1, "Moon": 4, "Mars": 7, "Mercury": 1, "Jupiter": 10, "Venus": 1, "Saturn": 4}))
    assert "YOGA-36" in p and "YOGA-48" in p


def test_exactly_one_sankhya_when_nothing_supersedes_it():
    rng = random.Random(7)
    for _ in range(400):
        chart = fake_chart({p: rng.randint(1, 12) for p in SEVEN}, asc=rng.choice(SIGNS))
        res = {y["id"]: y for y in detect_all_yogas(chart)}
        others = [i for i in range(36, 61) if res[f"YOGA-{i}"]["present"]]
        sankhya = [i for i in range(61, 68) if res[f"YOGA-{i}"]["present"]]
        assert len(sankhya) == (0 if others else 1)
        n_signs = len({chart["planets"][p]["sign"] for p in SEVEN})
        if sankhya:
            assert sankhya[0] == 60 + n_signs


def test_real_chart_reading_has_67_yogas_and_no_missing_kb():
    from birth_chart import compute_birth_chart
    from rule_engine import generate_reading
    chart = compute_birth_chart(name="Sammya Das", birth_date=(1992, 5, 29), birth_time=(7, 6, 0),
                                place_name="Howrah", country_hint="IN", sex="Male")
    reading = generate_reading(chart)
    assert len(reading["yogas"]) == 67
    assert all(y["kb_entry"] for y in reading["yogas"])
    assert not [w for w in reading.get("warnings", []) if "classical_yogas" in w]
    ids = {y["id"] for y in reading["yogas_present"]}
    assert {"YOGA-27", "YOGA-31", "YOGA-65"} <= ids        # Durudhara, Budha-Aditya, Pasha for this chart


def test_exchange_helper_uses_sign_lords():
    chart = fake_chart({"Sun": 5, "Moon": 1, "Mars": 4, "Mercury": 5, "Jupiter": 9, "Venus": 5, "Saturn": 9})
    ex = yogas_more.exchanges(chart)
    assert [(a, b) for a, _, b, _ in ex] == [("Moon", "Mars")]
    for a, ha, b, hb in ex:
        assert SIGN_LORD[chart["planets"][a]["sign"]] == b and SIGN_LORD[chart["planets"][b]["sign"]] == a

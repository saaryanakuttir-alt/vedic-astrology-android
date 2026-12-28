"""plain.py - explanations in everyday words, for a reader who knows no astrology.

The rule: say it as firmly as the calculation shows it. The score that extras.planet_considerations works out
for each planet decides how sure the sentence sounds and whether the strength or the caution comes first.
Texts live in tools/plain_src.py (generated into plain_data.py)."""
import re

import plain_data as data
from astrology_tables import DUSTHANA_HOUSES, KENDRA_HOUSES, TRIKONA_HOUSES
from i18n import is_english, tbl, tr, tx

_AREA = tbl({
    1: "your body, looks and personality", 2: "money, family and speech", 3: "courage, effort and siblings",
    4: "home, mother and inner peace", 5: "studies, creativity and fun", 6: "work, debts and health habits",
    7: "marriage and partnerships", 8: "sudden changes and hidden matters", 9: "luck, teachers and travel",
    10: "career and reputation", 11: "gains and friends", 12: "expenses, sleep and foreign places",
})


def _ord(n):
    return tx({1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th"))


def _kind(house):
    if house in DUSTHANA_HOUSES:
        return "dusthana"
    if house in KENDRA_HOUSES:
        return "kendra"
    return "trikona" if house in TRIKONA_HOUSES else "other"


def sure_key(score):
    return str(max(-2, min(3, score)))


def meaning(planet, house, score):
    """What the placement means, firmest side first."""
    good, watch = (tx(x) for x in data.PH[planet][house - 1])
    sure = tx(data.SURE[sure_key(score)])
    if score < 0:
        body = tr("Take care: {0}", watch) + " " + tr("Strength you have: {0}", good)
    elif score == 0:
        body = good + " " + tr("Take care: {0}", watch)
    else:
        body = good + " " + tr("Take care: {0}", watch)
    return sure + " " + body


def why(planet, house, relation=None, combust=False, retrograde=False, sign=None):
    """The reason in everyday words: how the planet moves, where it sits, how strong it is."""
    parts = [tr("{0} It is in your {1} house, which covers {2}.", tx(data.PACE[planet]), _ord(house), _AREA[house])]
    parts.append(tx(data.HOUSE_KIND[_kind(house)]))
    if sign:
        parts.append(tr("It sits in {0}, so it acts {1}.", tx(sign), tx(data.SIGN_STYLE[sign])))
    english = {tx(k): k for k in data.DIGNITY}            # the relation may arrive already translated
    key = english.get(relation, relation)
    if key in data.DIGNITY:
        parts.append(tx(data.DIGNITY[key]))
    if combust:
        parts.append(tx(data.SPECIAL["combust"]))
    if retrograde and planet not in ("Rahu", "Ketu"):
        parts.append(tx(data.SPECIAL["retro"]))
    return " ".join(parts)


def placement(cons):
    """(meaning, why) for one entry of extras.planet_considerations()."""
    p, h = cons["planet"], cons["house"]
    return (meaning(p, h, cons["score"]),
            why(p, h, cons["relation"], cons["combust"], cons["retrograde"], cons["sign"]))


def period(maha, antar=None, chart=None):
    """The running planet period(s) in everyday words."""
    years, good, watch = data.PERIOD[maha]
    out = [tr("Main period: {0}, about {1} years. {2} {3}", tx(maha), years, tx(good), tx(watch))]
    if chart is not None:
        house = chart["planets"][maha]["house"]
        out.append(tr("In your chart {0} sits in the {1} house, so this is felt most in {2}.",
                      tx(maha), _ord(house), _AREA[house]))
    if antar and antar != maha:
        _y, good, watch = data.PERIOD[antar]
        out.append(tr("Chapter inside it: {0}. {1} {2}", tx(antar), tx(good), tx(watch)))
        if chart is not None:
            house = chart["planets"][antar]["house"]
            out.append(tr("In your chart {0} sits in the {1} house, so this is felt most in {2}.",
                          tx(antar), _ord(house), _AREA[house]))
    return " ".join(out)


def yoga(yoga_id):
    text = data.YOGA.get(yoga_id)
    return tx(text) if text else ""


def area_link(house, placed_in):
    """One life area (house) and the place its ruling planet has gone to."""
    if house == placed_in:
        return tr("Your {0} is in its own place, so it stays strong and in your hands.", _AREA[house])
    first = tr("This ties your {0} to your {1}: progress in the first comes through the second.",
               _AREA[house], _AREA[placed_in])
    return first + " " + tx(data.HOUSE_KIND[_kind(placed_in)])


def weight_note():
    return "\n\n".join(tx(w) for w in data.WEIGHT)


# ---------------------------------------------------------------- jargon
_NATIVE = (("The native's", "The person's"), ("the native's", "the person's"), ("The native", "The person"),
           ("the native", "the person"), ("a native", "a person"), ("natives", "people"))


def simplify(text):
    """Swap stiff textbook words for everyday ones (English only)."""
    if is_english() and text:
        for old, new in _NATIVE:
            text = text.replace(old, new)
    return text


def words_used(text):
    """[(word, meaning)] for the astrology words that appear in `text`."""
    found = []
    for (word, gloss), _bn in data.WORDS:
        shown = tx(word)
        if is_english():
            if re.search(r"\b" + re.escape(word) + r"(es|s)?\b", text or "", re.I):
                found.append((word, gloss))
        elif shown in (text or ""):
            found.append((shown, tx(gloss)))
    return found

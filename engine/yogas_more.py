"""
yogas_more.py - detects YOGA-25 .. YOGA-67, the 43 yogas added to classical_yogas.json in Nov 2026 from the
ChatGPT knowledge-base export (formation rules checked against BPHS ch.12 / ch.37-38 and Phaladeepika ch.6):

  YOGA-25..27  Sunapha, Anapha, Durudhara          planets (not Sun/nodes) 2nd / 12th / both from the Moon
  YOGA-28..30  Vesi, Vasi, Ubhayachari              planets (not Moon/nodes) 2nd / 12th / both from the Sun
  YOGA-31      Budha-Aditya                         Sun and Mercury in one sign
  YOGA-32      Dharma-Karmadhipati                  9th and 10th lords conjunct, in mutual aspect or exchanged
  YOGA-33..35  Maha / Khala / Dainya Parivartana    sign exchanges, classed by the two houses involved
  YOGA-36..67  the 32 Nabhasa yogas                 shape of the whole chart (seven visible planets only)

Same result shape as yogas.py: {"id", "present", "details"}. detect_more_yogas(chart) returns all 43 in id order;
yogas.detect_all_yogas() appends them to the original 24.

House numbers are whole-sign houses from the lagna, as everywhere else in the engine. Nabhasa Akriti and the
consecutive-house yogas use the strict reading (exactly these houses occupied, each at least once); Sankhya yogas
are reported only when no Ashraya, Dala or Akriti yoga forms (BPHS: they apply in the absence of the others).
"""
from astrology_tables import KENDRA_HOUSES, SIGN_LORD, house_distance
from combustion import is_combust, sun_separation
from i18n import tr, tx  # noqa: E402 - translation helpers (engine/i18n.py)

SEVEN = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
FIVE = ["Mars", "Mercury", "Jupiter", "Venus", "Saturn"]         # the "tara grahas" Chandra/Surya yogas count
BENEFICS = ["Moon", "Mercury", "Jupiter", "Venus"]               # fixed split used by Vajra / Yava
MALEFICS = ["Sun", "Mars", "Saturn"]
MOVABLE, FIXED, DUAL = ({"Aries", "Cancer", "Libra", "Capricorn"}, {"Taurus", "Leo", "Scorpio", "Aquarius"},
                        {"Gemini", "Virgo", "Sagittarius", "Pisces"})
DUSTHANAS = {6, 8, 12}


def _y(yid, present, details):
    return {"id": yid, "present": bool(present), "details": details}


def _house(chart, p):
    return chart["planets"][p]["house"]


def _sign(chart, p):
    return chart["planets"][p]["sign"]


def _house_sign(chart, h):
    houses = chart["houses"]
    return houses.get(h, houses.get(str(h)))


def _lord(chart, h):
    return SIGN_LORD[_house_sign(chart, h)]


def _at_distance(chart, ref, dist, pool):
    ref_h = _house(chart, ref)
    return [p for p in pool if house_distance(ref_h, _house(chart, p)) == dist]


def _names(planets):
    return ", ".join(planets)


# ---------------------------------------------------------------- Chandra / Surya yogas
def _flank_yogas(chart, ref, ids, labels, pool):
    second, twelfth = _at_distance(chart, ref, 2, pool), _at_distance(chart, ref, 12, pool)
    both = bool(second and twelfth)
    s_txt = tr('2nd from the {0}: {1}', ref, _names(second) or tx("none"))
    t_txt = tr('12th from the {0}: {1}', ref, _names(twelfth) or tx("none"))
    out = [
        _y(ids[0], second and not both, s_txt + ("" if not both else " " + tr('(read as {0}, both sides held)', labels))),
        _y(ids[1], twelfth and not both, t_txt + ("" if not both else " " + tr('(read as {0}, both sides held)', labels))),
        _y(ids[2], both, s_txt + "; " + t_txt),
    ]
    return out


# ---------------------------------------------------------------- Budha-Aditya / Dharma-Karmadhipati
def detect_budha_aditya(chart):
    sun, mer = chart["planets"]["Sun"], chart["planets"]["Mercury"]
    if sun["sign"] != mer["sign"]:
        return _y("YOGA-31", False, tr('Sun in {0}, Mercury in {1}.', sun["sign"], mer["sign"]))
    gap = sun_separation(sun["longitude"], mer["longitude"])
    note = tr('Sun and Mercury together in {0}, {1} degrees apart.', sun["sign"], round(gap, 1))
    if is_combust("Mercury", sun["longitude"], mer["longitude"], bool(mer.get("retrograde"))):
        note += " " + tx("Mercury is close to the Sun (combust), so the yoga is weaker.")
    return _y("YOGA-31", True, note)


def _mutual_aspect(chart, a, b):
    from yogas import planet_aspects_planet
    return planet_aspects_planet(chart, a, b) and planet_aspects_planet(chart, b, a)


def _exchanged(chart, a, b):
    return SIGN_LORD.get(_sign(chart, a)) == b and SIGN_LORD.get(_sign(chart, b)) == a


def detect_dharma_karmadhipati(chart):
    l9, l10 = _lord(chart, 9), _lord(chart, 10)
    if l9 == l10:
        return _y("YOGA-32", False, tr('{0} rules both the 9th and the 10th (a yogakaraka); this yoga needs two '
                                       'different lords.', l9))
    how = []
    if _sign(chart, l9) == _sign(chart, l10):
        how.append(tx("conjunct"))
    if _mutual_aspect(chart, l9, l10):
        how.append(tx("in mutual aspect"))
    if _exchanged(chart, l9, l10):
        how.append(tx("exchanging signs"))
    if how:
        return _y("YOGA-32", True, tr('9th lord {0} and 10th lord {1} are {2}.', l9, l10, " / ".join(how)))
    return _y("YOGA-32", False, tr('9th lord {0} (house {1}) and 10th lord {2} (house {3}) are not connected.',
                                   l9, _house(chart, l9), l10, _house(chart, l10)))


# ---------------------------------------------------------------- Parivartana (Phaladeepika ch.6)
def exchanges(chart):
    """Every sign exchange among the seven planets: [(planet_a, house_a, planet_b, house_b), ...]."""
    out = []
    for i, a in enumerate(SEVEN):
        for b in SEVEN[i + 1:]:
            if _exchanged(chart, a, b):
                out.append((a, _house(chart, a), b, _house(chart, b)))
    return out


def _parivartana_class(h1, h2):
    if h1 in DUSTHANAS or h2 in DUSTHANAS:
        return "Dainya"
    if 3 in (h1, h2):
        return "Khala"
    return "Maha"


def detect_parivartana(chart):
    found = {"Maha": [], "Khala": [], "Dainya": []}
    for a, ha, b, hb in exchanges(chart):
        found[_parivartana_class(ha, hb)].append(tr('{0} (house {1}) <-> {2} (house {3})', a, ha, b, hb))
    out = []
    for yid, kind in (("YOGA-33", "Maha"), ("YOGA-34", "Khala"), ("YOGA-35", "Dainya")):
        hits = found[kind]
        out.append(_y(yid, hits, (tx("Exchange: ") + "; ".join(hits)) if hits
                      else tr('No {0}-type sign exchange.', kind)))
    return out


# ---------------------------------------------------------------- Nabhasa yogas (BPHS ch.12)
def _occupied(chart):
    return {_house(chart, p) for p in SEVEN}


def _run(start, length):
    return {((start - 1 + i) % 12) + 1 for i in range(length)}


_AKRITI_SETS = [   # (id, label, list of allowed exact occupied-house sets)
    ("YOGA-41", "Gada", [{1, 4}, {4, 7}, {7, 10}, {10, 1}]),
    ("YOGA-42", "Shakata", [{1, 7}]),
    ("YOGA-43", "Vihaga", [{4, 10}]),
    ("YOGA-44", "Shringataka", [{1, 5, 9}]),
    ("YOGA-45", "Hala", [{2, 6, 10}, {3, 7, 11}, {4, 8, 12}]),
    ("YOGA-48", "Kamala", [{1, 4, 7, 10}]),
    ("YOGA-49", "Vapi", [{2, 5, 8, 11}, {3, 6, 9, 12}]),
    ("YOGA-50", "Yupa", [_run(1, 4)]),
    ("YOGA-51", "Shara", [_run(4, 4)]),
    ("YOGA-52", "Shakti", [_run(7, 4)]),
    ("YOGA-53", "Danda", [_run(10, 4)]),
    ("YOGA-54", "Nauka", [_run(1, 7)]),
    ("YOGA-55", "Kuta", [_run(4, 7)]),
    ("YOGA-56", "Chatra", [_run(7, 7)]),
    ("YOGA-57", "Chapa", [_run(10, 7)]),
    ("YOGA-58", "Ardha Chandra", [_run(s, 7) for s in (2, 3, 5, 6, 8, 9, 11, 12)]),
    ("YOGA-59", "Chakra", [{1, 3, 5, 7, 9, 11}]),
    ("YOGA-60", "Samudra", [{2, 4, 6, 8, 10, 12}]),
]
_SANKHYA = {1: ("YOGA-61", "Gola"), 2: ("YOGA-62", "Yuga"), 3: ("YOGA-63", "Shula"), 4: ("YOGA-64", "Kedara"),
            5: ("YOGA-65", "Pasha"), 6: ("YOGA-66", "Dama"), 7: ("YOGA-67", "Vina")}


def _houses_txt(occ):
    return ", ".join(str(h) for h in sorted(occ))


def detect_nabhasa(chart):
    occ = _occupied(chart)
    signs = [_sign(chart, p) for p in SEVEN]
    res = {}
    # Ashraya
    for yid, label, group in (("YOGA-36", "Rajju", MOVABLE), ("YOGA-37", "Musala", FIXED), ("YOGA-38", "Nala", DUAL)):
        inside = all(s in group for s in signs)
        res[yid] = _y(yid, inside, tr('All seven planets are in {0} signs.', tx({"Rajju": "movable", "Musala": "fixed",
                                                                                 "Nala": "dual"}[label]))
                      if inside else tr('Planets in {0} signs: {1} of the seven.',
                                        tx({"Rajju": "movable", "Musala": "fixed", "Nala": "dual"}[label]),
                                        sum(s in group for s in signs)))
    # Dala
    kendra = lambda grp: [p for p in grp if _house(chart, p) in KENDRA_HOUSES]
    ben_k, mal_k = kendra(["Mercury", "Jupiter", "Venus"]), kendra(MALEFICS)
    mala = len(ben_k) == 3 and len({_house(chart, p) for p in ben_k}) == 3 and not mal_k
    sarpa = len(mal_k) == 3 and len({_house(chart, p) for p in mal_k}) == 3 and not ben_k
    res["YOGA-39"] = _y("YOGA-39", mala, tr('Benefics in kendras: {0}; malefics in kendras: {1}.',
                                            _names(ben_k) or tx("none"), _names(mal_k) or tx("none")))
    res["YOGA-40"] = _y("YOGA-40", sarpa, tr('Malefics in kendras: {0}; benefics in kendras: {1}.',
                                             _names(mal_k) or tx("none"), _names(ben_k) or tx("none")))
    # Akriti
    occ_txt = tr('The seven planets occupy houses {0}.', _houses_txt(occ))
    for yid, label, sets in _AKRITI_SETS:
        res[yid] = _y(yid, any(occ == s for s in sets), occ_txt)
    vajra = (all(_house(chart, p) in (1, 7) for p in BENEFICS) and all(_house(chart, p) in (4, 10) for p in MALEFICS)
             and occ == {1, 4, 7, 10})
    yava = (all(_house(chart, p) in (1, 7) for p in MALEFICS) and all(_house(chart, p) in (4, 10) for p in BENEFICS)
            and occ == {1, 4, 7, 10})
    res["YOGA-46"] = _y("YOGA-46", vajra, occ_txt)
    res["YOGA-47"] = _y("YOGA-47", yava, occ_txt)
    # Sankhya - only when no other Nabhasa yoga is formed
    n_signs = len(set(signs))
    others = sorted(yid for yid, r in res.items() if r["present"])
    for count, (yid, label) in _SANKHYA.items():
        if count != n_signs:
            res[yid] = _y(yid, False, tr('The seven planets occupy {0} signs (this yoga needs {1}).', n_signs, count))
        elif others:
            res[yid] = _y(yid, False, tr('The seven planets occupy {0} signs, but another Nabhasa yoga ({1}) is formed, '
                                         'which supersedes this Sankhya yoga.', n_signs, ", ".join(others)))
        else:
            res[yid] = _y(yid, True, tr('The seven planets occupy {0} different signs.', n_signs))
    return [res[k] for k in sorted(res, key=lambda i: int(i.split("-")[1]))]


def detect_more_yogas(chart):
    out = _flank_yogas(chart, "Moon", ("YOGA-25", "YOGA-26", "YOGA-27"), "Durudhara", FIVE)
    out += _flank_yogas(chart, "Sun", ("YOGA-28", "YOGA-29", "YOGA-30"), "Ubhayachari", FIVE)
    out.append(detect_budha_aditya(chart))
    out.append(detect_dharma_karmadhipati(chart))
    out += detect_parivartana(chart)
    out += detect_nabhasa(chart)
    return out

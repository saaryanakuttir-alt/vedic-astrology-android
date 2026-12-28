"""life_events.py - which years and date ranges favour the big life events, with the calculation behind each.

Offline rule layer following the worked examples at the end of a standard textbook, restated here as steps:
  1. Dasa: which Vimsottari main period, sub-period and third-level period are linked to the event, in the birth chart
     and in the divisional chart of that subject (D-9 marriage, D-7 children, D-10 career, D-4 property);
  2. Transit: whether Jupiter (and Saturn) occupy or aspect the event's house or the sign holding its lord then;
  3. Yearly chart (Tajaka): whether the chart of that birthday year agrees (the Saham of the event, or an Ithasala
     between the lord of the year's ascendant and the lord of the event's house).
The book also uses Narayana, Kalachakra, Sudarsana Chakra and Patyayini dasas and monthly charts; those are NOT
computed here. The point values and cut-offs are this app's own choice, not classical.

A window is a time when the factors agree, never a promise. Death, lifespan and illness are not covered. For children
only favourable periods are shown: no number, sex, or statement that there will or will not be a child.
"""
import datetime as _dt
import zoneinfo

import dasha
import tajika
import transits
import varshaphal
from astrology_tables import SIGN_LORD
from chara_karaka import compute_chara_karakas, get_karaka
from i18n import tbl, tr, tx
from panchanga import SIGNS

HORIZON_YEARS = 12
MAX_WINDOWS = 3

_ASPECTS = {"Sun": (7,), "Moon": (7,), "Mars": (4, 7, 8), "Mercury": (7,), "Jupiter": (5, 7, 9), "Venus": (7,),
            "Saturn": (3, 7, 10), "Rahu": (5, 7, 9), "Ketu": (5, 7, 9)}

# key, title, ages, Rasi houses, divisional chart, its houses, natural karaka, chara karaka, saham, yearly-chart houses
EVENTS = (
    ("marriage", "Marriage or a committed partnership", (21, 45), (7,), "D9", (7, 1), "Venus", "DK", "Vivaha", (7,)),
    ("child", "Child birth", (21, 45), (5,), "D7", (1, 5), "Jupiter", "PK", "Putra", (5,)),
    ("career", "New job, promotion or a bigger role", (19, 65), (10, 11), "D10", (1, 10), None, "AmK", "Karma", (10,)),
    ("property", "House, property or vehicle", (23, 75), (4,), "D4", (1, 4), "Mars", None, None, (4,)),
    ("travel", "Long journey, relocation or living abroad", (18, 70), (9, 12), None, (), "Rahu", None, "Paradesha", (9, 12)),
)
TITLES = tbl({e[0]: e[1] for e in EVENTS})
STRENGTH = tbl({"strong": "Very likely", "good": "Likely", "possible": "Possible"})


def _idx(sign):
    return SIGNS.index(sign)


def _house(sign, asc):
    return (_idx(sign) - _idx(asc)) % 12 + 1


def _sign_of_house(asc, house):
    return SIGNS[(_idx(asc) + house - 1) % 12]


def _sign(chart, body, varga="D1"):
    rec = chart["ascendant"] if body == "ASC" else chart["planets"][body]
    return rec["sign"] if varga == "D1" else rec["vargas"][varga]


def arudha(chart, house):
    """Arudha pada of a birth-chart house: as far from the house lord as the lord is from the house. If that falls in
    the house itself or the 7th from it, the 10th from there is taken (textbook ch. 9)."""
    asc = _sign(chart, "ASC")
    start = _idx(_sign_of_house(asc, house))
    lord_at = _idx(_sign(chart, SIGN_LORD[SIGNS[start]]))
    pada = (lord_at + (lord_at - start)) % 12
    if (pada - start) % 12 in (0, 6):
        pada = (pada + 9) % 12
    return SIGNS[pada]


def _karakas(chart):
    degrees = {p: chart["planets"][p]["degree_in_sign"] for p in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")}
    ranked = compute_chara_karakas(degrees)
    return {a: get_karaka(ranked, a)["planet"] for a in ("AmK", "PK", "DK")}


def links(chart, lord, event, karakas=None):
    """(score, [reason]) for how strongly the dasa lord `lord` is tied to `event` (a row of EVENTS)."""
    key, _t, _ages, houses, varga, varga_houses, natural, chara, _saham, _yh = event
    karakas = karakas or _karakas(chart)
    score, why = 0, []
    for chart_name, wanted in (("D1", houses), (varga, varga_houses)):
        if not chart_name:
            continue
        asc = _sign(chart, "ASC", chart_name)
        here = _sign(chart, lord, chart_name)
        for h in wanted:
            target = _sign_of_house(asc, h)
            main = not (chart_name != "D1" and h == 1)          # the divisional ascendant counts for less than the house
            if SIGN_LORD[target] == lord:
                score += 3 if main else 2
                why.append(tr("rules house {0} of {1}", h, chart_name))
            if here == target:
                score += 2 if main else 1
                why.append(tr("sits in house {0} of {1}", h, chart_name))
            elif main and (_idx(target) - _idx(here)) % 12 + 1 in _ASPECTS[lord]:
                score += 1
                why.append(tr("aspects house {0} of {1}", h, chart_name))
    # the lord of the event's house: joined or aspected by this dasa lord
    target_lord = SIGN_LORD[_sign_of_house(_sign(chart, "ASC"), houses[0])]
    if target_lord != lord:
        a, b = _sign(chart, lord), _sign(chart, target_lord)
        if a == b or (_idx(b) - _idx(a)) % 12 + 1 in _ASPECTS[lord]:
            score += 1
            why.append(tr("joins or aspects {0}, lord of house {1}", tx(target_lord), houses[0]))
    if natural == lord:
        score += 2
        why.append(tr("is the natural significator of this event"))
    if chara and karakas[chara] == lord:
        score += 2
        why.append(tr("is your {0} (Jaimini significator)", chara))
    if key == "marriage":
        upapada = arudha(chart, 12)
        if SIGN_LORD[upapada] == lord:
            score += 2
            why.append(tr("rules the Upapada ({0})", tx(upapada)))
    return score, why


def _touches(chart, planet, sign, houses):
    """House numbers among `houses` that `planet`, transiting `sign`, occupies or aspects (directly or via the lord)."""
    asc = _sign(chart, "ASC")
    reached = {SIGNS[(_idx(sign) + n - 1) % 12] for n in (1,) + _ASPECTS[planet]}
    out = []
    for h in houses:
        target = _sign_of_house(asc, h)
        if target in reached or _sign(chart, SIGN_LORD[target]) in reached:
            out.append(h)
    return out


class _Cache:
    """Transit positions and yearly charts are reused across the many periods that are scored."""
    def __init__(self, chart):
        self.chart, self.sky, self.years = chart, {}, {}

    def transit(self, when):
        key = (when.year, when.month, when.day)
        if key not in self.sky:
            self.sky[key] = transits.gochara_now(self.chart, when)
        return self.sky[key]

    def year_of(self, when):
        """(varsha year, yearly chart, muntha sign) of the birthday year containing `when`."""
        year = when.year
        if varshaphal.return_moment(self.chart, year) > when:
            year -= 1
        if year not in self.years:
            v = varshaphal.varsha_chart(self.chart, year)
            birth_year = int(self.chart["birth_input"]["birth_date"][:4])
            muntha = varshaphal.muntha(self.chart, v, year - birth_year)["sign"]
            self.years[year] = (v, {s["name"]: s for s in tajika.sahams(v)}, muntha)
        return (year,) + self.years[year]


def _transit_score(chart, event, sky):
    houses = event[3]
    score, why = 0, []
    jup = _touches(chart, "Jupiter", sky["Jupiter"]["sign"], houses)
    sat = _touches(chart, "Saturn", sky["Saturn"]["sign"], houses)
    for planet, hit, points in (("Jupiter", jup, 4), ("Saturn", sat, 3)):
        if hit:
            score += points
            why.append(tr("{0} in {1} occupies or aspects house {2} or its lord", tx(planet), tx(sky[planet]["sign"]),
                          ", ".join(str(h) for h in hit)))
    points = chart["ashtakavarga"]["sarvashtakavarga"][sky["Jupiter"]["sign"]]
    if points >= 30:
        score += 1
    elif points < 25:
        score -= 1
    why.append(tr("Ashtakvarga points of Jupiter's sign: {0} (30 or more helps, under 25 is weak)", points))
    return score, why, bool(jup or sat)


def _yearly_score(event, cache, when):
    """Does the yearly chart of that birthday year agree? (score, reason or None, varsha year)"""
    _k, _t, _ages, _h, _v, _vh, _n, _c, saham, yearly_houses = event
    year, v, sahams, muntha = cache.year_of(when)
    pl = v["planets"]
    asc = v["ascendant"]["sign"]
    asc_lord = SIGN_LORD[asc]
    score, found = 0, []
    for h in yearly_houses:
        lord = SIGN_LORD[_sign_of_house(asc, h)]
        if tajika.ithasala(pl, asc_lord, lord):
            score += 2
            found.append(tr("Ithasala (applying aspect) between the year's ascendant lord {0} and lord of house {1}, {2}",
                            tx(asc_lord), h, tx(lord)))
            break
    s = sahams.get(saham) if saham else None
    if s and s["verdict"] == "supported":
        score += 2
        found.append(tr("{0} Saham is in {1} and well supported", saham, tx(s["sign"])))
    elif s and s["house"] in yearly_houses + (1,):
        score += 1
        found.append(tr("{0} Saham falls in house {1} of the yearly chart", saham, s["house"]))
    if s:                                                    # the Saham's own lord linking up, as in the book's example 1
        partners = [x for x in (_n, asc_lord) if x and x != s["lord"]]
        partner = next((x for x in partners if x in tajika.SEVEN and tajika.ithasala(pl, s["lord"], x)), None)
        if partner:
            score += 2
            found.append(tr("lord of {0} Saham, {1}, has an Ithasala with {2}", saham, tx(s["lord"]), tx(partner)))
    if _house(muntha, asc) in yearly_houses:
        score += 1
        found.append(tr("Muntha falls in house {0} of the yearly chart", _house(muntha, asc)))
    return score, ("; ".join(found) if found else None), year


def _when(v):
    return transits._naive_utc(transits._asdt(v))


def _periods(chart, start, end):
    """Every third-level period overlapping [start, end) as (maha lord, antar lord, pratyantar lord, from, to).

    Dates are counted with 360-day (savana) dasa years, which the textbook's examples use (section 16.2), so they run
    a little ahead of the app's main dasha tables, which use 365.25-day years."""
    born = _birth_moment(chart)
    savana = lambda v: born + (_when(v) - born) * (360.0 / dasha.DAYS_PER_YEAR)
    for maha in chart["dasha"]["timeline"]:
        for antar in maha["antardashas"]:
            a = {"lord": antar["lord"], "start": savana(antar["start"]), "end": savana(antar["end"])}
            if a["end"] <= start or a["start"] >= end:
                continue
            for p in dasha.compute_pratyantardashas(a):
                if p["end"] > start and p["start"] < end:
                    yield maha["lord"], a["lord"], p["lord"], max(p["start"], start), min(p["end"], end)


def _birth_date(chart):
    return _dt.datetime.fromisoformat(str(chart["birth_input"]["birth_date"]))


def _birth_moment(chart):
    bi, tz = chart["birth_input"], chart["resolved_location"]["tz_name"]
    local = _dt.datetime.fromisoformat(f"{bi['birth_date']}T{bi['birth_time_local']}")
    return local.replace(tzinfo=zoneinfo.ZoneInfo(tz)).astimezone(_dt.timezone.utc).replace(tzinfo=None)


def windows(chart, event, start=None, years=HORIZON_YEARS, cache=None, limit=MAX_WINDOWS):
    """The best (at most `limit`; None for all) date ranges for `event`, in date order. Each is
    {"start", "end", "years", "age", "strength", "score", "steps": [(heading, text)]}."""
    start = start or _dt.datetime.combine(_dt.date.today(), _dt.time())
    born = _birth_date(chart)
    first_age, last_age = event[2]
    low = max(start, born + _dt.timedelta(days=365.25 * first_age))
    high = min(start + _dt.timedelta(days=365.25 * years), born + _dt.timedelta(days=365.25 * (last_age + 1)))
    if low >= high:
        return []
    cache = cache or _Cache(chart)
    karakas = _karakas(chart)
    linked = {p: links(chart, p, event, karakas) for p in _ASPECTS}
    best = {}                                                # one candidate per sub-period
    for maha, antar, praty, a, b in _periods(chart, low, high):
        m, an, pr = (min(linked[p][0], 8) for p in (maha, antar, praty))
        if an < 2 and not (m >= 3 and pr >= 3):              # the dasa itself has to point to the event
            continue
        period = 2 * an + m + 1.5 * pr
        if period < 9 or (b - a).days < 20:
            continue
        mid = a + (b - a) / 2
        t_score, t_why, activated = _transit_score(chart, event, cache.transit(mid))
        if not activated:
            continue
        rough = period + 1.5 * t_score
        key = (maha, antar)
        best.setdefault(key, []).append((rough, a, b, mid, maha, antar, praty, t_score, t_why))
    found = []
    for candidates in best.values():
        scored = []
        for rough, a, b, mid, maha, antar, praty, t_score, t_why in sorted(candidates, key=lambda c: -c[0])[:3]:
            y_score, y_why, year = _yearly_score(event, cache, mid)
            scored.append((rough + 1.5 * y_score, a, b, maha, antar, praty, t_why, y_score, y_why, year))
        scored.sort(key=lambda c: (-c[0], c[1]))
        found.append(scored[0])
    found.sort(key=lambda c: (-c[0], c[1]))
    out = []
    for total, a, b, maha, antar, praty, t_why, y_score, y_why, year in found[:limit]:
        steps = []
        for label, lord in ((tx("Main period"), maha), (tx("Sub-period"), antar), (tx("Third-level period"), praty)):
            why = linked[lord][1]
            steps.append((label, tr("{0}: {1}", tx(lord), "; ".join(why) if why else tx("no direct link to this event"))))
        steps.append((tx("Transits"), "; ".join(t_why)))
        steps.append((tx("Yearly chart"), tr("{0}-{1}: {2}", year, year + 1,
                                              y_why if y_why else tx("no extra confirmation for this event"))))
        strength = "strong" if total >= 37 and y_score >= 2 else "good" if total >= 27 else "possible"
        label_years = str(a.year) if a.year == b.year else f"{a.year}-{b.year}"
        out.append({"start": a, "end": b, "years": label_years, "age": int((a - born).days // 365.25), "strength": strength,
                    "score": round(total, 1), "steps": steps})
    out.sort(key=lambda w: w["start"])
    return out


def life_events(chart, start=None, years=HORIZON_YEARS):
    """[{key, title, windows}] for every event whose usual age range overlaps the coming `years`."""
    cache = _Cache(chart)
    born = _birth_date(chart)
    now = start or _dt.datetime.combine(_dt.date.today(), _dt.time())
    age = (now - born).days / 365.25
    out = []
    for event in EVENTS:
        if age > event[2][1] + 1 or age + years < event[2][0]:
            continue
        out.append({"key": event[0], "title": event[1], "windows": windows(chart, event, now, years, cache)})
    return out


_RANK = {"possible": 1, "good": 2, "strong": 3}


def year_table(chart, start=None, ahead=HORIZON_YEARS):
    """Every calendar year from birth to `ahead` years from now: [{"year", "age", "periods", "chances"}].

    "chances" is [(event title, strength)] for the events a window falls in that year, strongest first. It is None for
    years in which no event is inside its usual ages (childhood), because those are not judged at all."""
    now = start or _dt.datetime.combine(_dt.date.today(), _dt.time())
    born = _birth_date(chart)
    last = now.year + ahead
    cache, found, rated = _Cache(chart), {}, set()
    for event in EVENTS:
        first_age, last_age = event[2]
        low = born + _dt.timedelta(days=365.25 * first_age)
        high = born + _dt.timedelta(days=365.25 * (last_age + 1))
        rated.update(range(low.year, min(high.year, last) + 1))
        for w in windows(chart, event, born, last + 1 - born.year, cache, limit=None):
            for year in range(w["start"].year, min(w["end"].year, last) + 1):
                cell = found.setdefault(year, {})
                if _RANK[w["strength"]] > _RANK.get(cell.get(event[1]), 0):
                    cell[event[1]] = w["strength"]
    rows = []
    for year in range(born.year, last + 1):
        lords = []
        running = transits._running_dasha(chart, max(_dt.datetime(year, 7, 1), _birth_moment(chart)))
        if running:
            lords = [running["mahadasha"], running["antardasha"]]
        chances = sorted(found.get(year, {}).items(), key=lambda kv: -_RANK[kv[1]]) if year in rated else None
        rows.append({"year": year, "age": year - born.year, "periods": lords, "chances": chances})
    return rows


def chances_text(chances):
    if chances is None:
        return tx("Childhood or outside the usual ages: not judged")
    if not chances:
        return tx("Nothing stands out")
    return "; ".join(tr("{0}: {1}", tx(title), STRENGTH[strength]) for title, strength in chances)


YEARS_NOTE = ("Each year since your birth, with the planet periods running then (main / sub) and how strongly the method "
              "points to each event. Past years let you compare it with what really happened.")


def date_range(w):
    return tr("{0:%d %b %Y} to {1:%d %b %Y}", w["start"], w["end"])


METHOD = ("How the years are found, in simple words. Your life runs in planet periods: long ones, shorter ones inside "
          "them, and still shorter ones inside those. An event is picked out when (1) the planets running those periods "
          "are connected with it in your birth chart and in the special chart for that subject, (2) Jupiter or Saturn, the "
          "two big slow planets, are touching that part of your chart at the time, and (3) the chart for that birthday "
          "year agrees. The more of these agree, the stronger the word used. The method follows the worked examples in "
          "a standard textbook; its period dates differ by some months from the app's main tables, and its "
          "author notes that such predictions can be wrong.")
CAUTION = ("These are periods when the factors agree, not promises. If an event does not apply to you (for example you are "
           "already married, or do not plan children), skip it. A birth time that is a few minutes out can move the dates. "
           "Lifespan and illness are never predicted.")


def events_text(chart, start=None, years=HORIZON_YEARS, name=""):
    """The whole section as report text: years first, then the calculation for each window."""
    lines = [tr("--- Major life events: likely years and the calculation ---"), tx(METHOD)]
    for event in life_events(chart, start, years):
        lines.append("")
        lines.append(tr("--- {0} ---", tx(event["title"])))
        if not event["windows"]:
            lines.append(tr("No period in the next {0} years meets all the conditions. That is not a 'no': it only means this "
                            "method does not single out a date.", years))
            continue
        for n, w in enumerate(event["windows"], 1):
            lines.append("")
            lines.append(tr("Window {0}: {1} ({2}), age {3}. Strength: {4}.", n, w["years"], date_range(w), w["age"],
                            STRENGTH[w["strength"]]))
            for i, (label, text) in enumerate(w["steps"], 1):
                lines.append(tr("{0}. {1} - {2}", i, label, text))
    lines.append("")
    lines.append(tr("--- Year by year since birth ---"))
    lines.append(tx(YEARS_NOTE))
    for row in year_table(chart, start, years):
        lines.append(tr("{0} (age {1}), {2} - {3}", row["year"], row["age"], " / ".join(tx(l) for l in row["periods"]),
                        chances_text(row["chances"])))
    lines.append("")
    lines.append(tx(CAUTION))
    return "\n\n".join(x for x in lines if x)          # one paragraph per line, so the screen keeps each step separate

"""merge_chatgpt_kb.py - folds the ChatGPT knowledge-base export (Nov 2026) into the app's live KB.

    python tools/merge_chatgpt_kb.py "D:/ChatGPT_Codex/Puzzle/parashari_knowledge_base"

The export (534 records, all self-marked "unverified", 338 with no effects text) covers the same seven categories as
engine/kb. The live KB's effects text is richer and owner-reviewed, so it is NEVER replaced. What the merge does:

  every matched record    adds a `cross_check` block: what was compared, the result, and the export's own
                          confidence and cited texts (an audit trail for the owner's review)
  planet_in_sign          adds `sign_lord_relationship` (friend / neutral / enemy / own, BPHS natural friendship of the
                          planet toward the sign's lord) - recomputed here, not copied
  nakshatra               adds `nature` (Dhruva / Chara / Ugra / Mishra / Kshipra / Mridu / Tikshna, recomputed here) and
                          fixes three span typos the comparison found (03 19' -> 03 20', 23 19' -> 23 20')
  classical_yogas         adds YOGA-25..YOGA-67 (tools/chatgpt_new_yogas.py) and a cross_check on YOGA-01..24

Safe to run twice: every step is idempotent.
"""
import json
import os
import sys

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB = os.path.join(APP, "engine", "kb")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chatgpt_new_yogas import NEW_YOGAS  # noqa: E402

SOURCE = "ChatGPT KB export, 8 Nov 2026 (parashari_knowledge_base)"

# BPHS ch.3 naisargika maitri (natural friendship) - the app's own table in engine/maitri.py.
sys.path.insert(0, os.path.join(APP, "engine"))
from maitri import NATURAL_FRIENDSHIP  # noqa: E402

FRIENDS = {p: set(r["friends"]) for p, r in NATURAL_FRIENDSHIP.items()}
ENEMIES = {p: set(r["enemies"]) for p, r in NATURAL_FRIENDSHIP.items()}
NAK_NATURE = {
    "Dhruva (fixed)": ["Rohini", "Uttara Phalguni", "Uttara Ashadha", "Uttara Bhadrapada"],
    "Chara (movable)": ["Punarvasu", "Swati", "Shravana", "Dhanishtha", "Shatabhisha"],
    "Ugra (fierce)": ["Bharani", "Magha", "Purva Phalguni", "Purva Ashadha", "Purva Bhadrapada"],
    "Mishra (mixed)": ["Krittika", "Vishakha"],
    "Kshipra (swift)": ["Ashwini", "Pushya", "Hasta"],
    "Mridu (soft)": ["Mrigashira", "Chitra", "Anuradha", "Revati"],
    "Tikshna (sharp)": ["Ardra", "Ashlesha", "Jyeshtha", "Mula"],
}
SPAN_FIXES = {"03°19'": "03°20'", "23°19'": "23°20'"}
# GPT yoga -> live yoga for the 14 the two lists share, with any difference in the formation rule.
YOGA_PAIRS = {
    "YOGA-01": ("GPT-YOGA-12", "agrees (Jupiter in a kendra from the Moon); the export notes a fuller BPHS form that "
                               "also allows a kendra from the lagna and asks for benefic influence"),
    "YOGA-02": ("GPT-YOGA-01", "agrees"), "YOGA-03": ("GPT-YOGA-02", "agrees"), "YOGA-04": ("GPT-YOGA-03", "agrees"),
    "YOGA-05": ("GPT-YOGA-04", "agrees"), "YOGA-06": ("GPT-YOGA-05", "agrees"),
    "YOGA-07": ("GPT-YOGA-18", "agrees; the export accepts only MUTUAL aspect between the two lords, the app also "
                               "accepts a one-way aspect"),
    "YOGA-08": ("GPT-YOGA-19", "different scope: the export catalogues 2nd/11th lord links with the 5th/9th lords "
                               "(the app's 'extended' variant); the app keeps its pinned 2nd-11th definition"),
    "YOGA-11": ("GPT-YOGA-23", "agrees"), "YOGA-12": ("GPT-YOGA-24", "agrees"), "YOGA-13": ("GPT-YOGA-25", "agrees"),
    "YOGA-14": ("GPT-YOGA-14", "agrees (conjunction); the export records mutual aspect as an unverified extension"),
    "YOGA-16": ("GPT-YOGA-16", "agrees in core (benefic in the 10th from lagna or Moon); the export's version is "
                               "narrower (Jupiter or Venus only)"),
    "YOGA-17": ("GPT-YOGA-15", "variant: the export needs Mercury, Jupiter AND Venus all within the 6th-8th from the "
                               "Moon; the app needs each of the 6th, 7th and 8th to hold a benefic"),
}


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(name, data):
    path = os.path.join(KB, name + ".json")
    trailing = open(path, encoding="utf-8").read().endswith("\n")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, indent=2, ensure_ascii=False) + ("\n" if trailing else ""))


def cross(gpt, checked, result):
    out = {"source": SOURCE, "checked": checked, "result": result}
    if gpt is not None:
        out["chatgpt_confidence"] = gpt.get("confidence")
        texts = [s["text"] for s in gpt.get("classical_sources") or [] if s.get("text")]
        if texts:
            out["chatgpt_cited_texts"] = texts
        out["chatgpt_had_effects_text"] = bool(gpt.get("effects"))
        if gpt.get("variants"):
            out["chatgpt_variants"] = [v.get("view") for v in gpt["variants"] if v.get("view")]
    return out


def relationship(planet, lord):
    if planet in ("Rahu", "Ketu"):
        return "not classical (lunar nodes)"
    if planet == lord:
        return "own"
    return "friend" if lord in FRIENDS[planet] else "enemy" if lord in ENEMIES[planet] else "neutral"


def main(gpt_dir):
    cat = lambda n: {x["id"]: x for x in load(os.path.join(gpt_dir, "categories", n + ".json"))["items"]}
    report = []

    # ---- planet_in_house: structure only (the export's text is generic; live text kept)
    live, gpt = load(os.path.join(KB, "planet_in_house.json")), cat("planet_in_house")
    for it in live["items"]:
        g = gpt.get(it["id"])
        ok = g and g["planet"] == it["planet"] and g["house"] == it["house"]
        it["cross_check"] = cross(g, ["planet", "house"], "match" if ok else "MISMATCH")
        report.append(("planet_in_house", it["id"], it["cross_check"]["result"]))
    save("planet_in_house", live)

    # ---- planet_in_sign: dignity, sign lord, natural relationship to sign lord
    live, gpt = load(os.path.join(KB, "planet_in_sign.json")), cat("planet_in_sign")
    for it in live["items"]:
        g = gpt.get(it["id"])
        lord = it["sign_ruler"].split(" ")[0]
        it["sign_lord_relationship"] = relationship(it["planet"], lord)
        notes = []
        if g["sign_lord"] != lord:
            notes.append("sign lord differs")
        gd, ld = g["dignity"], it["dignity"].lower()
        core = {"own": "own sign", "exalted": "exalted", "debilitated": "debilitated", "disputed": "see dignity_note"}
        if gd in core and core[gd] not in ld:
            notes.append(f"dignity: export says {gd}")
        if gd in ("friend", "enemy", "neutral") and gd != it["sign_lord_relationship"]:
            notes.append(f"friendship: export says {gd}")
        it["cross_check"] = cross(g, ["dignity", "sign lord", "natural friendship with sign lord"],
                                  "match" if not notes else "; ".join(notes))
        report.append(("planet_in_sign", it["id"], it["cross_check"]["result"]))
    live["sign_lord_relationship_note"] = (
        "sign_lord_relationship = the planet's BPHS natural (naisargika) friendship toward the lord of the sign it "
        "occupies: own / friend / neutral / enemy. Added Nov 2026 after the ChatGPT KB cross-check, which labelled "
        "non-dignified placements this way; recomputed from the BPHS table, it matched the export in all 84 cases.")
    save("planet_in_sign", live)

    # ---- house_lord_placement: relative-house arithmetic
    live, gpt = load(os.path.join(KB, "house_lord_placement.json")), cat("house_lord_placement")
    for it in live["items"]:
        g = gpt.get(it["id"])
        rel = (it["placed_in_house"] - it["lord_of_house"]) % 12 + 1
        ok = g and g["relation_of_placed_house_from_lord_house"] == it["relation_of_placed_house_from_lord_house"] == rel
        it["cross_check"] = cross(g, ["lord", "placement", "relative house"], "match" if ok else "MISMATCH")
        report.append(("house_lord_placement", it["id"], it["cross_check"]["result"]))
    save("house_lord_placement", live)

    # ---- dashas
    live, gpt = load(os.path.join(KB, "vimshottari_mahadasha.json")), cat("vimshottari_mahadasha")
    for it in live["items"]:
        g = gpt.get(it["id"])
        ok = g and g["years"] == it["duration_years"]
        it["cross_check"] = cross(g, ["planet", "years"], "match" if ok else "MISMATCH")
        report.append(("vimshottari_mahadasha", it["id"], it["cross_check"]["result"]))
    save("vimshottari_mahadasha", live)
    live, gpt = load(os.path.join(KB, "vimshottari_antardasha.json")), cat("vimshottari_antardasha")
    for it in live["items"]:
        g = gpt.get(it["id"])
        it["cross_check"] = cross(g, ["mahadasha lord", "antardasha lord"], "match" if g else "MISSING in export")
        report.append(("vimshottari_antardasha", it["id"], it["cross_check"]["result"]))
    save("vimshottari_antardasha", live)

    # ---- nakshatra (export ids are NK-01..27, live ids are NK-ASW...; joined on order/index)
    live = load(os.path.join(KB, "nakshatra.json"))
    gpt_list = load(os.path.join(gpt_dir, "categories", "nakshatra.json"))["items"]
    nature = {n: k for k, v in NAK_NATURE.items() for n in v}
    for it in live["items"]:
        g = gpt_list[it["index"] - 1]
        notes = []
        if g["lord"] != it["ruling_planet"]:
            notes.append(f"lord: export says {g['lord']}")
        if g["gana"].split()[0][:4].lower() != it["gana"].split()[0][:4].lower():
            notes.append(f"gana: export says {g['gana']}")
        for bad, good in SPAN_FIXES.items():
            if bad in it["degrees_span"]:
                it["degrees_span"] = it["degrees_span"].replace(bad, good)
                notes.append(f"span end corrected {bad} -> {good} (found by the cross-check)")
        prior = (it.get("cross_check") or {}).get("result", "")
        if "corrected" in prior and not notes:   # a re-run keeps the record of the fix made the first time
            notes.append(prior.split("; nature")[0])
        it["nature"] = nature[g["name"]]   # export names, joined by index (live spells some differently)
        if g["nature"].split()[0].strip(":") not in it["nature"]:
            notes.append(f"nature: export says {g['nature']}")
        it["cross_check"] = cross(g, ["ruling planet", "gana", "degree span", "nature", "pada navamsa signs"],
                                  "; ".join(notes) or "match")
        report.append(("nakshatra", it["id"], it["cross_check"]["result"]))
    save("nakshatra", live)

    # ---- classical_yogas
    live, gpt = load(os.path.join(KB, "classical_yogas.json")), cat("classical_yogas")
    have = {it["id"] for it in live["items"]}
    for it in live["items"]:
        if it["id"] in YOGA_PAIRS:
            gid, result = YOGA_PAIRS[it["id"]]
            it["cross_check"] = cross(gpt[gid], ["formation rule"], result)
            it["cross_check"]["chatgpt_id"] = gid
        elif int(it["id"].split("-")[1]) <= 24:
            it["cross_check"] = {"source": SOURCE, "checked": ["formation rule"],
                                 "result": "not in the export's 57-yoga list"}
        if int(it["id"].split("-")[1]) <= 24:
            it.setdefault("nature", "challenging" if "dosha" in it["yoga_type"].lower() else "supportive")
    for yid, gid, name, ytype, nat, formation, effects, cautions, keywords in NEW_YOGAS:
        if yid in have:
            continue
        g = gpt[gid]
        entry = {
            "id": yid, "category": "classical_yogas", "tradition": "Parashari", "name": name, "yoga_type": ytype,
            "nature": nat, "formation": formation, "effects": effects, "strength_modifiers_and_cautions": cautions,
            "keywords": keywords, "status": "unverified", "verified": False,
            "cross_check": dict(cross(g, ["formation rule"], "formation taken from the export and checked against "
                                          "BPHS; effects written fresh (the export's were blank or hedged)"),
                                chatgpt_id=gid),
        }
        live["items"].append(entry)
        report.append(("classical_yogas", yid, "added"))
    live["items"].sort(key=lambda x: int(x["id"].split("-")[1]))
    live["total_items"] = len(live["items"])
    live["chatgpt_merge"] = {
        "performed": "2026-11-08",
        "source": SOURCE,
        "added": "YOGA-25..YOGA-67: 3 Chandra yogas, 3 Surya yogas, Budha-Aditya, Dharma-Karmadhipati, the 3 "
                 "Parivartana classes and the 32 BPHS Nabhasa yogas (3 Ashraya, 2 Dala, 20 Akriti, 7 Sankhya)",
        "status": "YOGA-25..67 are unverified until the owner reviews them; YOGA-01..24 keep their verified status",
        "nature_field": "every yoga now has nature = supportive / mixed / challenging (YOGA-01..24 derived from "
                        "yoga_type; dosha-type ones are challenging)",
    }
    save("classical_yogas", live)
    return report


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    rows = main(sys.argv[1])
    bad = [r for r in rows if r[2] not in ("match", "added")]
    print(f"{len(rows)} records processed, {sum(r[2] == 'added' for r in rows)} added, {len(bad)} with notes:")
    for r in bad:
        print("  ", *r)

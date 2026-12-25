"""The 43 yogas the ChatGPT knowledge-base export (Nov 2026, review/yoga_formation_list.json) adds to the app's
original 24. Used by tools/merge_chatgpt_kb.py to write YOGA-25 .. YOGA-67 into engine/kb/classical_yogas.json.

Formation rules: taken from the ChatGPT export (its detector-style predicates), checked against BPHS ch.12 (Nabhasa
yogas), ch.37-38 (Chandra / Surya yogas) and Phaladeepika ch.6 (the three kinds of sign exchange).
Effects: the ChatGPT export left 28 of these blank and wrote the rest as hedged meta-commentary, so the effects
below are fresh plain-language paraphrases of the classical (BPHS / Phaladeepika) descriptions, written in the
same register as the original 24. App policy is kept: no lifespan, longevity or children predictions.
All 43 are status "unverified" until the owner reviews them, exactly like the other Nov 2026 additions.

Tuple: (id, gpt_id, name, yoga_type, nature, formation, effects, cautions, keywords)
nature: "supportive" | "mixed" | "challenging"  (learn.py and the Yogas screen use it to group the yogas)
"""

NABHASA_NOTE = ("Nabhasa yogas describe the overall shape of the chart. BPHS says their results are felt throughout "
                "life rather than only in one planet's period, but they are a background pattern: read them together "
                "with the houses, lords and dashas. Only the seven visible planets count; Rahu and Ketu are ignored.")
STRICT_NOTE = ("This app uses the strict reading: the seven planets occupy exactly these houses, each listed house "
               "holding at least one planet.")
SANKHYA_NOTE = ("A Sankhya (number) yoga only counts when no other Nabhasa yoga (Ashraya, Dala or Akriti) is formed - "
                "the app then reports it as superseded.")
SURYA_NOTE = ("The Moon, Rahu and Ketu do not count. Mercury and Venus never stray far from the Sun, so these "
              "yogas are common; their weight depends on which planet forms them and its dignity. A benefic gives "
              "the smoother form, a malefic a harder-working one, and a deeply combust planet a weaker one.")
CHANDRA_NOTE = ("The Sun, Rahu and Ketu do not count. A waxing, unafflicted Moon gives fuller results, and the planet "
                "forming the yoga colours them: Jupiter adds learning and virtue, Venus comfort and refinement, "
                "Mercury skill with words and trade, Mars enterprise and courage, Saturn slow, hard-won gains.")

NEW_YOGAS = [
    # ---------------------------------------------------------------- Chandra yogas (BPHS ch.37)
    ("YOGA-25", "GPT-YOGA-06", "Sunapha Yoga", "Chandra (lunar) yoga", "supportive",
     "At least one of Mars, Mercury, Jupiter, Venus or Saturn occupies the 2nd house counted from the Moon.",
     "BPHS counts Sunapha among the Moon's supporting yogas: wealth and standing come largely through the native's "
     "own effort and intelligence, the name is respected, and the person becomes self-reliant rather than dependent "
     "on what is inherited.",
     CHANDRA_NOTE + " If a qualifying planet is also in the 12th from the Moon the pair is read as Durudhara.",
     ["Moon", "self-earned wealth", "reputation", "self-reliance"]),
    ("YOGA-26", "GPT-YOGA-07", "Anapha Yoga", "Chandra (lunar) yoga", "supportive",
     "At least one of Mars, Mercury, Jupiter, Venus or Saturn occupies the 12th house counted from the Moon.",
     "Anapha is classically tied to a dignified, well-mannered personality, a good name and the comforts of life, "
     "together with an inner pull toward simplicity and letting go of excess as life matures.",
     CHANDRA_NOTE + " If a qualifying planet is also in the 2nd from the Moon the pair is read as Durudhara.",
     ["Moon", "good conduct", "comfort", "detachment"]),
    ("YOGA-27", "GPT-YOGA-08", "Durudhara Yoga", "Chandra (lunar) yoga", "supportive",
     "At least one of Mars, Mercury, Jupiter, Venus or Saturn occupies the 2nd house from the Moon AND at least one "
     "occupies the 12th house from the Moon.",
     "With the Moon supported on both sides, classical texts describe enjoyment of possessions, comforts and "
     "conveyances, a generous and charitable nature, and freedom from want. It is the clearest classical opposite of "
     "Kemadruma (an isolated Moon).",
     CHANDRA_NOTE + " Malefics on both sides (for example Mars and Saturn) give a more strained, effortful version.",
     ["Moon", "comfort", "generosity", "support"]),
    # ---------------------------------------------------------------- Surya yogas (BPHS ch.38)
    ("YOGA-28", "GPT-YOGA-09", "Vesi Yoga", "Surya (solar) yoga", "supportive",
     "At least one of Mars, Mercury, Jupiter, Venus or Saturn occupies the 2nd house counted from the Sun.",
     "Vesi gives a balanced, truthful outlook, steady effort and a fair measure of comfort and wealth; classical "
     "texts read it as making the native even-minded rather than flamboyant.",
     SURYA_NOTE + " If a qualifying planet is also in the 12th from the Sun the pair is read as Ubhayachari.",
     ["Sun", "truthfulness", "steadiness", "balance"]),
    ("YOGA-29", "GPT-YOGA-10", "Vasi Yoga", "Surya (solar) yoga", "supportive",
     "At least one of Mars, Mercury, Jupiter, Venus or Saturn occupies the 12th house counted from the Sun.",
     "Vasi is associated with skill, generosity, learning and a good reputation, and with being well regarded by "
     "people in authority.",
     SURYA_NOTE + " If a qualifying planet is also in the 2nd from the Sun the pair is read as Ubhayachari.",
     ["Sun", "skill", "generosity", "reputation"]),
    ("YOGA-30", "GPT-YOGA-11", "Ubhayachari Yoga", "Surya (solar) yoga", "supportive",
     "At least one of Mars, Mercury, Jupiter, Venus or Saturn occupies the 2nd house from the Sun AND at least one "
     "occupies the 12th house from the Sun.",
     "With planets on both sides of the Sun the native is classically described as eloquent, well built and "
     "capable, enjoying the standing and comforts of a leader within their own circle.",
     SURYA_NOTE,
     ["Sun", "eloquence", "leadership", "capability"]),
    # ---------------------------------------------------------------- conjunction / raja yogas
    ("YOGA-31", "GPT-YOGA-13", "Budha-Aditya Yoga", "planetary conjunction (also called Nipuna yoga)", "supportive",
     "The Sun and Mercury occupy the same sign.",
     "The Sun and Mercury together sharpen intelligence, practical skill and the ability to explain and organise; "
     "the native is described as clever, capable and well spoken, often respected for knowledge or competence.",
     "Very common: Mercury is never more than about 28 degrees from the Sun, so it shares the Sun's sign in many "
     "charts. The yoga is strongest when Mercury is not combust (more than about 12-14 degrees from the Sun), well "
     "dignified and in a good house; a tightly combust Mercury gives the cleverness with less recognition.",
     ["Sun", "Mercury", "intelligence", "skill", "communication"]),
    ("YOGA-32", "GPT-YOGA-17", "Dharma-Karmadhipati Yoga", "raja yoga", "supportive",
     "The lords of the 9th house (dharma) and the 10th house (karma) are two different planets and are joined by "
     "conjunction in one sign, mutual aspect, or exchange of signs.",
     "BPHS singles out the union of the 9th and 10th lords as one of the strongest raja yogas: fortune and right "
     "action support each other, bringing a rise in status, recognition for one's work and a career that feels "
     "aligned with one's values. Results show most clearly in the periods of the two lords.",
     "Check the other houses the two lords rule (a 9th or 10th lord that also owns the 8th or 12th dilutes the "
     "result), their dignity, combustion and strength in the D10. Where one planet rules both houses (Saturn for a "
     "Taurus ascendant) it is already a yogakaraka; this check looks only for two different planets.",
     ["9th lord", "10th lord", "status", "career", "raja yoga"]),
    # ---------------------------------------------------------------- Parivartana (Phaladeepika ch.6)
    ("YOGA-33", "GPT-YOGA-20", "Maha Parivartana Yoga", "parivartana (sign exchange)", "supportive",
     "Two planets occupy each other's signs, and neither of the two houses involved is the 3rd, 6th, 8th or 12th.",
     "Phaladeepika divides sign exchanges into three kinds; the Maha (great) exchange links two good houses so "
     "closely that each lord acts as if in its own sign. It is associated with prosperity, honour, comforts and "
     "conveyances, the themes of the two houses becoming central and well supported in life.",
     "Results come mainly through the two houses involved and in the periods of the two planets. Exchange lets the "
     "planets behave as if in their own signs, but aspects, conjunctions and their other house ownership still "
     "count.",
     ["exchange", "parivartana", "prosperity", "honour"]),
    ("YOGA-34", "GPT-YOGA-21", "Khala Parivartana Yoga", "parivartana (sign exchange)", "mixed",
     "Two planets occupy each other's signs and one of the houses involved is the 3rd (the other is not the 6th, "
     "8th or 12th).",
     "The exchange runs through the 3rd house of effort, courage and changeable fortune. Classical texts describe an "
     "uneven pattern - good spells alternating with setbacks, and a temperament that can swing between boldness and "
     "rash or harsh speech. Used well it gives self-made progress through initiative.",
     "Judge which good house is tied to the 3rd and the strength of both planets; strong, well-aspected planets "
     "keep the swings mild.",
     ["exchange", "3rd house", "effort", "fluctuating fortune"]),
    ("YOGA-35", "GPT-YOGA-22", "Dainya Parivartana Yoga", "parivartana (sign exchange)", "challenging",
     "Two planets occupy each other's signs and at least one of the houses involved is the 6th, 8th or 12th.",
     "An exchange with a difficult house ties the other house's affairs to obstacles, debts, losses or upheaval; "
     "Phaladeepika describes a troubled mind, opposition and setbacks in the matters of the exchanged houses. When "
     "both houses are difficult ones (the 6th, 8th and 12th lords exchanging among themselves) it can instead act "
     "like a Vipareeta Raja Yoga - gains that arrive through difficulty.",
     "Look at which good house is drawn in and how strong the two planets are; strong, well-aspected planets soften "
     "the result considerably. The pressure is felt most in the periods of the two planets.",
     ["exchange", "dusthana", "obstacles", "upheaval"]),
    # ---------------------------------------------------------------- Nabhasa: Ashraya (BPHS ch.12)
    ("YOGA-36", "GPT-YOGA-26", "Rajju Yoga", "Nabhasa yoga - Ashraya", "mixed",
     "All seven planets (Sun to Saturn) are in movable signs (Aries, Cancer, Libra, Capricorn).",
     "With every planet in a movable sign, life is shaped by movement: fond of travel, often earning or settling away "
     "from the birthplace, attractive and restless. BPHS also notes a sharp, impatient streak that needs restraint.",
     NABHASA_NOTE,
     ["Nabhasa", "movable signs", "travel", "restlessness"]),
    ("YOGA-37", "GPT-YOGA-27", "Musala Yoga", "Nabhasa yoga - Ashraya", "supportive",
     "All seven planets (Sun to Saturn) are in fixed signs (Taurus, Leo, Scorpio, Aquarius).",
     "With every planet in a fixed sign the native is steady and determined; BPHS describes honour, wisdom, wealth "
     "and fame, firmness of purpose and favour from people in power.",
     NABHASA_NOTE,
     ["Nabhasa", "fixed signs", "steadiness", "honour"]),
    ("YOGA-38", "GPT-YOGA-28", "Nala Yoga", "Nabhasa yoga - Ashraya", "mixed",
     "All seven planets (Sun to Saturn) are in dual signs (Gemini, Virgo, Sagittarius, Pisces).",
     "With every planet in a dual sign the native is skilful and resourceful, careful with money, helpful to "
     "relatives and charming; BPHS also mentions an uneven or irregular build.",
     NABHASA_NOTE,
     ["Nabhasa", "dual signs", "skill", "resourcefulness"]),
    # ---------------------------------------------------------------- Nabhasa: Dala
    ("YOGA-39", "GPT-YOGA-29", "Mala Yoga", "Nabhasa yoga - Dala", "supportive",
     "Mercury, Jupiter and Venus occupy three different kendras (1st, 4th, 7th, 10th) and none of the Sun, Mars or "
     "Saturn is in any kendra.",
     "Benefics holding three angles form a garland (mala): BPHS describes a happy life with comforts, good clothes, "
     "food, vehicles and pleasures, and a bright, admired presence.",
     NABHASA_NOTE + " This is a limited reading of the classical rule (the Moon is not judged here).",
     ["Nabhasa", "benefics in kendras", "comfort", "happiness"]),
    ("YOGA-40", "GPT-YOGA-30", "Sarpa Yoga", "Nabhasa yoga - Dala", "challenging",
     "The Sun, Mars and Saturn occupy three different kendras (1st, 4th, 7th, 10th) and none of Mercury, Jupiter or "
     "Venus is in any kendra.",
     "Malefics holding three angles form a serpent (sarpa): BPHS describes a harder life - crooked or harsh dealings, "
     "struggle for comfort and dependence on others. Read it as a chart that has to work harder for ease and must "
     "guard against cruelty of speech. It is not Kalasarpa Yoga.",
     NABHASA_NOTE + " This is a limited reading of the classical rule (the Moon is not judged here).",
     ["Nabhasa", "malefics in kendras", "hardship"]),
    # ---------------------------------------------------------------- Nabhasa: Akriti (shapes)
    ("YOGA-41", "GPT-YOGA-31", "Gada Yoga", "Nabhasa yoga - Akriti", "supportive",
     "All seven planets occupy two successive kendras only: houses 1 and 4, 4 and 7, 7 and 10, or 10 and 1.",
     "Shaped like a mace (gada): BPHS describes constant effort to earn, skill in learning, scriptures and music, "
     "and prosperity in gold, gems and valuables.",
     NABHASA_NOTE + " " + STRICT_NOTE,
     ["Nabhasa", "effort", "learning", "valuables"]),
    ("YOGA-42", "GPT-YOGA-32", "Shakata Yoga (Nabhasa)", "Nabhasa yoga - Akriti", "challenging",
     "All seven planets occupy only the 1st and 7th houses.",
     "Shaped like a cart (shakata): BPHS describes laborious living, earning through vehicles, transport or heavy "
     "work, periods of ill health and few close friends. This is the Nabhasa pattern, different from the Moon-Jupiter "
     "Shakat Yoga (YOGA-18).",
     NABHASA_NOTE + " " + STRICT_NOTE,
     ["Nabhasa", "cart", "labour", "transport"]),
    ("YOGA-43", "GPT-YOGA-33", "Vihaga Yoga", "Nabhasa yoga - Akriti", "mixed",
     "All seven planets occupy only the 4th and 10th houses.",
     "Shaped like a bird (vihaga, also Pakshi): BPHS describes someone fond of roaming who works as a messenger, "
     "agent or go-between, and who is easily drawn into disputes.",
     NABHASA_NOTE + " " + STRICT_NOTE,
     ["Nabhasa", "bird", "travel", "go-between"]),
    ("YOGA-44", "GPT-YOGA-34", "Shringataka Yoga", "Nabhasa yoga - Akriti", "mixed",
     "All seven planets occupy only the trines - the 1st, 5th and 9th houses.",
     "Shaped like a triangle (shringataka): BPHS describes a fighting spirit, fond of contests and arguments, yet "
     "happy, favoured by those in power, wealthy and blessed with a good spouse.",
     NABHASA_NOTE + " " + STRICT_NOTE,
     ["Nabhasa", "trines", "contests", "favour"]),
    ("YOGA-45", "GPT-YOGA-35", "Hala Yoga", "Nabhasa yoga - Akriti", "challenging",
     "All seven planets occupy only one of these trine groups: houses 2, 6 and 10; or 3, 7 and 11; or 4, 8 and 12.",
     "Shaped like a plough (hala): BPHS describes a life of hard, often agricultural or manual work done for others, "
     "a big appetite, modest means and friends who fall away.",
     NABHASA_NOTE + " " + STRICT_NOTE,
     ["Nabhasa", "plough", "labour", "service"]),
    ("YOGA-46", "GPT-YOGA-36", "Vajra Yoga", "Nabhasa yoga - Akriti", "mixed",
     "The benefics (Moon, Mercury, Jupiter, Venus) occupy the 1st and 7th houses and the malefics (Sun, Mars, "
     "Saturn) occupy the 4th and 10th houses.",
     "Shaped like a thunderbolt (vajra): BPHS describes happiness at the start and end of life, valour and good "
     "looks, few desires and modest fortune, with a streak of malice to watch.",
     NABHASA_NOTE + " With Mercury always near the Sun this pattern is astronomically almost impossible; it is kept "
     "for completeness.",
     ["Nabhasa", "thunderbolt", "valour"]),
    ("YOGA-47", "GPT-YOGA-37", "Yava Yoga", "Nabhasa yoga - Akriti", "supportive",
     "The malefics (Sun, Mars, Saturn) occupy the 1st and 7th houses and the benefics (Moon, Mercury, Jupiter, Venus) "
     "occupy the 4th and 10th houses.",
     "Shaped like a barley grain (yava): BPHS describes devotion to vows and good works, happiness and wealth in the "
     "middle part of life, charity and steadiness.",
     NABHASA_NOTE + " With Mercury always near the Sun this pattern is astronomically almost impossible; it is kept "
     "for completeness.",
     ["Nabhasa", "barley", "good works", "charity"]),
    ("YOGA-48", "GPT-YOGA-38", "Kamala Yoga", "Nabhasa yoga - Akriti", "supportive",
     "All seven planets occupy the four kendras (1st, 4th, 7th, 10th), each of the four holding at least one.",
     "Shaped like a lotus (kamala, also Padma): BPHS describes wealth, virtue, fame and purity of character, many "
     "good deeds and a ruler-like standing.",
     NABHASA_NOTE + " " + STRICT_NOTE,
     ["Nabhasa", "lotus", "kendras", "fame", "virtue"]),
    ("YOGA-49", "GPT-YOGA-39", "Vapi Yoga", "Nabhasa yoga - Akriti", "supportive",
     "All seven planets occupy the four panapharas (2nd, 5th, 8th, 11th) or the four apoklimas (3rd, 6th, 9th, "
     "12th), each of the four holding at least one.",
     "Shaped like a well (vapi): BPHS describes the ability to gather and keep wealth, lasting comfort, a pleasing "
     "appearance and a ruler-like standing.",
     NABHASA_NOTE + " " + STRICT_NOTE,
     ["Nabhasa", "well", "savings", "comfort"]),
    ("YOGA-50", "GPT-YOGA-40", "Yupa Yoga", "Nabhasa yoga - Akriti", "supportive",
     "All seven planets occupy the four houses from the ascendant - the 1st, 2nd, 3rd and 4th.",
     "Shaped like a sacrificial post (yupa): BPHS describes spiritual knowledge, devotion to rites and vows, "
     "strength, a good spouse and distinction.",
     NABHASA_NOTE + " " + STRICT_NOTE,
     ["Nabhasa", "spiritual knowledge", "vows", "distinction"]),
    ("YOGA-51", "GPT-YOGA-41", "Shara Yoga", "Nabhasa yoga - Akriti", "challenging",
     "All seven planets occupy the four houses from the 4th - the 4th, 5th, 6th and 7th.",
     "Shaped like an arrow (shara, also Ishu): BPHS ties it to a livelihood connected with weapons, guarding, hunting "
     "or handling animals, with a hard, punitive streak to keep in check.",
     NABHASA_NOTE + " " + STRICT_NOTE,
     ["Nabhasa", "arrow", "guarding", "hardness"]),
    ("YOGA-52", "GPT-YOGA-42", "Shakti Yoga", "Nabhasa yoga - Akriti", "mixed",
     "All seven planets occupy the four houses from the 7th - the 7th, 8th, 9th and 10th.",
     "Shaped like a spear (shakti): BPHS describes difficulty holding on to wealth and a feeling of being unfulfilled, "
     "balanced by steadiness, attractiveness and real capability in conflicts.",
     NABHASA_NOTE + " " + STRICT_NOTE,
     ["Nabhasa", "spear", "steadiness", "struggle"]),
    ("YOGA-53", "GPT-YOGA-43", "Danda Yoga", "Nabhasa yoga - Akriti", "challenging",
     "All seven planets occupy the four houses from the 10th - the 10th, 11th, 12th and 1st.",
     "Shaped like a staff (danda): BPHS describes distance from one's own people, having to serve others for a "
     "living, financial strain and a hard edge to the temperament.",
     NABHASA_NOTE + " " + STRICT_NOTE,
     ["Nabhasa", "staff", "service", "isolation"]),
    ("YOGA-54", "GPT-YOGA-44", "Nauka Yoga", "Nabhasa yoga - Akriti", "mixed",
     "The seven planets occupy the seven houses from the ascendant (1st to 7th), one house each.",
     "Shaped like a boat (nauka): BPHS ties the livelihood to water - shipping, trade over water or water-related "
     "work - with wealth and a known name, but warns of a miserly or unscrupulous streak.",
     NABHASA_NOTE + " " + STRICT_NOTE,
     ["Nabhasa", "boat", "water", "trade"]),
    ("YOGA-55", "GPT-YOGA-45", "Kuta Yoga", "Nabhasa yoga - Akriti", "challenging",
     "The seven planets occupy the seven houses from the 4th (4th to 10th), one house each.",
     "Shaped like a peak or fortress (kuta): BPHS associates it with guarded, enclosed or remote places (forts, "
     "prisons, hills), crafty dealings, untruthfulness and limited means.",
     NABHASA_NOTE + " " + STRICT_NOTE,
     ["Nabhasa", "fortress", "guarded places", "craftiness"]),
    ("YOGA-56", "GPT-YOGA-46", "Chatra Yoga", "Nabhasa yoga - Akriti", "supportive",
     "The seven planets occupy the seven houses from the 7th (7th to 1st), one house each.",
     "Shaped like an umbrella (chatra): BPHS describes someone who shelters their own people, kind and intelligent, "
     "dear to those in power and happy at the beginning and end of life.",
     NABHASA_NOTE + " " + STRICT_NOTE,
     ["Nabhasa", "umbrella", "protection", "kindness"]),
    ("YOGA-57", "GPT-YOGA-47", "Chapa Yoga", "Nabhasa yoga - Akriti", "mixed",
     "The seven planets occupy the seven houses from the 10th (10th to 4th), one house each.",
     "Shaped like a bow (chapa, also Karmuka): BPHS describes a secretive nature, love of wandering in wild places "
     "and mixed fortune that is best in the middle of life, with a warning against dishonesty.",
     NABHASA_NOTE + " " + STRICT_NOTE,
     ["Nabhasa", "bow", "secrecy", "wandering"]),
    ("YOGA-58", "GPT-YOGA-48", "Ardha Chandra Yoga", "Nabhasa yoga - Akriti", "supportive",
     "The seven planets occupy seven consecutive houses, one each, starting from a house that is not a kendra (2nd, "
     "3rd, 5th, 6th, 8th, 9th, 11th or 12th).",
     "Shaped like a half moon (ardha chandra): BPHS describes a leader of forces, strong and handsome, dear to those "
     "in power and adorned with gold, gems and fine things.",
     NABHASA_NOTE + " " + STRICT_NOTE,
     ["Nabhasa", "half moon", "leadership", "splendour"]),
    ("YOGA-59", "GPT-YOGA-49", "Chakra Yoga", "Nabhasa yoga - Akriti", "supportive",
     "All seven planets occupy the six odd houses (1st, 3rd, 5th, 7th, 9th, 11th), each holding at least one.",
     "Shaped like a wheel (chakra): BPHS describes an exceptional rise to authority and respect - one before whom "
     "others bow.",
     NABHASA_NOTE + " " + STRICT_NOTE,
     ["Nabhasa", "wheel", "authority", "respect"]),
    ("YOGA-60", "GPT-YOGA-50", "Samudra Yoga", "Nabhasa yoga - Akriti", "supportive",
     "All seven planets occupy the six even houses (2nd, 4th, 6th, 8th, 10th, 12th), each holding at least one.",
     "Shaped like the ocean (samudra): BPHS describes much wealth and many precious things, enjoyment, lasting "
     "prosperity, a good disposition and popularity.",
     NABHASA_NOTE + " " + STRICT_NOTE,
     ["Nabhasa", "ocean", "wealth", "popularity"]),
    # ---------------------------------------------------------------- Nabhasa: Sankhya (number of signs)
    ("YOGA-61", "GPT-YOGA-51", "Gola Yoga", "Nabhasa yoga - Sankhya", "challenging",
     "The seven planets (Sun to Saturn) all occupy one single sign.",
     "BPHS describes physical strength but struggle with wealth, learning and judgement, and periods of sorrow.",
     NABHASA_NOTE + " " + SANKHYA_NOTE,
     ["Nabhasa", "one sign", "struggle"]),
    ("YOGA-62", "GPT-YOGA-52", "Yuga Yoga", "Nabhasa yoga - Sankhya", "challenging",
     "The seven planets (Sun to Saturn) occupy exactly two signs.",
     "BPHS describes unconventional or heterodox views, money troubles and a feeling of being set apart from "
     "society.",
     NABHASA_NOTE + " " + SANKHYA_NOTE,
     ["Nabhasa", "two signs", "unconventional", "struggle"]),
    ("YOGA-63", "GPT-YOGA-53", "Shula Yoga", "Nabhasa yoga - Sankhya", "challenging",
     "The seven planets (Sun to Saturn) occupy exactly three signs.",
     "BPHS describes a sharp, combative and brave nature, known for courage in contests, but prone to anger, "
     "idleness between efforts and financial strain.",
     NABHASA_NOTE + " " + SANKHYA_NOTE,
     ["Nabhasa", "three signs", "courage", "anger"]),
    ("YOGA-64", "GPT-YOGA-54", "Kedara Yoga", "Nabhasa yoga - Sankhya", "supportive",
     "The seven planets (Sun to Saturn) occupy exactly four signs.",
     "BPHS describes someone useful to many, truthful, happy and prosperous, traditionally through land and "
     "cultivation, though the mind can be changeable.",
     NABHASA_NOTE + " " + SANKHYA_NOTE,
     ["Nabhasa", "four signs", "usefulness", "land"]),
    ("YOGA-65", "GPT-YOGA-55", "Pasha Yoga", "Nabhasa yoga - Sankhya", "mixed",
     "The seven planets (Sun to Saturn) occupy exactly five signs.",
     "BPHS describes a skilled, busy person with many people working under them, but entangled by obligations and "
     "restrictions, and warns against crafty, over-clever speech.",
     NABHASA_NOTE + " " + SANKHYA_NOTE,
     ["Nabhasa", "five signs", "skill", "obligations"]),
    ("YOGA-66", "GPT-YOGA-56", "Dama Yoga", "Nabhasa yoga - Sankhya", "supportive",
     "The seven planets (Sun to Saturn) occupy exactly six signs.",
     "BPHS describes someone who helps others, earns wealth by fair means, becomes well known, courageous and "
     "learned, and owns fine and precious things.",
     NABHASA_NOTE + " " + SANKHYA_NOTE,
     ["Nabhasa", "six signs", "helpfulness", "fair wealth"]),
    ("YOGA-67", "GPT-YOGA-57", "Vina Yoga", "Nabhasa yoga - Sankhya", "supportive",
     "The seven planets (Sun to Saturn) occupy seven different signs.",
     "Named after the vina (also Vallaki): BPHS describes a love of song, dance and music, skill, happiness, wealth "
     "and the ability to lead others.",
     NABHASA_NOTE + " " + SANKHYA_NOTE,
     ["Nabhasa", "seven signs", "music", "skill"]),
]

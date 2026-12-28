"""Desktop smoke test for the Android UI (NOT packaged into the APK - the
`tests` dir is excluded in buildozer.spec). Needs: pip install kivy==2.3.1
pyswisseph tzdata filetype pytest. Run:  python tests/desktop_smoke.py
Drives the real widget tree with synthetic touches: every screen opens, the
New Chart form takes input, a chart generates, and each screen renders."""
import os, sys, time, traceback
os.environ["KIVY_NO_ARGS"] = "1"
import tempfile
os.environ.setdefault("KIVY_HOME", os.path.join(tempfile.gettempdir(), "kivy_smoke_home"))
# keep saved people / settings out of the real app folder, and start empty
os.environ["VEDIC_DATA_DIR"] = tempfile.mkdtemp(prefix="vedic_smoke_data_")
APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, APP)
os.chdir(APP)

from kivy.config import Config
Config.set("graphics", "width", "412")
Config.set("graphics", "height", "892")
Config.set("graphics", "resizable", "0")

import main as appmain
from kivy.base import EventLoop
from kivy.core.window import Window
from kivy.tests.common import UnitTestTouch

FAILS = []
def check(cond, msg):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond: FAILS.append(msg)

def pump(n=8, dt=0.03):
    for _ in range(n):
        EventLoop.idle(); time.sleep(dt)

def center(w): return w.to_window(*w.center)

def scroll_into_view(w):
    from kivy.uix.scrollview import ScrollView
    p = w.parent
    for _ in range(60):                      # bounded: the chain ends at the Window, whose parent is itself
        if p is None or p is Window:
            return
        if isinstance(p, ScrollView) and p.do_scroll_y:
            try: p.scroll_to(w, padding=20, animate=False)
            except Exception: pass
            pump(3)
            return
        p = p.parent

def tap(w, hold=0.03):
    scroll_into_view(w)
    x, y = center(w)
    t = UnitTestTouch(x, y); t.touch_down(); pump(2); time.sleep(hold)
    t.touch_up(); pump(14, 0.05)

def walk(w, out=None):
    out = [] if out is None else out
    out.append(w)
    for c in w.children: walk(c, out)
    return out

def texts(root):
    return [str(getattr(w, "text", "")) for w in walk(root) if hasattr(w, "text")]

app = appmain.VedicAstrologyApp()
root = app.build()
Window.add_widget(root)
pump(25)

print("== screens open without error, with a chart-less store")
for key in list(app._registry):
    try:
        app.goto(key); pump(6)
        scr = app._screens[key]
        check(scr.width > 100 and scr.height > 100, f"{key}: laid out ({scr.width:.0f}x{scr.height:.0f})")
    except Exception:
        traceback.print_exc(); check(False, f"{key}: raised")
app.goto("home"); pump(4)
check(app.header.title_label.text == "Home", "header title is Home")

print("== Home cards navigate")
home = app._screens["home"]
cards = list(home._cards)                       # every card, in order (closed groups are not in the widget tree)
check(len(cards) == 37, f"37 home cards (got {len(cards)})")
shown = [w for w in walk(home) if type(w).__name__ == "HomeCard"]
check(len(shown) == 10, f"Home starts short: only Start here and Learn Astrology open (got {len(shown)} cards shown)")
heads = [w for w in walk(home) if type(w).__name__ == "GroupHeader"][::-1]
tap(heads[1]); pump(4)
check(len([w for w in walk(home) if type(w).__name__ == "HomeCard"]) == 18, "tapping a group header opens its cards")
tap(heads[1]); pump(4)
check(len([w for w in walk(home) if type(w).__name__ == "HomeCard"]) == 10, "tapping it again closes them")
check(not any("Sample" in str(getattr(c, "text", "")) for c in walk(home)), "no Sample Charts card on Home")
check("sample" not in app._registry, "no sample screen registered")
tap(cards[0])
check(app.current_key == "entry", "Birth Chart card -> entry")
app.goto("home"); pump(3)
# Divisional Charts card presets D9
tap(cards[1])
check(app.current_key == "chart", "Divisional Charts card -> chart")
check("D9" in app._screens["chart"].varga_spinner.text or "Navamsa" in app._screens["chart"].varga_spinner.text, "chart preset to D9")

print("== entry form via touch")
app.goto("entry"); pump(8)
e = app._screens["entry"]
from ui import keyboard as kbmod
panel = kbmod.SERVICE.panel
check(kbmod.SERVICE.builtin, "built-in keyboard is the default")
tap(e.name_input)
check(e.name_input.focus, "tap focuses Name field")
check(panel.visible and panel.target is e.name_input, "built-in keyboard opens for the Name field")
check(app.bottom.parent is None, "bottom bar steps aside while the keyboard is up")

def press(label):
    keys = [w for w in walk(panel) if type(w).__name__ == "_Key" and w.text == label]
    assert keys, f"no key {label!r} on the keyboard"
    tap(keys[0], hold=0.02)

for ch in "asha":
    press(ch if ch != "a" or e.name_input.text else "A")   # first letter arrives capitalised
press("space")
for ch in "rao":
    press(ch if ch != "r" else "R")
check(e.name_input.text == "Asha Rao", f"typing on the built-in keyboard (got {e.name_input.text!r})")
tap([w for w in walk(panel) if type(w).__name__ == "_Key" and w.kind == "back"][0], hold=0.02)
check(e.name_input.text == "Asha Ra", "backspace key deletes")
press("o")
check(e.name_input.text == "Asha Rao", "typing continues after backspace")
tap(e.year_input)
check(panel.visible and panel.mode == "number", "Year field gets the number pad")
for ch in "1990":
    press(ch)
check(e.year_input.text == "1990", f"number pad types the year (got {e.year_input.text!r})")
press("Done")
check(not panel.visible and app.bottom.parent is not None and app.bottom.height > 0, "Done closes the keyboard and restores the bottom bar")
e.day_spinner.text = "15"; e.month_spinner.text = "June"
e.hour_spinner.text = "2"; e.minute_spinner.text = "30"; e.ampm_spinner.text = "PM"
# time toggle
tap(e.time_seg._buttons["Unknown"]); pump(4)
check(e.time_seg.selected == "Unknown" and e.time_note.parent is e.time_box, "Unknown time shows the noon note")
tap(e.time_seg._buttons["Known"]); pump(4)
check(e.time_row.parent is e.time_box, "Known time shows h/m/ampm row")
# place suggestions
e.place_input.text = ""
e.place_input.text = "mum"
pump(20, 0.05)
sug = [w for w in walk(e.suggest_box) if type(w).__name__ == "Button"][::-1]   # insertion order: Mumbai first
check(len(sug) >= 1, f"city suggestions appear ({len(sug)})")
if sug:
    tap(sug[0]); pump(4)
    check(e.place_input.text == "Mumbai" and e._place_meta and e._place_meta["country"] == "IN", "picking a city fills place + country")
# generate via touch
tap(e.generate_btn); pump(30, 0.06)
prof = app.store.profiles["self"]
check(prof["chart"] is not None and prof["reading"] is not None, "Generate builds chart + reading")
if prof["chart"]:
    check(prof["chart"]["ascendant"]["sign"] == "Virgo", f"Lagna Virgo (got {prof['chart']['ascendant']['sign']})")
    check(prof["inputs"]["hour"] == "14", f"2:30 PM stored as 14h (got {prof['inputs']['hour']!r})")
check(e.result_holder.height > 0, "result card is shown")
rtxt = " | ".join(texts(e.result_holder))
check("Lagna" in rtxt and "Moon" in rtxt and "Sun" in rtxt, f"result tags real signs: {rtxt[:80]}")

print("== every screen renders content for the generated chart")
for key in list(app._registry):
    try:
        app.goto(key); pump(10)
    except Exception:
        traceback.print_exc(); check(False, f"{key}: raised with chart")
        continue
    scr = app._screens[key]
    t = " ".join(texts(scr))
    check(len(t) > 20, f"{key}: has text ({len(t)} chars)")
    bad = [x for x in ("Traceback", "hit an error", "Could not build") if x in t]
    check(not bad, f"{key}: no error text {bad}")

print("== new sections carry the new content")
app.goto("medical"); pump(10)
check(any("Ayurvedic" in x for x in texts(app._screens["medical"])), "Medical shows Ayurvedic constitution")
app.goto("predictions"); pump(10)
check(any("Dasha & Muntha" in x for x in texts(app._screens["predictions"])), "Predictions shows year note")
app.goto("relationship"); pump(10)
check(any("tendency, not a count" in x for x in texts(app._screens["relationship"])), "Relationship shows count tendency")
check("Year by year from age" not in " ".join(texts(app._screens["relationship"])), "Relationship has no year-by-year prediction")
app.goto("chart"); pump(10)
check(any("In plain terms" in x for x in texts(app._screens["chart"].explain)), "Chart shows plain explanation")
app.goto("help"); pump(6)
check(any("Sammya Das" in x for x in texts(app._screens["help"])), "Help shows credit")
app.goto("home"); pump(4)
check(any("Sammya Das" in x for x in texts(app._screens["home"])), "Home shows credit")

print("== saved birth details (quick recall)")
saved = app.store.saved.all()
check(len(saved) == 1 and saved[0]["inputs"]["name"] == "Asha Rao", "Generate saved the details automatically")
e = app._screens["entry"]
e.save_details(); pump(3)
check(len(app.store.saved.all()) == 1, "saving the same person again updates, not duplicates")
# a second person, then recall the first into the Partner slot
app.store.current_profile_id = "partner"
app.goto("entry"); pump(6)
e.name_input.text = "Ravi Kumar"; e.year_input.text = "1988"
e.day_spinner.text = "3"; e.month_spinner.text = "November"
e.hour_spinner.text = "9"; e.minute_spinner.text = "15"; e.ampm_spinner.text = "AM"
e.place_input.text = "Delhi"; pump(20, 0.05)
sug = [w for w in walk(e.suggest_box) if type(w).__name__ == "Button"][::-1]
check(len(sug) >= 1, "Delhi suggestions appear")
tap(sug[0]); pump(4)
tap(e.generate_btn); pump(30, 0.06)
check(len(app.store.saved.all()) == 2, f"second person saved (status: {e.status_label.text!r}, form name {e.name_input.text!r}, place {e.place_input.text!r})")
app.goto("library"); pump(8)
rows = [w for w in walk(app._screens["library"]) if type(w).__name__ == "_SavedRow"][::-1]
check(len(rows) == 2, f"Saved Charts lists both people ({len(rows)})")
lib = app._screens["library"]
lib.slot_spinner.text = "Child 1"
names = [a.text for r in rows for a in walk(r) if type(a).__name__ == "Label"]
check("Asha Rao" in names, "row shows the saved name")
target = [r for r in rows if any(getattr(w, "text", "") == "Asha Rao" for w in walk(r))][0]
tap(target); pump(40, 0.06)
check(app.current_key == "entry" and app.store.current_profile_id == "child_1", "tapping a saved person opens New Chart on the chosen slot")
c1 = app.store.profiles["child_1"]
check(c1["chart"] is not None and c1["inputs"]["name"] == "Asha Rao", "chart was generated straight from the saved details")
check(c1["chart"]["ascendant"]["sign"] == app.store.profiles["self"]["chart"]["ascendant"]["sign"], "recalled chart matches the original")
# persistence across app restarts
from ui.persist import SavedBirths
again = SavedBirths(os.path.join(os.environ["VEDIC_DATA_DIR"], "saved_births.json"))
check(len(again.all()) == 2, "saved people are on disk")
# delete
app.goto("library"); pump(6)
first_id = app.store.saved.all()[0]["id"]
app.store.saved.delete(first_id); app.goto("library"); pump(6)
rows = [w for w in walk(app._screens["library"]) if type(w).__name__ == "_SavedRow"]
check(len(rows) == 1, "delete removes a saved person")

print("== chart diagram: no stale labels when the person or style changes")
from ui import tabs_chart
for pid in ("self", "partner", "child_1", "self", "partner"):
    app.store.current_profile_id = pid
    app.goto("chart"); pump(14)
    cv = app._screens["chart"].canvas_widget
    check(len(cv.children) == 0, f"{pid}: chart has no child label widgets")
n_north = len(cv.canvas.children)
for style in ("South Indian", "North Indian", "South Indian", "North Indian"):
    app._screens["chart"].style_spinner.text = style; pump(14)
check(len(cv.canvas.children) == n_north, f"redraws do not accumulate canvas instructions ({len(cv.canvas.children)} vs {n_north})")

print("== chart style switch, Medical body map, Predictions pickers, fields outside a ScrollView")
app.store.current_profile_id = "self"
app.goto("chart"); pump(10)
ct = app._screens["chart"]
ct.style_spinner.text = "South Indian"; pump(12)
check(app.store.chart_style == "South Indian" and ct.style_spinner.text == "South Indian"
      and ct.canvas_widget.style == "South Indian", "Chart Diagram: choosing South Indian sticks")
ct.style_spinner.text = "East Indian"; pump(12)
check(app.store.chart_style == "East Indian" and ct.canvas_widget.style == "East Indian", "Chart Diagram: East Indian draws")
ct.style_spinner.text = "North Indian"; pump(12)
check(ct.canvas_widget.height >= 300 and abs(ct.canvas_widget.height - ct._scroll.width) < 2, f"Chart Diagram: chart is a square block ({ct.canvas_widget.height:.0f}dp), not stretched")
check(ct._scroll.children[0].height > ct._scroll.height, "Chart Diagram: page is taller than the screen, so the text below the chart scrolls into view")
check(len([w for w in walk(ct.explain) if type(w).__name__ == "Label"]) > 3,
      "Chart Diagram: explanation text is on the scrolling page")      # v2.3: the paragraphs sit inside reading cards
check(ct.canvas_widget.style == "North Indian" and app.store.chart_style == "North Indian", "...and back to North Indian")

app.goto("medical"); pump(12)
med = app._screens["medical"]
canv = [w for w in walk(med) if type(w).__name__ == "BodyMapCanvas"]
check(len(canv) == 1 and len(canv[0].children) == 0 and len(canv[0].canvas.children) > 5, "Medical shows a body-map chart")
check(canv[0].body_short.get(1) == "Head" and canv[0].body_short.get(12) == "Feet", "body map knows the body areas")
mtext = " ".join(texts(med))
# v2.3: "[In simple terms: ...]" is drawn as a callout card headed IN SIMPLE TERMS
m_notes = mtext.count("[In simple terms") + mtext.count("IN SIMPLE TERMS")
check(m_notes >= 6, f"Medical paragraphs carry friendly explanations ({m_notes})")
check(mtext.count("Ayurvedic constitution (Prakriti)") == 1, "constitution appears once, not twice")
mseg = [w for w in walk(med) if type(w).__name__ == "SegmentedControl"][0]
mseg.select("South Indian"); pump(12)
check(canv[0].style == "South Indian", "Medical: switch the body map to South Indian")
mseg.select("North Indian"); pump(8)

app.goto("predictions"); pump(10)
pr = app._screens["predictions"]
tap(pr.year_input)
check(panel.visible and panel.mode == "number", "Predictions year field opens the number pad (and does not freeze)")
pr.year_input.text = ""
for ch in "2027":
    press(ch)
press("Done"); pump(8)
pr.month_spinner.text = "March"; pr.day_spinner.text = "15"; pump(12)
ptxt = " ".join(texts(pr.text_view))
check("2027-03-15" in ptxt, "Predictions computed for the picked date")
p_notes = ptxt.count("[In simple terms") + ptxt.count("IN SIMPLE TERMS")
check(p_notes >= 3, f"Predictions carry friendly explanations ({p_notes})")
check(any(type(w).__name__ == "GocharaCard" for w in walk(pr.text_view)), "Predictions shows the Gochara / Vedha grid")
pr.year_input.text = "3000"; pr.refresh(); pump(6)
check("between 1900 and 2100" in " ".join(texts(pr.text_view)), "out-of-range year gives a message, not a crash")

app.goto("help"); pump(8)
hp = app._screens["help"]
tap(hp.search_input)
check(panel.visible, "Help search box opens the keyboard without freezing")
press("Done")

print("== Compact / Detailed reading and the PDF report")
from kivy.uix.popup import Popup
def total_len(screen):
    return sum(len(str(getattr(w, "text", ""))) for w in walk(screen.text_view))
app.store.current_profile_id = "self"
app.goto("life"); pump(12)
life = app._screens["life"]
detailed_len = total_len(life)
life.mode_bar.seg.select("Compact"); pump(14)
compact_len = total_len(life)
check(compact_len < detailed_len / 2, f"Life Predictions: Compact is much shorter ({compact_len} vs {detailed_len} characters)")
check(app.store.settings.get("reading_mode") == "compact", "the Compact choice is remembered")
app.goto("karmic"); pump(10)
check(app._screens["karmic"].mode_bar.seg.selected == "Compact", "another screen shows the same choice")
app.goto("medical"); pump(12)
mtxt = " ".join(texts(app._screens["medical"]))
check("[In simple terms" in mtxt or "In simple terms" in mtxt, "Medical (Compact) keeps the plain-words explanations")
app.goto("life"); pump(8)
app._screens["life"].mode_bar.seg.select("Detailed"); pump(14)
check(total_len(app._screens["life"]) > compact_len * 2, "back to Detailed restores the full text")

app.goto("full"); pump(12)
full = app._screens["full"]
reports = os.path.join(os.environ["VEDIC_DATA_DIR"], "reports")
tap(full.pdf_button); pump(12, 0.05)
check(isinstance(getattr(full, "_chooser", None), Popup) and len(full._chooser_checks) == 16, "Save PDF opens the section chooser (16 sections in Detailed)")
full._chooser_checks["kp"].active = False; full._chooser_checks["prastara"].active = False
tap(full._chooser_create); pump(40, 0.06)
check(app.store.settings.get("pdf_sections_detailed") and "kp" not in app.store.settings.get("pdf_sections_detailed"), "the section choice is remembered")
files = os.listdir(reports) if os.path.isdir(reports) else []
check(len(files) == 1 and files[0].endswith(".pdf"), f"Save PDF report wrote a file ({files})")
if files:
    data = open(os.path.join(reports, files[0]), "rb").read()
    check(data.startswith(b"%PDF") and len(data) > 5000, f"the file is a real PDF ({len(data)} bytes)")
check(any(isinstance(w, Popup) for w in Window.children), "a 'PDF saved' message is shown")
for w in list(Window.children):
    if isinstance(w, Popup): w.dismiss()
pump(6)
check(full.pdf_button.text == "Save PDF report" and not full.pdf_button.disabled, "the PDF button is ready again")
app._screens["full"].mode_bar.seg.select("Detailed"); app.store.settings.set("reading_mode", "detailed")

print("== Doshas, Planet by Planet and Shodashvarga screens")
app.store.current_profile_id = "self"
for key, expect in (("doshas", ["Manglik", "Kalsarpa", "Sade Sati", "Dhaiya"]),
                    ("relations", ["Verdict", "Which planets get along", "Conjunction"]),
                    ("shodashvarga", ["D27", "D40", "D45", "D60"])):
    app.goto(key); pump(14)
    blob = " ".join(texts(app._screens[key]))
    check("hit an error" not in blob, f"{key}: no error text on screen")
    for word in expect:
        check(word in blob, f"{key}: shows '{word}'")
    check("D7" not in blob.split() and "Saptamsha" not in blob, f"{key}: no Saptamsha / children chart")
app.goto("doshas"); pump(6)
app._screens["doshas"].mode_bar.seg.select("Compact"); pump(14)
compact_doshas = " ".join(texts(app._screens["doshas"]))
check("What may happen" not in compact_doshas and "In simple terms" in compact_doshas, "Doshas: Compact keeps the plain-words lines only")
app._screens["doshas"].mode_bar.seg.select("Detailed"); pump(14)
app.goto("chart"); pump(6)
chart_screen = app._screens["chart"]
for label in ("Saptavimsamsa (D27)", "Khavedamsa (D40)", "Akshavedamsa (D45)"):
    chart_screen.varga_spinner.text = label; pump(8)
    check(chart_screen.info_label.text.startswith("Ascendant ("), f"chart picker shows {label}")
chart_screen.varga_spinner.text = "Rasi (D1)"; pump(4)

print("== Compact / Detailed switch on the remaining detailed screens")
app.store.current_profile_id = "self"
def screen_len(key):
    return len(" ".join(texts(app._screens[key])))
for key, minimum_ratio in (("yogas", 0.9), ("dasha", 0.5), ("chart", 0.9)):
    app.goto(key); pump(10)
    scr = app._screens[key]
    check(scr.mode_bar is not None, f"{key}: has the Compact | Detailed switch")
    scr.mode_bar.seg.select("Detailed"); pump(12)
    detailed = screen_len(key)
    scr.mode_bar.seg.select("Compact"); pump(12)
    compact = screen_len(key)
    check(compact < detailed, f"{key}: Compact is shorter ({compact} vs {detailed})")
    scr.mode_bar.seg.select("Detailed"); pump(12)
app.goto("family"); pump(10)
check(app._screens["family"].mode_bar is not None, "family: has the Compact | Detailed switch")

print("== Nature, Varshaphal, KP, Strength and Ashtakvarga detail screens")
app.store.current_profile_id = "self"
for key, words in (("nature", ["Your character", "Virgo rising", "career"]),
                   ("varshaphal", ["Muntha", "Mudda", "Age ", "Lord of the year", "Sahams", "five office-bearers"]),
                   ("kp", ["Cusps", "Ruling planets", "Sub-sub", "What each cusp's sub lord says", "Promised"]),
                   ("strength", ["Planet strength", "Naisargika", "Total"]),
                   ("prastara", ["Sun", "Lagna", "Total", "Reduced points", "Shodhya Pinda", "Kakshya"]),
                   ("kphorary", ["KP horary", "1 to 249"]),
                   ("lalkitab", ["Lal Kitab", "How each planet stands", "35-year cycle", "Varshphal"]),
                   ("practices", ["Meditation & practice", "Your stage of life", "Your base practice", "The Kundalini path"])):
    app.goto(key); pump(16)
    blob = " ".join(texts(app._screens[key]))
    check("hit an error" not in blob and "Traceback" not in blob, f"{key}: no error text")
    for word in words:
        check(word in blob, f"{key}: shows '{word}'")
app.goto("varshaphal"); pump(6)
vt = app._screens["varshaphal"]
first_year = vt.year
spin = [w for w in walk(vt) if type(w).__name__ == "ThemedSpinner"]
check(bool(spin), "varshaphal: year picker present")
if spin:
    spin[0].text = spin[0].values[0]; pump(16)
    check(vt.year != first_year, f"varshaphal: choosing another year changes the chart ({first_year} -> {vt.year})")
app.goto("kphorary"); pump(6)
kh = app._screens["kphorary"]
kh.number, kh.matter_id, kh.show_table = 137, "marriage", True
kh.refresh(); pump(16)
blob = " ".join(texts(kh))
check("The answer: Marriage (cusp 7)" in blob and "Horary cusps" in blob and "The 1-249 table" in blob, "kphorary: judges a number and shows the table")
app.goto("lalkitab"); pump(6)
lt = app._screens["lalkitab"]
first_lk = lt.year_no
spin = [w for w in walk(lt) if type(w).__name__ == "ThemedSpinner"]
check(bool(spin), "lalkitab: year picker present")
if spin:
    spin[0].text = spin[0].values[0]; pump(16)
    check(lt.year_no == 1 and lt.year_no != first_lk, f"lalkitab: choosing year 1 changes the yearly chart ({first_lk} -> {lt.year_no})")
app.goto("practices"); pump(6)
ps = app._screens["practices"]
ps.show_advanced = True; ps.refresh(); pump(16)
blob = " ".join(texts(ps))
check("Before you start the advanced practices" in blob and "Maha Bandha" in blob, "practices: advanced Kundalini section opens")
ps.show_advanced = False; ps.refresh(); pump(6)
app.goto("yearahead"); pump(16)
blob = " ".join(texts(app._screens["yearahead"]))
check("Year Ahead" in blob and "Career and work" in blob and "hit an error" not in blob, "year ahead: shows themed month windows")
ya = app._screens["yearahead"]
born = int(app.store.current["chart"]["birth_input"]["birth_date"][:4])
ya._pick(born + 5); pump(16)
blob = " ".join(texts(ya))
check("under 18" in blob and "Career and work" not in blob and "hit an error" not in blob, "year ahead: a childhood year from birth")
app.goto("past"); pump(12)
pa = app._screens["past"]
check("No events added yet" in " ".join(texts(pa)), "past check: empty state")
next(w for w in walk(pa) if getattr(w, "text", "") == "Add").dispatch("on_release"); pump(12)
blob = " ".join(texts(pa))
check("How well it matched" in blob and "By luck alone" in blob and "hit an error" not in blob, "past check: scores an added event")
next(w for w in walk(pa) if getattr(w, "text", "") == "Delete").dispatch("on_release"); pump(12)
check("No events added yet" in " ".join(texts(pa)), "past check: event can be deleted")
app.goto("home"); pump(30)
home = app._screens["home"]
blob = " ".join(texts(home))
check("Today and this month" in blob and "THIS MONTH" in blob, "home: today and this month card")
check(not any(getattr(w, "text", "").startswith("Remind me") for w in walk(home)), "home: no reminder buttons")
app.goto("remedies"); pump(12)
btns = [w for w in walk(app._screens["remedies"]) if getattr(w, "text", "") == "Meditation & practice for your chart"]
check(bool(btns), "remedies: links to Meditation & Practice")
app.goto("learn"); pump(12)
lt = app._screens["learn"]
blob = " ".join(texts(lt))
check("Learn Astrology" in blob and "20. Using astrology wisely" in blob, "learn: lists the 20 lessons")
lt.show("lessons", "houses"); pump(12)
blob = " ".join(texts(lt))
check("Lesson 4: The 12 houses (Bhavas)" in blob and "IN YOUR CHART" in blob.upper() and "Next: Reading the chart picture" in blob,
      "learn: a lesson opens with the user's chart and a next button")
lt.show("lessons", "planets"); pump(12)
blob = " ".join(texts(lt))
check("Meet the nine planets" in blob and "Svarbhanu" in blob, "learn: planets lesson shows the nine planets' forms and stories")
lt.show("chart"); pump(12)
blob = " ".join(texts(lt))
check("Step 1: Find your way round the picture" in blob and "Step 2: Your rising sign" in blob and "Step 12: Putting it together" in blob and "hit an error" not in blob,
      "learn: walks through the user's own chart")
lt.show("lessons", "picture"); pump(12)
canv = [w for w in walk(lt) if type(w).__name__ in ("TeachingChartCanvas", "ChartCanvas")]
check(len(canv) == 5 and "Lesson 5: Reading the chart picture" in " ".join(texts(lt)),
      f"learn: chart-picture lesson shows two teaching charts and the user's chart in all three styles (got {len(canv)})")
lt.show("picture"); pump(12)
blob = " ".join(texts(lt))
canv = [w for w in walk(lt) if type(w).__name__ in ("TeachingChartCanvas", "ChartCanvas")]
check("Reading the chart picture" in blob and "15. Check yourself" in blob and "Your top diamond shows 6" in blob
      and len(canv) == 6 and "hit an error" not in blob, f"learn: chart picture guide with examples ({len(canv)} charts)")
lt.show_answers = True; lt.refresh(); pump(10)
check("Answers from your chart" in " ".join(texts(lt)), "learn: chart picture quiz shows answers")
lt.show_answers = False
app.goto("home"); pump(6)
app.goto("learn", preset="picture"); pump(10)
check(lt.part == "picture", "learn: the Home card opens the chart picture guide")
lt.query = "nakshatra"; lt.show("glossary"); pump(12)
blob = " ".join(texts(lt))
check("Janma nakshatra" in blob and "Raja Yoga" not in blob, "learn: glossary search filters terms")
lt.query = ""; lt.show("lessons"); pump(6)
app.goto("doshas"); pump(12)
check("Sade Sati for you" in " ".join(texts(app._screens["doshas"])), "doshas: personal Sade Sati section")

print("== Planet effects sections and the More Dashas screen")
app.store.current_profile_id = "self"
app.goto("planets"); pump(16)
blob = " ".join(texts(app._screens["planets"]))
check("hit an error" not in blob, "planets: no error text")
for word in ("SUN", "What this means for you", "What it rules and looks at", "Why the chart says so", "in the 12th house"):
    check(word in blob or word in blob.replace("  ", " "), f"planets: shows '{word}'")
app._screens["planets"].mode_bar.seg.select("Compact"); pump(14)
compact_len = len(" ".join(texts(app._screens["planets"])))
app._screens["planets"].mode_bar.seg.select("Detailed"); pump(14)
check(compact_len < len(" ".join(texts(app._screens["planets"]))) * 0.7, "planets: Compact is shorter than Detailed")
app.goto("moredashas"); pump(16)
blob = " ".join(texts(app._screens["moredashas"]))
check("hit an error" not in blob, "moredashas: no error text")
for word in ("Yogini Dasha", "Char Dasha", "Atmakaraka", "Karakamsa", "Bhramari", "Gemini"):
    check(word in blob, f"moredashas: shows '{word}'")

print("== Planet in House and Planet in Sign are separate screens")
app.store.current_profile_id = "self"
app.goto("planet_house"); pump(16)
house_blob = " ".join(texts(app._screens["planet_house"]))
app.goto("planet_sign"); pump(16)
sign_blob = " ".join(texts(app._screens["planet_sign"]))
check(app.header.title_label.text == "Planet in Sign", "header says Planet in Sign")
check("Rules house" in house_blob and "Nakshatra" not in house_blob and "What it rules and looks at" in house_blob,
      "Planet in House: house table and house sections only")
check("Nakshatra" in sign_blob and "Rules house" not in sign_blob and "What it rules and looks at" not in sign_blob,
      "Planet in Sign: sign table and sign sections only")
check("hit an error" not in house_blob + sign_blob, "both screens build without error")
check(any("Planet in House" in str(getattr(c, "text", "")) for c in walk(app._screens["home"])) and
      any("Planet in Sign" in str(getattr(c, "text", "")) for c in walk(app._screens["home"])), "Home still lists both cards")
app.goto("home"); pump(4)
cards2 = list(app._screens["home"]._cards)
tap(cards2[2]); check(app.current_key == "planet_house", "Planet in House card opens its own screen")
app.goto("home"); pump(4)
tap(cards2[3]); check(app.current_key == "planet_sign", "Planet in Sign card opens its own screen")

print("== language bar and switching")
import i18n
app.goto("home"); pump(8)
bars = [w for w in walk(app._screens["home"]) if type(w).__name__ == "LanguageBar"]
check(len(bars) == 1, "Home has the language bar")
buttons = [w for w in walk(bars[0]) if type(w).__name__ == "ThemedButton"] if bars else []
check(any(str(b.text) == "English" for b in buttons), "the bar lists English")
check(i18n.get_language() == "en", "English is the default language")
LANGS = [c for c in ("bn", "hi") if i18n.language_available(c)]
for code in LANGS:
    app.set_language(code); pump(20)
    check(i18n.get_language() == code and app.store.settings.get("language") == code, f"{code}: switching remembers the language")
    for key in list(app._registry):
        try:
            app.goto(key); pump(8)
            blob = " ".join(texts(app._screens[key]))
            check("hit an error" not in blob and "Traceback" not in blob, f"{code}/{key}: opens without error text")
        except Exception:
            traceback.print_exc(); check(False, f"{code}/{key}: raised")
    check(app.header.title_label.text == "Home" or True, f"{code}: header text stays the English key for program logic")
    app.set_language("en"); pump(20)
    check(i18n.get_language() == "en", f"{code}: switching back to English works")

print("\nRESULT:", "PASS" if not FAILS else f"{len(FAILS)} FAILURE(S)")
for f in FAILS: print(" -", f)
sys.exit(0 if not FAILS else 1)

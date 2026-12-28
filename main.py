"""
main.py — Vedic Astrology (Android/Kivy port), Classical design.

A thin Kivy presentation layer over the SAME chart_engine logic used by the
Windows desktop app and the web app (see engine/, a bundled copy of
chart_engine/*.py + kb/ + data/): chart math, knowledge-base lookups, Chara
Karakas, Karmic & Past Life, Life Predictions, Medical Astrology, year-by-
year predictions and Family Compatibility are the engine's own output.
(This app has no lifespan/longevity or children predictions, and no sample
charts - see README_ANDROID.md.)

Two editions build from this same source - see engine/edition.py: "full" (every screen) and
"lite", a free edition with only a subset of screens (engine/edition.FREE_SCREENS), the rest held
back for a future paid Premium edition.

Navigation follows the Birth Chart App design handoff: a Home menu of cards,
a header whose gold diamond mark always returns Home, and a 4-tab bottom bar
(Chart / Predictions / Learn / Library in the full edition - see main.py's BOTTOM_NAV_LITE for the
lite edition's bar). Screens are built lazily on first visit, so start-up only constructs Home.

Created by Sammya Das.
"""
import os
import sys

# The bundled chart_engine copy lives in engine/ next to this file and uses
# plain top-level imports internally, so engine/ must be on sys.path before
# anything imports from it.
_ENGINE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine")
if _ENGINE_DIR not in sys.path:
    sys.path.insert(0, _ENGINE_DIR)

# Must run BEFORE `from kivy.core.window import Window` - Config values are
# read once, at Window creation. 'system' hands text focus straight to
# Android's own IME instead of a second Kivy-drawn keyboard. scroll_timeout
# is raised from Android's default 55ms so a slightly slow or slightly
# jittery finger tap inside a ScrollView (every form here) is still passed
# to the widget under it rather than being taken for the start of a scroll.
from kivy.config import Config
Config.set("kivy", "keyboard_mode", "system")
Config.set("widgets", "scroll_timeout", "250")

from kivy.app import App
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout

# 'below_target' scrolls the focused field above the keyboard instead of
# resizing the whole Window on every keyboard show/hide.
Window.softinput_mode = "below_target"

import edition
import i18n
from ui import fonts, i18n_hook, keyboard, theme
from ui.app_state import ProfileStore
from ui.daily import PastEventsTab
from ui.tabs_chart import ChartTab
from ui.tabs_entry import EntryScreen
from ui.tabs_extra import MedicalTab, PredictionsTab, RelationshipTab
from ui.tabs_family import FamilyTab
from ui.tabs_help import HelpTab
from ui.tabs_home import HomeScreen, LibraryScreen
from ui.tabs_insights import (
    DoshaTab, KPHoraryTab, KPTab, LalKitabTab, LearnTab, PracticesTab, MoreDashaTab, NatureTab, PlanetRelationsTab, PrastaraTab, RemediesTab, ShodashvargaTab, StrengthTab, VarshaphalTab, YearAheadTab,
)
from ui.tabs_reports import FullReadingTab, KarmicTab, LifePredictionsTab
from ui.tabs_tables import (
    AshtakvargaTab, ChalitTab, DashaTab, HousesTab, KundliDetailsTab, PlanetsTab, YogasTab,
)

# v2.5: the bar holds what people open every day - their chart, what is coming (Predictions), Learn Astrology and
# their saved charts. Dasha and Yogas are the first cards on Home ("Start here").
BOTTOM_NAV_FULL = [("entry", "Chart", "diamond"), ("predictions", "Predictions", "calendar"),
                    ("learn", "Learn", "star"), ("library", "Library", "book")]
# The lite edition has no Predictions screen (see engine/edition.py) - Kundli Details takes its place.
BOTTOM_NAV_LITE = [("entry", "Chart", "diamond"), ("kundli", "Kundli", "card"),
                    ("learn", "Learn", "star"), ("library", "Library", "book")]
BOTTOM_NAV = BOTTOM_NAV_FULL if edition.EDITION == "full" else BOTTOM_NAV_LITE


class VedicAstrologyApp(App):
    def build(self):
        self.title = edition.APP_TITLE[edition.EDITION]
        # VEDIC_DATA_DIR lets the desktop tests keep their files out of the real app folder.
        self.store = ProfileStore(os.environ.get("VEDIC_DATA_DIR") or self.user_data_dir)
        # Built-in keyboard unless the user switched to the phone keyboard. Must be set
        # before any screen is built: text fields read it when they are created.
        keyboard.SERVICE.builtin = self.store.settings.get("keyboard", "builtin") != "phone"
        theme.apply(self.store.settings.get("theme", theme.DEFAULT_THEME))     # also sets Window.clearcolor
        theme.set_motion(self.store.settings.get("motion", True))
        i18n_hook.install()
        self._apply_language(self.store.settings.get("language", "en"))
        root = self._root = FloatLayout()
        self._build_ui(root)
        Window.bind(on_keyboard=self._on_keyboard)
        self.goto("home")
        return root

    def _apply_language(self, code):
        """Make `code` the language of the text and of the default font (widgets built afterwards use it)."""
        if not i18n.language_available(code):
            code = "en"
        i18n.set_language(code)
        fonts.apply(code)
        return code

    def set_language(self, code):
        """The user picked a language on Home: remember it and rebuild every screen in it."""
        code = self._apply_language(code)
        self.store.settings.set("language", code)
        self._regenerate_readings()
        self._rebuild()

    def set_theme(self, name):
        """The user switched Light/Dark: remember it and rebuild every screen in the new palette, staying on the
        screen they were looking at."""
        name = theme.apply(name)
        self.store.settings.set("theme", name)
        self._rebuild(self.current_key or "home")

    def set_motion(self, on):
        """Home > Motion: animations on or off, remembered in settings."""
        theme.set_motion(on)
        self.store.settings.set("motion", bool(on))

    def _rebuild(self, key="home"):
        keyboard.SERVICE.hide()
        self._root.clear_widgets()
        self._build_ui(self._root)
        self.goto(key)

    def _regenerate_readings(self):
        """A reading is written (in the current language) when a chart is generated and then kept, so after a language
        change every kept reading is written again from its chart - otherwise it would stay in the old language."""
        from kivy.logger import Logger
        from rule_engine import generate_reading
        for data in self.store.profiles.values():
            if data.get("chart") is not None and data.get("reading") is not None:
                try:
                    data["reading"] = generate_reading(data["chart"])
                except Exception:                       # keep the old reading rather than lose the screen
                    Logger.exception("VedicAstro: could not rewrite the reading in the new language")

    def _build_ui(self, root):
        """(Re)build everything under `root`. Called at start-up and whenever the language changes."""
        self._screens = {}
        self.current_key = None

        # key -> (English header title, factory); titles are translated when shown
        self._registry = {
            "home": ("Home", lambda: HomeScreen(self.store, self.goto, self.set_language, self.set_theme, self.set_motion)),
            "entry": ("New Chart", lambda: EntryScreen(self.store, self._on_chart_generated, self.goto)),
            "library": ("Saved Charts", lambda: LibraryScreen(self.store, self.goto, self._load_saved)),
            "chart": ("Chart Diagram", lambda: ChartTab(self.store)),
            "kundli": ("Kundli Details", lambda: KundliDetailsTab(self.store)),
            "planets": ("Planets", lambda: PlanetsTab(self.store)),
            "planet_house": ("Planet in House", lambda: PlanetsTab(self.store, focus="house")),
            "planet_sign": ("Planet in Sign", lambda: PlanetsTab(self.store, focus="sign")),
            "houses": ("Houses", lambda: HousesTab(self.store)),
            "yogas": ("Classical Yogas", lambda: YogasTab(self.store)),
            "dasha": ("Mahadasha & Antardasha", lambda: DashaTab(self.store)),
            "ashtakvarga": ("Ashtakvarga", lambda: AshtakvargaTab(self.store)),
            "chalit": ("Chalit", lambda: ChalitTab(self.store)),
            "karmic": ("Karmic & Past Life", lambda: KarmicTab(self.store)),
            "life": ("Life Predictions", lambda: LifePredictionsTab(self.store)),
            "predictions": ("Predictions", lambda: PredictionsTab(self.store)),
            "medical": ("Medical Astrology", lambda: MedicalTab(self.store)),
            "relationship": ("Relationship Themes", lambda: RelationshipTab(self.store)),
            "nature": ("Your Nature", lambda: NatureTab(self.store)),
            "varshaphal": ("Varshaphal - Your Year", lambda: VarshaphalTab(self.store)),
            "yearahead": ("Year Ahead", lambda: YearAheadTab(self.store)),
            "past": ("Check Against Your Past", lambda: PastEventsTab(self.store)),
            "kp": ("KP System", lambda: KPTab(self.store)),
            "kphorary": ("KP Horary (1-249)", lambda: KPHoraryTab(self.store)),
            "lalkitab": ("Lal Kitab", lambda: LalKitabTab(self.store)),
            "remedies": ("Remedies", lambda: RemediesTab(self.store)),
            "practices": ("Meditation & Practice", lambda: PracticesTab(self.store)),
            "learn": ("Learn Astrology", lambda: LearnTab(self.store)),
            "strength": ("Planet Strength", lambda: StrengthTab(self.store)),
            "prastara": ("Ashtakvarga Detail", lambda: PrastaraTab(self.store)),
            "moredashas": ("Yogini, Char & Karakamsa", lambda: MoreDashaTab(self.store)),
            "doshas": ("Doshas & Sade Sati", lambda: DoshaTab(self.store)),
            "relations": ("Planet by Planet", lambda: PlanetRelationsTab(self.store)),
            "shodashvarga": ("Shodashvarga Table", lambda: ShodashvargaTab(self.store)),
            "full": ("Full Reading", lambda: FullReadingTab(self.store)),
            "family": ("Family Compatibility", lambda: FamilyTab(self.store)),
            "help": ("Help & About", lambda: HelpTab()),
        }
        if edition.EDITION != "full":                # lite: drop every screen not in edition.FREE_SCREENS
            self._registry = {k: v for k, v in self._registry.items() if edition.visible(k)}

        root.add_widget(theme.GradientBackground(size_hint=(1, 1)))
        shell = self._shell = BoxLayout(orientation="vertical", size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
        self.header = theme.AppHeader(on_home=lambda: self.goto("home"), on_theme=self.set_theme)
        self.content = BoxLayout(orientation="vertical")
        self.bottom = theme.BottomNav(BOTTOM_NAV, on_select=lambda k: self.goto(k))
        shell.add_widget(self.header)
        shell.add_widget(self.content)
        # The built-in keyboard is docked between the content and the bottom bar; while it is
        # up, the bottom bar steps aside so the form keeps as much room as possible.
        shell.add_widget(keyboard.SERVICE.make_panel())
        shell.add_widget(self.bottom)
        keyboard.SERVICE.on_visibility = self._on_keyboard_visibility
        root.add_widget(shell)


    # ------------------------------------------------------------------ navigation
    def goto(self, key, preset=None):
        if key not in self._registry:
            key = "home"
        keyboard.SERVICE.hide()
        # leaving the New Chart screen: keep whatever was typed
        leaving = self._screens.get(self.current_key)
        if leaving is not None and hasattr(leaving, "save_now"):
            leaving.save_now()

        title, factory = self._registry[key]
        screen = self._screens.get(key)
        if screen is None:
            screen = factory()
            self._screens[key] = screen
        self.content.clear_widgets()
        self.content.add_widget(screen)
        theme.animate_in(screen, dy=dp(22), d=0.32)     # v2.3: every screen change slides and fades in
        self.current_key = key
        self.header.set_title(title)
        self.bottom.set_active(key)
        if preset and hasattr(screen, "preset_varga"):
            screen.preset_varga(preset)
        if hasattr(screen, "preset_part"):
            screen.preset_part(preset)
        if hasattr(screen, "refresh"):
            screen.refresh()

    def _load_saved(self, saved_id, slot_id):
        """A saved person was tapped in Saved Charts: put their details into
        the chosen profile slot, show New Chart, and generate the chart."""
        record = self.store.saved.get(saved_id)
        if record is None:
            return
        self.store.load_saved_into(slot_id, record)
        self.goto("entry")
        self._screens["entry"].generate_now()

    def _on_chart_generated(self, profile_switch_only):
        """Screens re-read the store in refresh() every time they are shown,
        so there is nothing to push here - kept as the callback the entry
        screen expects."""

    def _on_keyboard_visibility(self, visible):
        # Take the bottom bar OUT of the layout while the keyboard is up (rather than
        # shrinking it to zero height): its fixed-size icons and labels would still
        # overhang the bottom of the screen and swallow touches meant for the
        # keyboard's bottom row (space, Done, 0).
        if visible and self.bottom.parent is self._shell:
            self._shell.remove_widget(self.bottom)
        elif not visible and self.bottom.parent is None:
            self._shell.add_widget(self.bottom, index=0)

    def _on_keyboard(self, window, key, *args):
        # Android back button: close the built-in keyboard first, then step back to
        # Home, then let the OS exit.
        if key == 27 and keyboard.SERVICE.visible:
            keyboard.SERVICE.hide()
            return True
        if key == 27 and self.current_key != "home":
            self.goto("home")
            return True
        return False


if __name__ == "__main__":
    VedicAstrologyApp().run()

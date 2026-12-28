"""
tabs_home.py — the design's Home menu and Saved Charts (Library) screens.

Home is a 2-column grid of outlined cards. The 8 core cards match the
handoff exactly; the "More readings" section lists this app's other screens
(the design's placeholders are replaced by real content). Saved Charts lists
the birth details saved on this device, for one-tap recall. The credit line
lives at the foot of Home.

In the lite edition (engine/edition.py), _free() drops every card whose screen isn't in
edition.FREE_SCREENS, and a whole group's heading is skipped if that leaves it empty.
"""
from kivy.graphics import Color, Ellipse, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView

import edition
from ui import theme
from ui.app_state import PROFILE_IDS, PROFILE_LABELS
from ui.theme import HomeCard, OutlineBox, ThemedButton, ThemedSpinner
from ui.version import VERSION
from i18n import tr, tx  # noqa: E402 - translation helpers (engine/i18n.py)

CREDIT = "Created by Sammya Das"

# (screen key, title, one-line description, icon, optional preset)
HOME_CORE = [
    ("entry", "Birth Chart", "Generate and view a chart", "diamond", None),
    ("chart", "Divisional Charts", "D9, D10 and more", "grid", "D9"),
    ("planet_house", "Planet in House", "Which life area each planet is in", "house", None),
    ("planet_sign", "Planet in Sign", "How each planet behaves in its sign", "sign", None),
    ("houses", "House Lord Placements", "Lordship analysis", "key", None),
    ("yogas", "Classical Yogas", "Yoga combinations", "rings", None),
    ("dasha", "Mahadasha & Antardasha", "Planetary periods", "clock", None),
    ("library", "Saved Charts", "Your saved birth details", "book", None),
]
HOME_GROUPS = [
    ("LEARN ASTROLOGY", [
        ("learn", "Learn Astrology", "Lessons, your chart, glossary", "star", "lessons"),
        ("learn", "Reading the Chart Picture", "How to read the chart diagram", "diamond", "picture"),
    ]),
    ("CHARTS & TABLES", [
        ("chart", "Chart Diagram", "North, South or East Indian", "diamond", None),
        ("kundli", "Kundli Details", "Key facts & classifications", "card", None),
        ("shodashvarga", "Shodashvarga Table", "All 15 divisional charts", "grid", None),
        ("ashtakvarga", "Ashtakvarga", "Sign-by-sign support", "grid", None),
        ("prastara", "Ashtakvarga Detail", "Reductions, Kakshya, who gives points", "grid", None),
        ("chalit", "Chalit", "Bhava house boundaries", "diamond", None),
        ("kp", "KP System", "Cusps, sub lords and what they say", "grid", None),
        ("kphorary", "KP Horary", "Ask a question with a number 1-249", "help", None),
    ]),
    ("READINGS", [
        ("nature", "Your Nature", "Character, career, hobbies", "star", None),
        ("life", "Life Predictions", "Career, wealth, family", "star", None),
        ("karmic", "Karmic & Past Life", "Old patterns, new direction", "infinity", None),
        ("medical", "Medical Astrology", "Body areas & constitution", "cross", None),
        ("relationship", "Relationship Themes", "Marriage & partnership", "heart", None),
        ("full", "Full Reading", "Everything in one report", "doc", None),
    ]),
    ("TIMING & YEARS", [
        ("yearahead", "Year Ahead", "Which months favour career, money, home", "calendar", None),
        ("moredashas", "More Dashas", "Yogini, Char & Karakamsa", "hourglass", None),
        ("varshaphal", "Varshaphal", "Your year, lord of the year, Sahams", "calendar", None),
        ("lalkitab", "Lal Kitab", "Houses, debts, 35-year cycle, yearly chart", "book", None),
        ("predictions", "Predictions", "Any date, year & transits", "calendar", None),
        ("past", "Check Your Past", "Did the timing match your life?", "clock", None),
    ]),
    ("STRENGTH, DOSHAS & REMEDIES", [
        ("relations", "Planet by Planet", "Good, mixed or needs care?", "gem", None),
        ("strength", "Planet Strength", "How strong is each planet?", "gem", None),
        ("doshas", "Doshas & Sade Sati", "Manglik, Kalsarpa, Saturn", "warn", None),
        ("remedies", "Remedies", "What helps right now", "key", None),
        ("practices", "Meditation & Practice", "Yoga, breath and meditation for your chart", "heart", None),
    ]),
    ("PEOPLE & HELP", [
        ("family", "Family Compatibility", "Partner & child bonds", "people", None),
        ("help", "Help & About", "FAQ and credits", "help", None),
    ]),
]
HOME_MORE = [card for _title, cards in HOME_GROUPS for card in cards]      # flat list of every card in the groups


def _free(cards):
    """`cards` with anything not in this edition's edition.FREE_SCREENS removed (a no-op in the full edition)."""
    return [c for c in cards if edition.visible(c[0])]


class LanguageBar(BoxLayout):
    """A row of language buttons (English plus every language that ships in this build)."""

    def __init__(self, current, on_pick, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(42))
        super().__init__(orientation="horizontal", spacing=dp(8), **kwargs)
        import i18n
        from ui import fonts
        cap = Label(text="Language", font_size="12sp", color=theme.MUTED, size_hint_x=None, width=dp(74), halign="left", valign="middle")
        cap.bind(size=lambda inst, sz: setattr(inst, "text_size", sz))
        self.add_widget(cap)
        for code in i18n.LANGUAGE_CODES:
            if not i18n.language_available(code):
                continue
            button = ThemedButton(text=i18n.native_name(code), variant="primary" if code == current else "secondary", font_size="14sp")
            font = fonts.font_for_language(code)
            if font:
                button.font_name = font                      # draw the language's own name even while the app is in English
            button.bind(on_release=lambda _b, c=code: on_pick(c))
            self.add_widget(button)


class _Hero(ButtonBehavior, theme.HeroCard):
    """The gradient card at the top of Home: a greeting and the current person's chart at a glance (Lagna, Moon
    sign, birth star), or an invitation to make a chart. Tapping it opens the chart (or New Chart)."""

    def __init__(self, store, goto, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(170))
        kwargs.setdefault("padding", (dp(20), dp(18), dp(20), dp(16)))
        kwargs.setdefault("spacing", dp(4))
        super().__init__(orientation="vertical", **kwargs)
        self.store, self.goto = store, goto
        white = theme.HERO_TEXT
        self.kicker = self._label("", "12sp", theme._alpha(white, 0.78), dp(18))
        font = theme.display_font()
        self.title = self._label("", "26sp" if font != "Roboto" else "22sp", white, dp(36), bold=font == "Roboto")
        self.title.font_name = font
        self.line = self._label("", "13sp", theme._alpha(white, 0.88), dp(40), valign="top")
        self.cta = Label(text="", bold=True, font_size="13sp", color=white, size_hint=(None, None), height=dp(34))
        self.cta.bind(texture_size=lambda inst, ts: setattr(inst, "width", ts[0] + dp(32)))
        with self.cta.canvas.before:
            Color(1, 1, 1, 0.18)
            self._cta_bg = RoundedRectangle(radius=[dp(17)])
        self.cta.bind(pos=self._sync_cta, size=self._sync_cta)
        for w in (self.kicker, self.title, self.line, self.cta):
            self.add_widget(w)
        self.bind(on_release=lambda *_: self.goto("chart" if self._has_chart() else "entry"))
        self.update()

    @staticmethod
    def _label(text, size, color, height, bold=False, valign="middle"):
        lbl = Label(text=text, font_size=size, color=color, bold=bold, halign="left", valign=valign,
                    size_hint_y=None, height=height, shorten=True, shorten_from="right")
        lbl.bind(size=lambda inst, sz: setattr(inst, "text_size", sz))
        return lbl

    def _sync_cta(self, *_):
        self._cta_bg.pos, self._cta_bg.size = self.cta.pos, self.cta.size

    def _has_chart(self):
        data = self.store.current
        return data.get("chart") is not None and data.get("reading") is not None

    def update(self):
        import datetime
        hour = datetime.datetime.now().hour
        self.kicker.text = tx("Good morning") if hour < 12 else (tx("Good afternoon") if hour < 17 else tx("Good evening"))
        if self._has_chart():
            data = self.store.current
            chart = data["chart"]
            moon = chart["planets"]["Moon"]
            self.title.text = (data["reading"].get("name") or tx(PROFILE_LABELS[self.store.current_profile_id])).strip()
            self.line.text = "{} {}  ·  {} {}  ·  {}".format(tx("Lagna"), tx(chart["ascendant"]["sign"]), tx("Moon"),
                                                            tx(moon["sign"]), tx(moon.get("nakshatra", "")))
            self.cta.text = tx("Open chart") + "  ›"
        else:
            self.title.text = tx("Create your birth chart")
            self.line.text = tx("Enter your birth date, time and place to begin.")
            self.cta.text = tx("Start") + "  ›"


class _SettingsCard(OutlineBox):
    """Language, Light/Dark and Motion (animations on/off), in one small card on Home."""

    def __init__(self, on_language, on_theme, on_motion=None, **kwargs):
        rows = (on_language is not None) + (on_theme is not None) + (on_motion is not None)
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(24) + rows * dp(44) + (rows - 1) * dp(10))
        kwargs.setdefault("padding", (dp(14), dp(12)))
        kwargs.setdefault("spacing", dp(10))
        super().__init__(orientation="vertical", **kwargs)
        if on_language is not None:
            import i18n
            self.add_widget(LanguageBar(i18n.get_language(), on_language))
        if on_theme is not None:
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(42), spacing=dp(8))
            cap = Label(text="Appearance", font_size="12sp", color=theme.MUTED, size_hint_x=None, width=dp(74),
                        halign="left", valign="middle")
            cap.bind(size=lambda inst, sz: setattr(inst, "text_size", sz))
            row.add_widget(cap)
            seg = theme.SegmentedControl(["Dark", "Light"], selected="Dark" if theme.IS_DARK else "Light",
                                         on_select=lambda opt: on_theme(opt.lower()), pos_hint={"center_y": 0.5})
            row.add_widget(seg)
            row.add_widget(BoxLayout())
            self.add_widget(row)
        if on_motion is not None:
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(42), spacing=dp(8))
            cap = Label(text="Motion", font_size="12sp", color=theme.MUTED, size_hint_x=None, width=dp(74),
                        halign="left", valign="middle")
            cap.bind(size=lambda inst, sz: setattr(inst, "text_size", sz))
            row.add_widget(cap)
            seg = theme.SegmentedControl(["On", "Off"], selected="On" if theme.MOTION else "Off",
                                         on_select=lambda opt: on_motion(opt == "On"), pos_hint={"center_y": 0.5})
            row.add_widget(seg)
            row.add_widget(BoxLayout())
            self.add_widget(row)


class GroupHeader(ButtonBehavior, OutlineBox):
    """A Home group title that opens and closes its cards: accent bar, title, card count and a chevron."""

    def __init__(self, title, count, expanded, tone_index=0, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(48))
        kwargs.setdefault("padding", (dp(12), dp(6), dp(12), dp(6)))
        kwargs.setdefault("spacing", dp(10))
        super().__init__(orientation="horizontal", **kwargs)
        self.add_widget(theme.SectionHeader(None, title, tone_index=tone_index, size_hint_y=1, height=dp(36)))
        n = Label(text=tr('{0} screens', count), font_size="11.5sp", color=theme.MUTED, size_hint_x=None, width=dp(80),
                  halign="right", valign="middle")
        n.bind(size=lambda inst, sz: setattr(inst, "text_size", sz))
        self.add_widget(n)
        self.chevron = theme.LineIcon("chevron_down" if expanded else "chevron", size_dp=18, pos_hint={"center_y": 0.5})
        self.add_widget(self.chevron)

    def set_expanded(self, expanded):
        self.chevron.set_icon("chevron_down" if expanded else "chevron")


class HomeScreen(BoxLayout):
    # Groups shown open the first time Home is built; the rest are one tap away, which keeps Home short.
    OPEN_AT_START = {"LEARN ASTROLOGY"}

    def __init__(self, store, goto, on_language=None, on_theme=None, on_motion=None, **kwargs):
        super().__init__(orientation="vertical", **kwargs)
        self.goto = goto
        scroll = ScrollView(do_scroll_x=False, bar_width=dp(3))
        body = BoxLayout(orientation="vertical", size_hint_y=None, padding=(dp(16), dp(4), dp(16), dp(24)),
                         spacing=dp(14))
        body.bind(minimum_height=body.setter("height"))
        scroll.add_widget(body)
        self.add_widget(scroll)
        self._cards = []

        self.hero = _Hero(store, goto)
        body.add_widget(self.hero)
        self.today = None
        if edition.visible("past"):           # the daily card and past check are Premium-only
            from ui.daily import TodayCard
            self.today = TodayCard(store)
            body.add_widget(self.today)
        sub_text = (tx("Your birth-chart engine and classical interpretive library.") if edition.EDITION == "full" else
                    tx("Compact edition: generate your chart, every divisional-chart diagram, and planet/house "
                       "placements - fully offline. Yogas, dashas, the full readings, doshas & remedies and family "
                       "compatibility are in the Premium edition."))
        sub = Label(text=sub_text, font_size="13sp", color=theme.MUTED, halign="left", valign="top",
                    size_hint_y=None, height=dp(22))
        # grow with the wrapped text (the compact edition's note is several lines, longer still in Bengali)
        sub.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)),
                 texture_size=lambda inst, ts: setattr(inst, "height", max(dp(22), ts[1])))
        body.add_widget(sub)
        if on_language is not None or on_theme is not None or on_motion is not None:
            body.add_widget(_SettingsCard(on_language, on_theme, on_motion))
        body.add_widget(theme.SectionHeader(None, "Start here"))
        body.add_widget(self._grid(_free(HOME_CORE)))

        self._body = body
        for number, (title, cards) in enumerate(HOME_GROUPS):
            cards = _free(cards)
            if not cards:                          # this whole group is Premium-only in this edition
                continue
            expanded = title in self.OPEN_AT_START
            grid = self._grid(cards, number)
            header = GroupHeader(title, len(cards), expanded, tone_index=number)
            header.bind(on_release=lambda h, g=grid: self._toggle(h, g))
            body.add_widget(header)
            if expanded:
                body.add_widget(grid)

        credit = Label(text=tr('{0}  -  version {1}', CREDIT, VERSION), font_size="12sp", color=theme.MUTED, italic=True,
                       size_hint_y=None, height=dp(44))
        body.add_widget(credit)

    def _toggle(self, header, grid):
        """Open or close one group; its cards appear right under its header."""
        if grid.parent is self._body:
            self._body.remove_widget(grid)
            header.set_expanded(False)
        else:
            self._body.add_widget(grid, index=self._body.children.index(header))
            header.set_expanded(True)
            theme.stagger([c for c in grid.children[::-1]][:8], step=0.03, start=0.02)

    def _grid(self, items, tone_index=None):
        rows = (len(items) + 1) // 2
        grid = GridLayout(cols=2, spacing=dp(12), size_hint_y=None, height=rows * dp(118) + (rows - 1) * dp(12))
        for key, title, desc, icon, preset in items:
            card = HomeCard(icon, title, desc, on_press_cb=lambda k=key, p=preset: self.goto(k, preset=p),
                            tone_index=len(grid.children) + (tone_index or 0))
            grid.add_widget(card)
            self._cards.append(card)
        return grid

    def refresh(self):
        self.hero.update()
        if self.today is not None:
            self.today.update()
        # v2.3: the first cards drift in one after another (the screen itself already slides in)
        theme.stagger(self._cards[:8], step=0.04, start=0.08)


_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
           "October", "November", "December"]


def describe_birth(inp):
    """'June 15, 1990 · 2:30 PM · Mumbai' for a saved person's inputs."""
    try:
        text = tr('{0} {1}, {2}', _MONTHS[int(inp['month']) - 1], int(inp['day']), inp['year'])
    except (KeyError, ValueError, IndexError, TypeError):
        return "Incomplete details"
    if inp.get("time_known") == "no":
        text += tx(" · time unknown")
    elif str(inp.get("hour", "")).isdigit():
        hh, mm = int(inp["hour"]), int(inp.get("minute") or 0)
        text += f" · {hh % 12 or 12}:{mm:02d} {'PM' if hh >= 12 else 'AM'}"
    place = (inp.get("place") or "").strip()
    if place:
        text += f" · {place}"
    elif inp.get("use_manual_coords"):
        text += tx(" · exact coordinates")
    return text


class _SavedRow(ButtonBehavior, OutlineBox):
    """One saved person: avatar initial, name, birth summary, and a Delete
    button. Tapping anywhere else on the row loads them."""

    def __init__(self, initial, name, summary, on_delete, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(64))
        kwargs.setdefault("padding", (dp(12), dp(10), dp(8), dp(10)))
        kwargs.setdefault("spacing", dp(10))
        super().__init__(orientation="horizontal", **kwargs)
        av = Label(text=initial, bold=True, font_size="15sp", size_hint=(None, None), size=(dp(40), dp(40)),
                   pos_hint={"center_y": 0.5}, color=theme.ON_ACCENT)
        with av.canvas.before:
            Color(*theme.ACCENT)
            self._disc = Ellipse(pos=av.pos, size=av.size)
        av.bind(pos=lambda inst, _v: setattr(self._disc, "pos", inst.pos),
                size=lambda inst, _v: setattr(self._disc, "size", inst.size))
        self.add_widget(av)
        col = BoxLayout(orientation="vertical")
        n = Label(text=name, bold=True, font_size="15sp", halign="left", valign="bottom", shorten=True,
                  shorten_from="right")
        n.bind(size=lambda inst, sz: setattr(inst, "text_size", sz))
        s = Label(text=summary, font_size="11sp", color=theme.MUTED, halign="left", valign="top", shorten=True,
                  shorten_from="right")
        s.bind(size=lambda inst, sz: setattr(inst, "text_size", sz))
        col.add_widget(n)
        col.add_widget(s)
        self.add_widget(col)
        delete = ThemedButton(text="Delete", variant="ghost", size_hint=(None, None), size=(dp(64), dp(32)),
                              font_size="12sp", pos_hint={"center_y": 0.5})
        delete.bind(on_release=lambda *_: on_delete())
        self.add_widget(delete)
        self.bind(state=lambda inst, st: inst.set_accent(st == "down"))


class LibraryScreen(BoxLayout):
    """Saved Charts: the birth details saved on this device, newest first.
    Tapping a person loads them into the chosen profile slot and generates
    their chart straight away."""

    def __init__(self, store, goto, on_load, **kwargs):
        super().__init__(orientation="vertical", **kwargs)
        self.store = store
        self.goto = goto
        self.on_load = on_load

        bar = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(84), spacing=dp(6),
                        padding=(dp(18), dp(10), dp(18), dp(4)))
        hint = Label(text=tx("Tap a person to load them and generate their chart."), font_size="12.5sp",
                     color=theme.MUTED, halign="left", valign="middle", size_hint_y=None, height=dp(20))
        hint.bind(size=lambda inst, sz: setattr(inst, "text_size", sz))
        bar.add_widget(hint)
        row = BoxLayout(orientation="horizontal", spacing=dp(8), size_hint_y=None, height=dp(40))
        cap = Label(text="Load into", font_size="12.5sp", color=theme.INK_SOFT, size_hint=(None, 1),
                    width=dp(70), halign="left", valign="middle")
        cap.bind(size=lambda inst, sz: setattr(inst, "text_size", sz))
        self.slot_spinner = ThemedSpinner(text=PROFILE_LABELS["self"], values=[PROFILE_LABELS[p] for p in PROFILE_IDS])
        row.add_widget(cap)
        row.add_widget(self.slot_spinner)
        bar.add_widget(row)
        self.add_widget(bar)

        scroll = ScrollView(do_scroll_x=False, bar_width=dp(3))
        self.body = BoxLayout(orientation="vertical", size_hint_y=None, padding=(dp(18), dp(8), dp(18), dp(20)),
                              spacing=dp(10))
        self.body.bind(minimum_height=self.body.setter("height"))
        scroll.add_widget(self.body)
        self.add_widget(scroll)

    def _slot_id(self):
        for pid in PROFILE_IDS:
            if PROFILE_LABELS[pid] == self.slot_spinner.text:
                return pid
        return self.store.current_profile_id

    def refresh(self):
        self.slot_spinner.text = PROFILE_LABELS[self.store.current_profile_id]
        self.body.clear_widgets()
        people = self.store.saved.all()
        if not people:
            empty = Label(text=tx("No saved birth details yet.\n\nGenerate a chart on the New Chart screen and its "
                               "details are saved here automatically, ready to load in one tap."),
                          font_size="13sp", color=theme.MUTED, halign="left", valign="top", size_hint_y=None,
                          height=dp(120))
            empty.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
            self.body.add_widget(empty)
            return
        for item in people:
            inp = item["inputs"]
            name = (inp.get("name") or "").strip() or "Unnamed"
            row = _SavedRow(name[:1].upper(), name, describe_birth(inp),
                            on_delete=lambda i=item["id"], n=name: self._confirm_delete(i, n))
            row.bind(on_release=lambda inst, i=item["id"]: self.on_load(i, self._slot_id()))
            self.body.add_widget(row)

    def _confirm_delete(self, saved_id, name):
        content = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(12))
        msg = Label(text=tr('Remove {0} from your saved birth details?', name), halign="center", valign="middle")
        msg.bind(size=lambda inst, sz: setattr(inst, "text_size", sz))
        content.add_widget(msg)
        buttons = BoxLayout(orientation="horizontal", spacing=dp(10), size_hint_y=None, height=dp(46))
        popup = Popup(title="Delete saved details", content=content, size_hint=(0.86, None), height=dp(220))
        cancel = ThemedButton(text="Cancel", variant="secondary")
        cancel.bind(on_release=popup.dismiss)
        confirm = ThemedButton(text="Delete", variant="primary")

        def _do(*_):
            self.store.saved.delete(saved_id)
            popup.dismiss()
            self.refresh()

        confirm.bind(on_release=_do)
        buttons.add_widget(cancel)
        buttons.add_widget(confirm)
        content.add_widget(buttons)
        popup.open()

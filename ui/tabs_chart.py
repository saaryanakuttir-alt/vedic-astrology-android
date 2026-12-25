"""
tabs_chart.py — the Chart Diagram tab: North Indian (diamond), South
Indian (4x4 grid) or East Indian (3x3 with split corners) chart, any of the 12 vargas, for whichever profile is
currently selected. All the actual layout math is chart_geometry.py (pure,
already unit-tested, GUI-independent) — this file just draws it with Kivy
graphics instructions instead of gui_app.py's tkinter Canvas calls.
"""
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
import os

from kivy.uix.label import Label
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, Line, Quad, Rectangle, Triangle
from kivy.metrics import dp, sp
from kivy.clock import Clock

import chart_geometry as cg
from astrology_tables import SIGN_ABBR
from panchanga import SIGNS
from ui import reading_mode, theme
from ui.reading_mode import ReadingModeBar
from ui.widgets import CaptionLabel, FlowText, LongText
from ui.theme import ThemedSpinner as Spinner
from i18n import tr, tx  # noqa: E402 - translation helpers (engine/i18n.py)

CHART_STYLES = ["North Indian", "South Indian", "East Indian"]

# One-letter font (only U+0950, cut from Noto Sans Devanagari, SIL OFL) for the East Indian centre box.
OM_FONT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts", "OmSymbol.ttf")


def _east_colors():
    """(planet, ascendant) colours: the traditional red and violet, lightened on the dark theme."""
    dark = sum(theme.SURFACE[:3]) < 1.5
    return ((1.0, 0.45, 0.42, 1), (0.74, 0.62, 1.0, 1)) if dark else ((0.74, 0.10, 0.10, 1), (0.40, 0.18, 0.72, 1))


VARGA_CHOICES = [
    ("Rasi (D1)", "D1"), ("Hora (D2)", "D2"), ("Drekkana (D3)", "D3"),
    ("Chaturthamsa (D4)", "D4"), ("Navamsa (D9)", "D9"),
    ("Dasamsa (D10)", "D10"), ("Dwadasamsa (D12)", "D12"), ("Shodasamsa (D16)", "D16"),
    ("Vimsamsa (D20)", "D20"), ("Chaturvimsamsa (D24)", "D24"),
    ("Saptavimsamsa (D27)", "D27"), ("Trimsamsa (D30)", "D30"), ("Khavedamsa (D40)", "D40"),
    ("Akshavedamsa (D45)", "D45"), ("Shashtiamsa (D60)", "D60"),
]


def _sign_number(sign_name):
    return SIGNS.index(sign_name) + 1


def _abbr_sign(sign_name):
    return SIGN_ABBR.get(sign_name, sign_name[:3])


class ChartCanvas(Widget):
    """Draws one chart (North, South or East Indian) using ONLY canvas instructions:
    lines, fills and text textures inside a single canvas that is cleared and
    rebuilt on every redraw.

    Earlier versions put every sign number and planet name in a Label WIDGET
    created inside a `with self.canvas.before:` block. Kivy quietly registers
    anything created inside a `with canvas:` block into that canvas, so each
    Label's own canvas was added to `canvas.before` as well as to the widget's
    canvas; the next `canvas.before.clear()` then detached those canvases from
    their real parent, `remove_widget()` could no longer find them, and every
    redraw left the previous chart's 24 labels on screen forever. Redrawing the
    SAME chart hid it (old and new sat exactly on top of each other); choosing
    a different person or style showed two charts overlapped. With no child
    widgets there is nothing to leak: `canvas.clear()` removes it all.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.chart = None
        self.varga_key = "D1"
        self.style = "North Indian"
        self._redraw_scheduled = False
        self._textures = {}
        # size and pos are separate properties that a layout pass often changes
        # together; routing both through the Clock collapses them (and a
        # set_chart() in the same frame) into a single redraw.
        self.bind(size=self._schedule_redraw, pos=self._schedule_redraw)

    def _schedule_redraw(self, *args):
        if not self._redraw_scheduled:
            self._redraw_scheduled = True
            Clock.schedule_once(self._run_scheduled_redraw, 0)

    def _run_scheduled_redraw(self, dt):
        self._redraw_scheduled = False
        self._redraw()

    def set_chart(self, chart, varga_key, style):
        self.chart = chart
        self.varga_key = varga_key
        self.style = style
        self._schedule_redraw()

    # ------------------------------------------------------------------ text
    def _texture(self, text, size_sp, bold):
        key = (text, size_sp, bold)
        tex = self._textures.get(key)
        if tex is None:
            label = CoreLabel(text=text, font_size=sp(size_sp), bold=bold, halign="center")
            label.refresh()
            tex = self._textures[key] = label.texture
        return tex

    def _text_at(self, text, cx, cy, size_sp, bold, color):
        """Draw `text` centred on (cx, cy). Must be called inside `with self.canvas:`."""
        if not text:
            return
        tex = self._texture(text, size_sp, bold)
        Color(*color)
        Rectangle(texture=tex, size=tex.size, pos=(cx - tex.width / 2, cy - tex.height / 2))

    @staticmethod
    def _planet_block(names, extra_first=None):
        """Planet abbreviations as centred text: one per line for up to two,
        otherwise two per line so a crowded house stays inside its cell."""
        items = ([extra_first] if extra_first else []) + list(names)
        if len(items) <= 2:
            return "\n".join(items)
        return "\n".join(" ".join(items[i:i + 2]) for i in range(0, len(items), 2))

    # ------------------------------------------------------------------ draw
    def _redraw(self, *args):
        self.canvas.clear()
        if len(self._textures) > 300:
            self._textures.clear()
        if self.chart is None or self.width < 10 or self.height < 10:
            return

        size = min(self.width, self.height) - dp(20)
        ox = self.x + (self.width - size) / 2
        oy = self.y + (self.height - size) / 2

        with self.canvas:
            Color(*theme.SURFACE)
            Rectangle(pos=(ox, oy), size=(size, size))
            Color(*theme.ACCENT)
            if self.style == "North Indian":
                self._draw_north_indian(ox, oy, size)
            elif self.style == "East Indian":
                self._draw_east_indian(ox, oy, size)
            else:
                self._draw_south_indian(ox, oy, size)

    def _draw_north_indian(self, ox, oy, size):
        def to_canvas(pt):
            # Kivy's y axis grows upward; chart_geometry's normalized
            # coordinates assume a downward-growing y like a screen bitmap,
            # so flip y here to match.
            return ox + pt[0] * size, oy + (1 - pt[1]) * size

        for p1, p2 in cg.NORTH_INDIAN_FRAME_LINES:
            a, b = to_canvas(p1), to_canvas(p2)
            Line(points=[a[0], a[1], b[0], b[1]], width=1.3)

        asc_sign = cg.ascendant_sign_for_varga(self.chart, self.varga_key)
        sign_map = cg.north_indian_sign_map(asc_sign)
        house_planets = cg.build_house_planet_map(self.chart, self.varga_key)

        for house_num, house_def in cg.NORTH_INDIAN_HOUSES.items():
            centroid = cg.polygon_centroid(house_def["polygon"])
            ov = house_def["outer_vertex"]
            # sign number: a little way in from the house's outer corner/edge
            lx = ov[0] + (centroid[0] - ov[0]) * 0.35
            ly = ov[1] + (centroid[1] - ov[1]) * 0.35
            self._text_at(str(_sign_number(sign_map[house_num])), *to_canvas((lx, ly)), 10.5, False,
                          theme.NEUTRAL_600)
            block = self._planet_block(house_planets[house_num], "ASC" if house_num == 1 else None)
            self._text_at(block, *to_canvas(centroid), 12.5, True, theme.TEXT)

    def _east_frame(self, ox, oy, size):
        Color(*theme.ACCENT)
        for (x1, y1), (x2, y2) in cg.EAST_INDIAN_FRAME_LINES:
            Line(points=[ox + x1 * size, oy + (1 - y1) * size, ox + x2 * size, oy + (1 - y2) * size], width=1.2)

    def _east_centre(self, ox, oy, size, caption):
        cx, cy = ox + size / 2, oy + size / 2
        label = CoreLabel(text="\u0950", font_name=OM_FONT, font_size=size * 0.13)
        label.refresh()
        tex = label.texture
        Color(*_east_colors()[0])
        Rectangle(texture=tex, size=tex.size, pos=(cx - tex.width / 2, cy - tex.height / 2))
        self._text_at(caption, cx, cy - size / 6 + dp(11), 10.5, False, theme.NEUTRAL_600)

    def _draw_item(self, name, degree, retro, cx, cy, scale, color):
        """One East Indian label: the short name (underlined when retrograde) with its degree below."""
        t_name = self._texture(name, 13 * scale, True)
        if degree:
            self._text_at(name, cx, cy + sp(5.5) * scale, 13 * scale, True, color)
            self._text_at(degree, cx, cy - sp(8) * scale, 9 * scale, False, theme.TEXT)
            under = cy + sp(5.5) * scale - t_name.height / 2 + 1
        else:
            self._text_at(name, cx, cy, 13 * scale, True, color)
            under = cy - t_name.height / 2 + 1
        if retro:
            Color(*color)
            Line(points=[cx - t_name.width / 2, under, cx + t_name.width / 2, under], width=1)

    def _draw_east_indian(self, ox, oy, size):
        self._east_frame(ox, oy, size)
        items = cg.build_sign_item_map(self.chart, self.varga_key)
        planet_color, asc_color = _east_colors()
        box_w = sp(34) / size
        box_h = sp(29 if self.varga_key == "D1" else 19) / size
        for sign, polygon in cg.EAST_INDIAN_CELLS.items():
            scale, centres = cg.pack_boxes(polygon, len(items[sign]), box_w, box_h)
            for (name, degree, retro), (x, y) in zip(items[sign], centres):
                self._draw_item(name, degree, retro, ox + x * size, oy + (1 - y) * size, scale,
                                asc_color if name == "ASC" else planet_color)
        self._east_centre(ox, oy, size, self.varga_key)

    def _draw_south_indian(self, ox, oy, size):
        cell = size / 4.0
        sign_planets = cg.build_sign_planet_map(self.chart, self.varga_key)
        asc_sign = cg.ascendant_sign_for_varga(self.chart, self.varga_key)

        for i in range(5):
            Line(points=[ox, oy + i * cell, ox + size, oy + i * cell], width=1)
            Line(points=[ox + i * cell, oy, ox + i * cell, oy + size], width=1)

        for sign, (row, col) in cg.SOUTH_INDIAN_GRID.items():
            # South Indian grids are drawn top-to-bottom by row 0..3; Kivy's y
            # grows upward, so invert the row here.
            x0 = ox + col * cell
            y0 = oy + (3 - row) * cell
            if sign == asc_sign:
                Color(*theme.ACCENT_700)
                Line(rectangle=(x0 + 3, y0 + 3, cell - 6, cell - 6), width=2)
            # Sign abbreviation in the cell's top-left corner (classical
            # South Indian style); planets centred, nudged down a little so
            # they never touch it.
            self._text_at(_abbr_sign(sign), x0 + dp(17), y0 + cell - dp(10), 10.5, False, theme.NEUTRAL_600)
            self._text_at(self._planet_block(sign_planets[sign], "ASC" if sign == asc_sign else None),
                          x0 + cell / 2, y0 + cell / 2 - dp(5), 12.5, True, theme.TEXT)


class BodyMapCanvas(ChartCanvas):
    """The Medical Astrology chart: the same North/South/East Indian D1 diagram, but
    every house also shows the body area it stands for (1 head ... 12 feet, the
    Kalapurusha map applied to THIS person's Ascendant), and houses holding a
    planet that classical texts link with strain (Sun, Mars, Saturn, Rahu, Ketu)
    are shaded. `body_short` is {house_number: one-word body area} from the
    engine's medical reading."""

    STRAIN = {"Su", "Ma", "Sa", "Ra", "Ke"}      # abbreviations of the classical malefics

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.body_short = {}

    def _tint(self):
        return (theme.ACCENT[0], theme.ACCENT[1], theme.ACCENT[2], 0.22)

    def _has_strain(self, names):
        return any(n in self.STRAIN for n in names)

    def _cell_text(self, house, names, cx, cy, is_asc):
        """Body area (small, muted) over the planets (bold), stacked and centred on (cx, cy)."""
        label = tr('{0} {1}', house, self.body_short.get(house, '')).strip()
        block = self._planet_block(names, "ASC" if is_asc else None)
        t_label = self._texture(label, 9.5, False)
        t_block = self._texture(block, 12.5, True) if block else None
        gap = dp(2)
        total = t_label.height + (gap + t_block.height if t_block else 0)
        top = cy + total / 2
        self._text_at(label, cx, top - t_label.height / 2, 9.5, False, theme.NEUTRAL_600)
        if t_block:
            color = theme.ACCENT_800 if self._has_strain(names) else theme.TEXT
            self._text_at(block, cx, top - t_label.height - gap - t_block.height / 2, 12.5, True, color)

    def _draw_north_indian(self, ox, oy, size):
        def to_canvas(pt):
            return ox + pt[0] * size, oy + (1 - pt[1]) * size

        house_planets = cg.build_house_planet_map(self.chart, "D1")
        for house_num, house_def in cg.NORTH_INDIAN_HOUSES.items():
            if self._has_strain(house_planets[house_num]):
                Color(*self._tint())
                pts = [c for v in house_def["polygon"] for c in to_canvas(v)]
                (Quad if len(house_def["polygon"]) == 4 else Triangle)(points=pts)
        Color(*theme.ACCENT)
        for p1, p2 in cg.NORTH_INDIAN_FRAME_LINES:
            a, b = to_canvas(p1), to_canvas(p2)
            Line(points=[a[0], a[1], b[0], b[1]], width=1.3)
        for house_num, house_def in cg.NORTH_INDIAN_HOUSES.items():
            cx, cy = to_canvas(cg.polygon_centroid(house_def["polygon"]))
            self._cell_text(house_num, house_planets[house_num], cx, cy, house_num == 1)

    def _draw_east_indian(self, ox, oy, size):
        sign_planets = cg.build_sign_planet_map(self.chart, "D1")
        asc_sign = cg.ascendant_sign_for_varga(self.chart, "D1")
        asc_idx = SIGNS.index(asc_sign)

        def to_canvas(pt):
            return ox + pt[0] * size, oy + (1 - pt[1]) * size

        for sign, polygon in cg.EAST_INDIAN_CELLS.items():
            if self._has_strain(sign_planets[sign]):
                Color(*self._tint())
                pts = [c for v in polygon for c in to_canvas(v)]
                (Quad if len(polygon) == 4 else Triangle)(points=pts)
        self._east_frame(ox, oy, size)
        for sign, polygon in cg.EAST_INDIAN_CELLS.items():
            house = (SIGNS.index(sign) - asc_idx) % 12 + 1
            names = (["ASC"] if sign == asc_sign else []) + sign_planets[sign]
            # one block for the body area plus the planets, shrunk until it sits inside the triangle
            lines = 1 + (len(names) + 1) // 2
            scale, centres = cg.pack_boxes(polygon, 1, sp(52) / size, sp(14 * lines) / size)
            x, y = to_canvas(centres[0])
            label = tr('{0} {1}', house, self.body_short.get(house, '')).strip()
            color = theme.ACCENT_800 if self._has_strain(names) else theme.TEXT
            top = y + sp(14 * lines) * scale / 2
            self._text_at(label, x, top - sp(7) * scale, 9.5 * scale, False, theme.NEUTRAL_600)
            for n in range(0, len(names), 2):
                self._text_at(" ".join(names[n:n + 2]), x, top - sp(14) * scale * (n // 2 + 1.5), 12 * scale, True, color)
        self._east_centre(ox, oy, size, "D1")

    def _draw_south_indian(self, ox, oy, size):
        cell = size / 4.0
        sign_planets = cg.build_sign_planet_map(self.chart, "D1")
        asc_sign = cg.ascendant_sign_for_varga(self.chart, "D1")
        asc_idx = SIGNS.index(asc_sign)
        for sign, (row, col) in cg.SOUTH_INDIAN_GRID.items():
            if self._has_strain(sign_planets[sign]):
                Color(*self._tint())
                Rectangle(pos=(ox + col * cell, oy + (3 - row) * cell), size=(cell, cell))
        Color(*theme.ACCENT)
        for i in range(5):
            Line(points=[ox, oy + i * cell, ox + size, oy + i * cell], width=1)
            Line(points=[ox + i * cell, oy, ox + i * cell, oy + size], width=1)
        for sign, (row, col) in cg.SOUTH_INDIAN_GRID.items():
            x0, y0 = ox + col * cell, oy + (3 - row) * cell
            house = (SIGNS.index(sign) - asc_idx) % 12 + 1
            if sign == asc_sign:
                Color(*theme.ACCENT_700)
                Line(rectangle=(x0 + 3, y0 + 3, cell - 6, cell - 6), width=2)
            self._cell_text(house, sign_planets[sign], x0 + cell / 2, y0 + cell / 2, sign == asc_sign)


class TeachingChartCanvas(ChartCanvas):
    """An empty teaching chart for Learn Astrology: the North Indian frame with the HOUSE number in each box (the
    1st house shaded), or the South or East Indian frame with each fixed box's sign and sign number. No chart needed."""

    def __init__(self, style="North Indian", **kwargs):
        super().__init__(**kwargs)
        self.style = style

    def _redraw(self, *args):
        self.canvas.clear()
        if self.width < 10 or self.height < 10:
            return
        size = min(self.width, self.height) - dp(20)
        ox = self.x + (self.width - size) / 2
        oy = self.y + (self.height - size) / 2
        with self.canvas:
            Color(*theme.SURFACE)
            Rectangle(pos=(ox, oy), size=(size, size))
            if self.style == "North Indian":
                self._template_north(ox, oy, size)
            elif self.style == "East Indian":
                self._template_east(ox, oy, size)
            else:
                self._template_south(ox, oy, size)

    def _template_north(self, ox, oy, size):
        def to_canvas(pt):
            return ox + pt[0] * size, oy + (1 - pt[1]) * size

        Color(theme.ACCENT[0], theme.ACCENT[1], theme.ACCENT[2], 0.22)
        Quad(points=[c for v in cg.NORTH_INDIAN_HOUSES[1]["polygon"] for c in to_canvas(v)])
        Color(*theme.ACCENT)
        for p1, p2 in cg.NORTH_INDIAN_FRAME_LINES:
            a, b = to_canvas(p1), to_canvas(p2)
            Line(points=[a[0], a[1], b[0], b[1]], width=1.3)
        for house_num, house_def in cg.NORTH_INDIAN_HOUSES.items():
            cx, cy = to_canvas(cg.polygon_centroid(house_def["polygon"]))
            label = tr('House {0}', house_num) if house_num in (1, 4, 7, 10) else str(house_num)
            self._text_at(label, cx, cy, 12.5 if house_num in (1, 4, 7, 10) else 13.5, True, theme.TEXT)
            if house_num == 1:
                self._text_at(tx("Lagna"), cx, cy - dp(18), 10.5, False, theme.ACCENT_700)

    def _template_east(self, ox, oy, size):
        self._east_frame(ox, oy, size)
        for sign, polygon in cg.EAST_INDIAN_CELLS.items():
            scale, centres = cg.pack_boxes(polygon, 1, sp(62) / size, sp(30) / size)
            x, y = ox + centres[0][0] * size, oy + (1 - centres[0][1]) * size
            self._text_at(tx(sign), x, y + sp(7) * scale, 10 * scale, True, theme.TEXT)
            self._text_at(str(_sign_number(sign)), x, y - sp(8) * scale, 10 * scale, False, theme.NEUTRAL_600)
        self._text_at(tx("Signs run anticlockwise"), ox + size / 2, oy + size / 2, 10, False, theme.NEUTRAL_600)

    def _template_south(self, ox, oy, size):
        cell = size / 4.0
        Color(*theme.ACCENT)
        for i in range(5):
            Line(points=[ox, oy + i * cell, ox + size, oy + i * cell], width=1)
            Line(points=[ox + i * cell, oy, ox + i * cell, oy + size], width=1)
        Color(*theme.SURFACE)
        Rectangle(pos=(ox + cell + 1, oy + cell + 1), size=(2 * cell - 2, 2 * cell - 2))
        for sign, (row, col) in cg.SOUTH_INDIAN_GRID.items():
            x0, y0 = ox + col * cell, oy + (3 - row) * cell
            self._text_at(tx(sign), x0 + cell / 2, y0 + cell / 2 + dp(8), 10.5, True, theme.TEXT)
            self._text_at(str(_sign_number(sign)), x0 + cell / 2, y0 + cell / 2 - dp(10), 10.5, False, theme.NEUTRAL_600)
        self._text_at(tx("Signs run clockwise"), ox + size / 2, oy + size / 2, 11, False, theme.NEUTRAL_600)


class ChartTab(BoxLayout):
    def __init__(self, store, **kwargs):
        super().__init__(orientation="vertical", **kwargs)
        self.store = store

        controls = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(56), spacing=dp(8),
                             padding=(dp(12), dp(4), dp(12), dp(6)))
        self.style_spinner = Spinner(text="North Indian", values=CHART_STYLES)
        self.style_spinner.bind(text=self._on_control_change)
        self.varga_spinner = Spinner(text=VARGA_CHOICES[0][0], values=[lbl for lbl, _ in VARGA_CHOICES])
        self.varga_spinner.bind(text=self._on_control_change)
        controls.add_widget(self.style_spinner)
        controls.add_widget(self.varga_spinner)
        self.add_widget(controls)

        # Everything below the two pickers is ONE scrolling page: caption, the chart at a
        # comfortable square size, then this person's own explanation. Before, the chart was
        # stretched to fill whatever height was left and the explanation had a small box of
        # its own at the bottom; now the chart simply scrolls up as you read on.
        self._scroll = ScrollView(do_scroll_x=False, bar_width=dp(3))
        page = GridLayout(cols=1, size_hint_y=None, spacing=dp(2))
        page.bind(minimum_height=page.setter("height"))
        self._scroll.add_widget(page)
        self.add_widget(self._scroll)

        self.mode_bar = ReadingModeBar(store, lambda: self.refresh())
        page.add_widget(CaptionLabel(
            tx("A visual diagram of your chart, showing which sign/house each planet falls "
            "in. 'D1' (Rasi) is your main birth chart; the other 'D' options are "
            "specialized zoom-ins classical texts use for specific life areas (e.g. D9 for "
            "marriage). Compact shows just the plain-words explanation under the chart.")
        ))
        page.add_widget(self.mode_bar)

        self.info_label = Label(text="No chart generated yet.", size_hint_y=None, height=dp(28))
        page.add_widget(self.info_label)

        self.canvas_widget = ChartCanvas(size_hint_y=None, height=dp(360))
        page.bind(width=lambda inst, w: setattr(self.canvas_widget, "height", max(w, dp(300))))
        page.add_widget(self.canvas_widget)

        # This person's own placements in the selected chart, in plain
        # language first and the denser classical wording after it.
        self.explain = FlowText()
        page.add_widget(self.explain)

    def _varga_key(self):
        label = self.varga_spinner.text
        for lbl, key in VARGA_CHOICES:
            if lbl == label:
                return key
        return "D1"

    def _on_control_change(self, spinner, value):
        # Remember the style the user just picked. refresh() re-reads store.chart_style
        # and puts the spinner back to it, so without this the choice was undone at once
        # and North/South Indian could not be switched from this screen.
        if spinner is self.style_spinner:
            self.store.chart_style = value
        self.refresh()

    def preset_varga(self, key):
        """Home's 'Divisional Charts' card opens this screen already on D9."""
        for lbl, k in VARGA_CHOICES:
            if k == key:
                self.varga_spinner.text = lbl

    def _explanation_text(self, varga_key):
        reading = self.store.current["reading"]
        cd = ((reading or {}).get("chart_descriptions") or {}).get(varga_key)
        if not cd:
            import extras
            for key, name, purpose in extras.SHODASHVARGA:
                if key == varga_key:
                    return (tr("[In simple terms: the {0} chart ({1}) is a 'zoom-in' on {2}. Read it like your main chart - see "
                               'which sign each planet falls in and whether the planets look comfortable there. It adds detail '
                               'to the main chart and never overrides it.]', name, key, purpose))
            return ""
        if reading_mode.current(self.store) == "compact":
            return (cd.get("plain_explanation") or "").strip()
        return "\n\n".join([cd.get("plain_explanation", ""), "In classical terms:", cd.get("text", "")]).strip()

    def refresh(self):
        self.mode_bar.sync()
        chart = self.store.current["chart"]
        style = getattr(self.store, "chart_style", None)
        if style and self.style_spinner.text != style:
            self.style_spinner.text = style
        if chart is None:
            self.info_label.text = "No chart generated yet for this profile."
            self.canvas_widget.set_chart(None, self._varga_key(), self.style_spinner.text)
            self.explain.set_text("")
            return
        self.explain.set_text(self._explanation_text(self._varga_key()))
        self._scroll.scroll_y = 1
        varga_key = self._varga_key()
        asc_sign = cg.ascendant_sign_for_varga(chart, varga_key)
        self.info_label.text = tr('Ascendant ({0}): {1}', varga_key, asc_sign)
        self.canvas_widget.set_chart(chart, varga_key, self.style_spinner.text)

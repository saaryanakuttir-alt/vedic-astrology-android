"""pdf_font.py - reads the app's own Bengali TrueType fonts so that pdf_writer can embed them in a PDF.

Helvetica, which every PDF reader has built in, holds no Indian letters, so without this a Bengali report came out
as question marks. The fonts are the ones the screen already uses (tools/build_i18n.py has baked every joined
syllable into them as one glyph), so the PDF needs no shaping engine. Pure Python: only `struct`."""
import os
import struct

FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")
_loaded = {}


class Font:
    def __init__(self, path):
        with open(path, "rb") as fh:
            self.data = fh.read()
        tables = {}
        for i in range(struct.unpack_from(">H", self.data, 4)[0]):
            tag, _sum, off, length = struct.unpack_from(">4sIII", self.data, 12 + 16 * i)
            tables[tag] = (off, length)
        head, hhea = tables[b"head"][0], tables[b"hhea"][0]
        self.units = struct.unpack_from(">H", self.data, head + 18)[0]
        scale = lambda v: int(round(v * 1000.0 / self.units))
        self.bbox = [scale(v) for v in struct.unpack_from(">4h", self.data, head + 36)]
        self.ascent, self.descent = (scale(v) for v in struct.unpack_from(">2h", self.data, hhea + 4))
        count = struct.unpack_from(">H", self.data, hhea + 34)[0]
        hmtx = tables[b"hmtx"][0]
        advances = [struct.unpack_from(">H", self.data, hmtx + 4 * i)[0] for i in range(count)]
        glyphs = struct.unpack_from(">H", self.data, tables[b"maxp"][0] + 4)[0]
        advances += [advances[-1]] * (glyphs - count)
        self.widths = [scale(a) for a in advances]
        self.cmap = self._read_cmap(tables[b"cmap"][0])

    def _read_cmap(self, base):
        u16 = lambda o: struct.unpack_from(">H", self.data, o)[0]
        u32 = lambda o: struct.unpack_from(">I", self.data, o)[0]
        subtables = [base + u32(base + 8 + 8 * i) for i in range(u16(base + 2))]
        out = {}
        for sub in sorted(subtables, key=u16):                  # format 12 (if any) after format 4
            fmt = u16(sub)
            if fmt == 4:
                n = u16(sub + 6) // 2
                ends, starts = sub + 14, sub + 16 + 2 * n
                deltas, offsets = starts + 2 * n, starts + 4 * n
                for s in range(n):
                    start, end = u16(starts + 2 * s), u16(ends + 2 * s)
                    delta, ro = u16(deltas + 2 * s), u16(offsets + 2 * s)
                    for code in range(start, min(end, 0xFFFE) + 1):
                        if ro:
                            gid = u16(offsets + 2 * s + ro + 2 * (code - start))
                            gid = (gid + delta) & 0xFFFF if gid else 0
                        else:
                            gid = (code + delta) & 0xFFFF
                        if gid:
                            out[code] = gid
            elif fmt == 12:
                for g in range(u32(sub + 12)):
                    start, end, gid = struct.unpack_from(">III", self.data, sub + 16 + 12 * g)
                    for code in range(start, end + 1):
                        out[code] = gid + code - start
        return out

    def glyphs(self, text):
        """[(glyph id, character)] - a character the font lacks is drawn as "?"."""
        fallback = self.cmap.get(ord("?"), 0)
        return [(self.cmap.get(ord(c), fallback), c) for c in text]


def font(bold=False):
    name = "IndicBn-Bold.ttf" if bold else "IndicBn-Regular.ttf"
    if name not in _loaded:
        _loaded[name] = Font(os.path.join(FONT_DIR, name))
    return _loaded[name]


def original(char):
    """The real letters behind a baked syllable glyph, so text copied or searched in the PDF is readable."""
    try:
        import i18n_bn
        units = i18n_bn.UNITS
    except (ImportError, AttributeError):
        return char
    index = ord(char) - 0xE000
    return units[index] if 0 <= index < len(units) else char

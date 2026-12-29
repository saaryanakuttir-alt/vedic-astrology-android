"""The Bengali PDF draws Bengali (embedded font), not question marks, and its headings are translated."""
import os
import sys

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(APP, "engine"), APP):
    if p not in sys.path:
        sys.path.insert(0, p)

import i18n  # noqa: E402
from ui import pdf_report, pdf_writer  # noqa: E402


def test_bengali_report_embeds_font_and_has_bengali_headings(monkeypatch):
    from birth_chart import compute_birth_chart
    from rule_engine import generate_reading
    drawn = []
    original = pdf_writer.Pdf.text
    monkeypatch.setattr(pdf_writer.Pdf, "text", lambda self, x, y, text, *a, **k: (drawn.append(text), original(self, x, y, text, *a, **k)))
    i18n.set_language("bn")
    try:
        chart = compute_birth_chart(name="Asha Rao", birth_date=(1990, 6, 15), birth_time=(14, 30, 0),
                                    place_name="Mumbai", country_hint="IN", sex="Female")
        data = pdf_report.build_pdf(chart, generate_reading(chart), style="East Indian", mode="detailed")
        for english in ("Vedic Astrology Report", "Planet positions", "Year by year since birth", "Yogas in this chart"):
            assert english not in drawn
        cmap = pdf_writer.pdf_font.font().cmap
        assert not [c for t in drawn for c in t if ord(c) >= 32 and not pdf_writer.is_latin(t) and ord(c) not in cmap]
    finally:
        i18n.set_language("en")
    assert b"/CIDFontType2" in data and b"/FontFile2" in data

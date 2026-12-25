"""East Indian chart: fixed signs, anticlockwise from Aries, and labels that stay inside their box."""
import os
import sys

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(APP, "engine"), APP]

import chart_geometry as cg  # noqa: E402
from panchanga import SIGNS  # noqa: E402


def _angle(sign):
    import math
    x, y = cg.polygon_centroid(cg.EAST_INDIAN_CELLS[sign])
    return math.degrees(math.atan2(0.5 - y, x - 0.5)) % 360      # y grows downward


def test_signs_run_anticlockwise_from_aries_at_the_top():
    assert cg.polygon_centroid(cg.EAST_INDIAN_CELLS["Aries"]) == (0.5, 1.0 / 6)
    turns = [(_angle(s) - _angle("Aries")) % 360 for s in SIGNS]
    assert turns == sorted(turns)


def test_labels_stay_inside_their_box_and_never_overlap():
    w, h = 34 / 360.0, 29 / 360.0
    for sign, polygon in cg.EAST_INDIAN_CELLS.items():
        for count in range(1, 11):
            scale, centres = cg.pack_boxes(polygon, count, w, h)
            assert len(centres) == count and scale >= 0.3, (sign, count)
            bw, bh = w * scale, h * scale
            for x, y in centres:
                for cy in (y - bh / 2, y + bh / 2):
                    left, right = cg._span_at(polygon, cy)
                    assert left - 1e-6 <= x - bw / 2 and x + bw / 2 <= right + 1e-6, (sign, count)
            for i, a in enumerate(centres):
                for b in centres[i + 1:]:
                    assert abs(a[0] - b[0]) >= bw - 1e-6 or abs(a[1] - b[1]) >= bh - 1e-6, (sign, count)


def test_degrees_only_on_the_birth_chart_and_retrograde_flag():
    chart = {"ascendant": {"sign": "Sagittarius", "degree_in_sign": 3.95, "vargas": {"D9": "Leo"}},
             "planets": {"Rahu": {"sign": "Pisces", "degree_in_sign": 17.2167, "retrograde": True,
                                  "vargas": {"D9": "Aries"}}}}
    d1 = cg.build_sign_item_map(chart, "D1")
    assert d1["Sagittarius"] == [("ASC", "3\u00b057'", False)]
    assert d1["Pisces"] == [("Ra", "17\u00b013'", True)]
    assert cg.build_sign_item_map(chart, "D9")["Aries"] == [("Ra", "", True)]


def test_chart_style_is_remembered(tmp_path):
    from ui.app_state import ProfileStore
    ProfileStore(str(tmp_path)).chart_style = "East Indian"
    assert ProfileStore(str(tmp_path)).chart_style == "East Indian"

import pytest


def test_properties(demo):
    values = {"os2_weight": 700, "private.BlueValues": [-10, 0], "math.AxisHeight": 250}
    assert demo(("font_info", {"properties": ["math.AxisHeight"]})) == {"math.AxisHeight": None}
    assert demo(("set_font_properties", {"properties": values})) == values
    demo(("set_font_properties", {"properties": {"sfnt_names": [["English (US)", "Designer", "Me"]]}}))
    assert ["English (US)", "Designer", "Me"] in demo(("font_info", {"properties": ["*"]}))["sfnt_names"]
    demo(("run_python", {"code": "fonts[list(fonts)[0]].math.AxisHeightDeviceTable[12] = 1"}))
    assert demo(("font_info", {"properties": ["math.AxisHeightDeviceTable"]})) == {
        "math.AxisHeightDeviceTable": {"12": 1}
    }
    demo(("set_glyph_properties", {"glyphs": ["A"], "properties": {"width": 600, "vhints": [[50, 80]]}}))
    info = demo(("glyph_info", {"glyph": "A"}))
    assert (info["width"], info["vhints"]) == (600, [[50, 80]])
    assert demo(("list_glyphs", {"pattern": "a*", "limit": 1})) == {"total": 3, "glyphs": [["a", 97, 500]]}


def test_outlines(demo):
    curve = [{"points": [[0, 0, True, 0], [0, 100, False], [100, 200, False], [200, 200, True, 1]], "closed": False}]
    points = demo(("set_outline", {"glyph": "A", "contours": curve}))["contours"][0]["points"]
    assert [p[:3] for p in points] == [[0, 0, True], [0, 100, False], [100, 200, False], [200, 200, True]]
    assert "open contour" in demo(("validate_font", {}))["A"]
    demo(("transform_glyphs", {"glyphs": ["V"], "scale": [2, 1], "translate": [10, 0]}))
    assert demo(("glyph_info", {"glyph": "V"}))["bounding_box"] == [110, 0, 910, 700]
    clockwise = ("call_outline", {"glyph": "V", "method": "isClockwise", "contour": 0})
    before = demo(clockwise)
    demo(("call_outline", {"glyph": "V", "method": "reverseDirection", "contour": 0}))
    assert demo(clockwise) != before
    demo(("remove_glyphs", {"glyphs": ["V"]}))
    with pytest.raises(RuntimeError, match="no glyph named 'V'"):
        demo(("get_outline", {"glyph": "V"}))


def test_features(demo):
    demo(
        ("set_kerning", {"pairs": [["A", "V", -80]]}),
        ("set_kerning", {"pairs": [["A", "V", -60]]}),
        ("add_substitution", {"feature": "liga", "kind": "ligature", "rules": {"f_i": ["f", "i"]}}),
        ("add_substitution", {"feature": "smcp", "kind": "single", "rules": {"a": ["a.sc"]}}),
        ("apply_features", {"code": "feature ss01 { sub a by a.sc; } ss01;"}),
    )
    code = demo(("get_features", {}))
    for expected in ("feature kern", "feature liga", "feature smcp", "feature ss01", r"\f \i", "-60"):
        assert expected in code
    assert "-80" not in code
    assert len(demo(("list_lookups", {}))) == 4
    with pytest.raises(RuntimeError, match="no glyph named 'zz'"):
        demo(("set_kerning", {"pairs": [["A", "zz", -10]]}))

import pytest


def contours(run, glyph, layer):
    return run(("get_outline", {"glyph": glyph, "layer": layer}))


def test_layers(demo, tmp_path):
    assert demo(("add_layer", {"name": "Sketch"})) == {"layers": ["Back", "Fore", "Sketch"]}
    with pytest.raises(RuntimeError, match="already exists"):
        demo(("add_layer", {"name": "Sketch"}))
    demo(("call_glyphs", {"method": "addReference", "glyphs": ["V"], "args": ["acute", [1, 0, 0, 1, 0, 300]]}))
    demo(("copy_layer", {"source": "Fore", "target": "Sketch", "glyphs": ["*"]}))
    assert contours(demo, "V", "Sketch") == contours(demo, "V", "Fore")
    assert contours(demo, "V", "Sketch")["references"][0][0] == "acute"

    triangle = [{"points": [[0, 0], [100, 300], [200, 0]]}]
    demo(("set_outline", {"glyph": "A", "layer": "Sketch", "contours": triangle}))
    assert len(contours(demo, "A", "Sketch")["contours"][0]["points"]) == 3
    assert len(contours(demo, "A", "Fore")["contours"][0]["points"]) == 4

    sfd, otf = str(tmp_path / "l.sfd"), str(tmp_path / "l.otf")
    demo(("save_font", {"path": sfd}))
    demo(("call_font", {"method": "generate", "args": [otf], "kwargs": {"layer": "Sketch"}}))
    demo(("close_font", {}), ("open_font", {"path": otf}))
    assert len(contours(demo, "A", "Fore")["contours"][0]["points"]) == 3
    demo(("close_font", {}), ("open_font", {"path": sfd}))
    assert len(contours(demo, "A", "Sketch")["contours"][0]["points"]) == 3

    assert demo(("remove_layer", {"name": "Sketch"})) == {"layers": ["Back", "Fore"]}
    assert len(contours(demo, "A", "Fore")["contours"][0]["points"]) == 4
    for name, message in {"Fore": "may not delete", "Sketch": "Bad layer name"}.items():
        with pytest.raises(RuntimeError, match=message):
            demo(("remove_layer", {"name": name}))
    with pytest.raises(RuntimeError, match="no layer named 'nope'"):
        demo(("copy_layer", {"source": "nope", "target": "Fore", "glyphs": ["A"]}))
    assert len(contours(demo, "A", "Fore")["contours"]) == 1


def test_which_layers_an_edit_changes(demo):
    def left_edges():
        return [min(p[0] for p in contours(demo, "A", layer)["contours"][0]["points"]) for layer in ("Fore", "Sketch")]

    demo(("add_layer", {"name": "Sketch"}), ("copy_layer", {"source": "Fore", "target": "Sketch", "glyphs": ["A"]}))
    demo(("transform_glyphs", {"glyphs": ["A"], "translate": [100, 0]}))
    assert left_edges() == [150, 150]
    move = {"method": "transform", "glyph": "A", "layer": "Sketch", "args": [[1, 0, 0, 1, 50, 0]]}
    demo(("call_outline", move))
    assert left_edges() == [150, 200]
    demo(("set_font_properties", {"properties": {"activeLayer": "Sketch"}}))
    demo(("call_font", {"method": "stroke", "args": ["circular", 40], "select": ["A"]}))
    assert left_edges() == [150, 180]


def test_layer_curve_type(demo):
    demo(("add_layer", {"name": "Q", "quadratic": True, "background": True}))
    assert contours(demo, "A", "Q")["quadratic"] is True
    demo(("copy_layer", {"source": "Fore", "target": "Q", "glyphs": ["A"]}))
    assert contours(demo, "A", "Q")["quadratic"] is True


def test_guides(demo, tmp_path):
    assert demo(("get_guides", {})) == []
    guides = [{"y": 500, "name": "x-height"}, {"x": 80}, {"points": [[0, 0], [100, 700]], "closed": False}]
    demo(("set_guides", {"guides": guides}))
    sfd = str(tmp_path / "g.sfd")
    demo(("save_font", {"path": sfd}), ("close_font", {}), ("open_font", {"path": sfd}))
    stored = demo(("get_guides", {}))
    assert stored[:2] == guides[:2]
    assert [p[:2] for p in stored[2]["points"]] == [[0, 0], [100, 700]]
    demo(("set_guides", {"guides": [*stored, {"y": -200}]}))
    assert demo(("get_guides", {})) == [*stored, {"y": -200}]
    with pytest.raises(RuntimeError, match="exactly one of x, y or points"):
        demo(("set_guides", {"guides": [{"name": "empty"}]}))
    assert len(demo(("get_guides", {}))) == 4
    demo(("set_guides", {"guides": []}))
    assert demo(("get_guides", {})) == []

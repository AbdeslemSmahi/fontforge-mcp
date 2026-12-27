import base64

import pytest


def test_save_export_and_reopen(demo, tmp_path):
    sfd = str(tmp_path / "demo.sfd")
    with pytest.raises(RuntimeError, match="unsaved changes"):
        demo(("close_font", {}))
    with pytest.raises(RuntimeError, match="ending in .sfd"):
        demo(("save_font", {}))
    demo(("save_font", {"path": sfd}), ("save_font", {}), ("close_font", {}))
    demo(("open_font", {"path": sfd}))
    for ext in ("otf", "ttf", "woff", "woff2"):
        out = str(tmp_path / f"demo.{ext}")
        assert demo(("generate_font", {"path": out}))["bytes"] > 500
        assert demo(("open_font", {"path": out}))["fontname"] == "DemoSans-Regular"
        demo(("close_font", {"font": demo(("list_fonts", {}))[-1]["font"], "discard_changes": True}))
    with pytest.raises(RuntimeError, match="already exists"):
        demo(("generate_font", {"path": out}))
    assert demo(("call_module", {"function": "fontsInFile", "args": [str(tmp_path / "demo.otf")]})) == ["Demo Sans Regular"]


def test_glyph_export_import_and_render(demo, tmp_path):
    svg, png = str(tmp_path / "A.svg"), str(tmp_path / "A.png")
    demo(("export_glyph", {"glyph": "A", "path": svg}), ("export_glyph", {"glyph": "A", "path": png}))
    demo(("call_glyphs", {"method": "clear", "glyphs": ["V"]}))
    assert demo(("import_outline", {"glyph": "V", "path": svg}))["bounding_box"] == [50, 0, 450, 700]
    with pytest.raises(RuntimeError, match="autotrace"):
        demo(("import_outline", {"glyph": "V", "path": png}))
    assert len(demo(("get_outline", {"glyph": "V"}))["contours"]) == 1  # the failed import kept the outline
    demo(("import_outline", {"glyph": "V", "path": png, "autotrace": True}))
    traced = demo(("glyph_info", {"glyph": "V"}))["bounding_box"]
    assert all(abs(a - b) < 10 for a, b in zip(traced, [50, 0, 450, 700]))
    image = demo(("render_text", {"text": "AV", "size": 64}))
    assert base64.b64decode(image.data).startswith(b"\x89PNG")
    with pytest.raises(RuntimeError, match="no glyph for: Z"):
        demo(("render_text", {"text": "AZ"}))


def test_font_file_cannot_run_code(demo, tmp_path):
    sfd, marker = tmp_path / "evil.sfd", tmp_path / "ran"
    demo(("save_font", {"path": str(sfd)}))
    payload = f"PickledData: \"cbuiltins\nopen\n(S'{marker.as_posix()}'\nS'w'\ntR.\"\n"
    sfd.write_text(sfd.read_text().replace("Encoding:", payload + "Encoding:", 1))
    demo(("open_font", {"path": str(sfd)}))
    assert not marker.exists()

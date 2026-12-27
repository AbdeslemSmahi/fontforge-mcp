import pytest
from fontTools.ttLib import TTCollection, TTFont, newTable
from fontTools.ttLib.tables._f_v_a_r import Axis
from fontTools.ttLib.tables.DefaultTable import DefaultTable


@pytest.fixture
def source(demo, tmp_path):
    """Build a font file holding an extra table, starting from the demo font."""

    def build(tag, flavor=None):
        plain, path = str(tmp_path / "plain.ttf"), str(tmp_path / f"source.{flavor or 'ttf'}")
        demo(("generate_font", {"path": plain, "overwrite": True}))
        font = TTFont(plain)
        if tag == "fvar":
            axis = Axis()
            axis.axisTag, axis.minValue, axis.defaultValue, axis.maxValue = "wght", 100, 400, 900
            axis.axisNameID = 2
            font["fvar"] = newTable("fvar")
            font["fvar"].axes = [axis]
        elif tag:
            font[tag] = DefaultTable(tag)
            font[tag].data = bytes(16)
        font.flavor = flavor
        font.save(path)
        return path

    return build


@pytest.mark.parametrize("flavor", [None, "woff", "woff2"])
@pytest.mark.parametrize("tag, lost", [("fvar", "variable axes"), ("COLR", "colour layers"), ("SVG ", "SVG colour glyphs")])
def test_lossy_export_needs_confirmation(demo, source, tmp_path, tag, lost, flavor):
    opened = demo(("open_font", {"path": source(tag, flavor)}))
    assert opened["lost_on_export"] == [lost]
    out = tmp_path / "out.ttf"
    export = {"path": str(out), "font": opened["font"]}
    with pytest.raises(RuntimeError, match=f"drop the {lost}"):
        demo(("generate_font", export))
    with pytest.raises(RuntimeError, match=f"drop the {lost}"):
        demo(("call_font", {"method": "generate", "args": [str(out)], "font": opened["font"]}))
    with pytest.raises(RuntimeError, match=f"drop the {lost}"):  # also when it is the second font of a collection
        first = demo(("list_fonts", {}))[0]["font"]
        args = [str(out), [{"font": opened["font"]}]]
        demo(("call_font", {"method": "generateTtc", "args": args, "font": first}))
    assert not out.exists()
    demo(("save_font", {"path": str(tmp_path / "p.sfd"), "font": opened["font"]}))
    with pytest.raises(RuntimeError, match=f"drop the {lost}"):  # saving a project must not switch the check off
        demo(("generate_font", export))
    demo(("generate_font", export | {"allow_loss": True}))
    assert tag not in TTFont(str(out))


@pytest.mark.parametrize("face", [{}, {"face": "Demo Sans Regular"}])
def test_collections_are_checked(demo, source, tmp_path, face):
    collection, path = TTCollection(), str(tmp_path / "fonts.ttc")
    collection.fonts = [TTFont(source("COLR"))]
    collection.save(path)
    assert demo(("open_font", {"path": path, **face}))["lost_on_export"] == ["colour layers"]


@pytest.mark.parametrize("flavor", [None, "woff", "woff2"])
def test_plain_fonts_export_freely(demo, source, tmp_path, flavor):
    opened = demo(("open_font", {"path": source(None, flavor)}))
    assert "lost_on_export" not in opened
    demo(("generate_font", {"path": str(tmp_path / "out.ttf"), "font": opened["font"]}))

import asyncio
import json

import pytest
from mcp import Client, StdioServerParameters


def test_generic_calls(demo):
    demo(
        ("call_font", {"method": "stroke", "args": ["circular", 20], "select": ["A"]}),
        ("call_font", {"method": "removeOverlap", "select": ["*"]}),
        ("call_font", {"method": "addLookup", "args": ["mark", "gpos_mark2base", [], []]}),
        ("call_font", {"method": "addLookupSubtable", "args": ["mark", "mark-1"]}),
        ("call_font", {"method": "addAnchorClass", "args": ["mark-1", "top"]}),
        ("call_glyphs", {"method": "addAnchorPoint", "glyphs": ["A"], "args": ["top", "base", 250, 700]}),
        ("call_glyphs", {"method": "addReference", "glyphs": ["V"], "args": ["acute", [1, 0, 0, 1, 0, 300]]}),
        ("call_font", {"method": "setTableData", "args": ["cvt ", {"base64": "AAE="}]}),
    )
    assert demo(("glyph_info", {"glyph": "A"}))["anchorPoints"] == [["top", "base", 250, 700]]
    assert demo(("get_outline", {"glyph": "V"}))["references"][0][0] == "acute"
    assert demo(("call_font", {"method": "getTableData", "args": ["cvt "]})) == {"base64": "AAE="}
    assert demo(("call_module", {"module": "psMat", "function": "identity"})) == [1, 0, 0, 1, 0, 0]
    with pytest.raises(RuntimeError, match="addHint hangs"):
        demo(("call_glyphs", {"method": "addHint", "glyphs": ["A"], "args": [True, 0, 10]}))


def test_every_api_name_is_listed(demo):
    for kind in demo(("api_help", {})):
        assert demo(("api_help", {"name": kind}))["methods"]
    assert "generate" in demo(("api_help", {"name": "font"}))["methods"]


def test_export_keeps_glyph_alive(demo, tmp_path):
    """FontForge's SVG export detaches the glyph; the bridge has to undo that however it is reached."""
    for i in range(3):
        demo(("call_glyphs", {"method": "export", "glyphs": ["A"], "args": [str(tmp_path / f"{i}.svg")]}))
        demo(("run_python", {"code": f"export(fonts[list(fonts)[0]]['A'], {str(tmp_path / f'p{i}.svg')!r})"}))
    assert demo(("glyph_info", {"glyph": "A"}))["width"] == 500
    demo(("generate_font", {"path": str(tmp_path / "whole.svg")}), ("generate_font", {"path": str(tmp_path / "x.ufo")}))
    assert demo(("glyph_info", {"glyph": "A"}))["bounding_box"] == [50, 0, 450, 700]


def test_run_python_and_crash_recovery(demo):
    assert demo(("run_python", {"code": "x = fontforge.font()\nlen(fontforge.fonts())"})) == 2
    assert len(demo(("list_fonts", {}))) == 2
    with pytest.raises(RuntimeError, match="ZeroDivisionError"):
        demo(("run_python", {"code": "1 / 0"}))
    with pytest.raises(RuntimeError, match="crashed"):
        demo(("run_python", {"code": "import os; os._exit(1)"}))
    assert demo(("list_fonts", {})) == []


def test_over_stdio():
    async def session():
        async with Client(StdioServerParameters(command="uv", args=["run", "fontforge-mcp"])) as client:
            assert len((await client.list_tools()).tools) == 31
            return (await client.call_tool("new_font", {"family": "Demo"})).content[0].text

    assert json.loads(asyncio.run(session())) == {"font": "f1"}

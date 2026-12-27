import asyncio
import json

import pytest
from mcp import Client

from fontforge_mcp.server import mcp


@pytest.fixture
def run():
    """Call tools in order through an MCP client; returns the last result, or raises the tool's error."""

    def call(*steps):
        async def session():
            async with Client(mcp) as client:
                for name, args in steps:
                    reply = await client.call_tool(name, args)
                    first = reply.content[0]
                    if reply.is_error:
                        return RuntimeError(first.text)  # raised below, or the client wraps it in an ExceptionGroup
                    if first.type == "image":
                        return first
                    result = json.loads(first.text.split("\n\nFontForge messages:")[0])
                return result

        result = asyncio.run(session())
        if isinstance(result, RuntimeError):
            raise result
        return result

    yield call
    for font in call(("list_fonts", {})):
        call(("close_font", {"font": font["font"], "discard_changes": True}))


@pytest.fixture
def demo(run):
    """A font with square A, V, f, i, f_i, a, a.sc and acute."""
    square = [{"points": [[50, 0], [50, 700], [450, 700], [450, 0]]}]
    steps = [("new_font", {"family": "Demo Sans"})]
    for name, code in {"A": 65, "V": 86, "a": 97, "f": 102, "i": 105, "acute": 180, "f_i": -1, "a.sc": -1}.items():
        steps.append(("create_glyph", {"name": name, "codepoint": code, "width": 500}))
        steps.append(("set_outline", {"glyph": name, "contours": square}))
    run(*steps)
    return run

"""MCP server: exposes every function in tools.py and runs it in a FontForge process."""
import base64
import functools
import glob
import json
import os
import shutil
import subprocess
import threading
from pathlib import Path

import anyio
from mcp.server.mcpserver import Image, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from . import tools

TIMEOUT = 600  # seconds before a stuck FontForge operation is killed

INSTRUCTIONS = """Create, inspect, edit and export fonts with FontForge.
Start with open_font or new_font; both return a font id ("f1"). `font` may be omitted while one font is open.
Edits stay in memory until save_font (.sfd project) or generate_font (.otf/.ttf/.woff2...).
Use render_text to look at the result. Prefer the specific tools; call_font, call_glyphs, call_outline and
call_module reach every other FontForge method, api_help lists them, and run_python handles anything else."""


def find_fontforge():
    if path := os.environ.get("FONTFORGE_PATH") or shutil.which("fontforge"):
        return path
    found = [p for d in "CDEFGH" for p in glob.glob(f"{d}:/Program Files*/FontForgeBuilds/bin/fontforge.exe")]
    found += glob.glob("/Applications/FontForge.app/Contents/Resources/opt/local/bin/fontforge")
    if not found:
        raise ToolError("FontForge not found. Install it from https://fontforge.org or set FONTFORGE_PATH.")
    return found[0]


class Bridge:
    def __init__(self):
        self.process = None
        self.lock = threading.Lock()

    def call(self, tool, args):
        with self.lock:
            if self.process is None or self.process.poll() is not None:
                fontforge = find_fontforge()
                # Like FontForge's own launcher: without these it cannot find potrace to trace bitmaps.
                path = os.path.dirname(fontforge) + os.pathsep + os.environ.get("PATH", "")
                self.process = subprocess.Popen(
                    [fontforge, "-lang=py", "-script", str(Path(__file__).with_name("worker.py"))],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    env={"AUTOTRACE": "potrace", **os.environ, "PATH": path},
                )
            timer = threading.Timer(TIMEOUT, self.process.kill)
            timer.start()
            try:
                self.process.stdin.write(json.dumps({"tool": tool, "args": args}).encode() + b"\n")
                self.process.stdin.flush()
                line = self.process.stdout.readline()
            except OSError:
                line = b""
            finally:
                timer.cancel()
            if not line:
                self.process.kill()
                self.process = None
                raise ToolError(
                    f"FontForge crashed or exceeded {TIMEOUT}s during {tool}. Unsaved fonts are lost; "
                    "it restarts on the next call, so open your fonts again."
                )
        return json.loads(line)


bridge = Bridge()
mcp = MCPServer("fontforge", instructions=INSTRUCTIONS)


def expose(fn):
    @functools.wraps(fn)
    async def proxy(**args):
        reply = await anyio.to_thread.run_sync(bridge.call, fn.__name__, args)
        log = f"\n\nFontForge messages:\n{reply['log']}" if reply["log"] else ""
        if "error" in reply:
            raise ToolError(reply["error"] + log)
        result = reply["result"]
        if isinstance(result, dict) and "png" in result:
            return Image(data=base64.b64decode(result["png"]), format="png")
        return json.dumps(result, ensure_ascii=False) + log

    mcp.add_tool(proxy, annotations=ToolAnnotations(read_only_hint=fn.read_only, open_world_hint=False))


for function in tools.TOOLS.values():
    expose(function)


def main():
    mcp.run()


if __name__ == "__main__":
    main()

# fontforge-mcp

An MCP server that lets an AI assistant create, inspect, edit and export fonts with [FontForge](https://fontforge.org).

## Setup

You need FontForge and [uv](https://docs.astral.sh/uv/). FontForge is found on `PATH` or in its usual install folder;
otherwise set `FONTFORGE_PATH` to the `fontforge` executable.

Claude Code picks up [.mcp.json](.mcp.json) when started in this folder. To use the server from any folder:

```
claude mcp add --scope user fontforge -- uv run --directory <this folder> fontforge-mcp
```

Other MCP clients take the same command: `uv run --directory <this folder> fontforge-mcp`.

## Tools

| Area | Tools |
|---|---|
| Files | `new_font` `open_font` `list_fonts` `save_font` `generate_font` `close_font` |
| Font and glyph data | `font_info` `set_font_properties` `list_glyphs` `glyph_info` `set_glyph_properties` `create_glyph` `remove_glyphs` |
| Outlines | `get_outline` `set_outline` `import_outline` `export_glyph` `transform_glyphs` `render_text` `validate_font` |
| Layers and guides | `add_layer` `remove_layer` `copy_layer` `get_guides` `set_guides` |
| OpenType | `list_lookups` `add_substitution` `set_kerning` `apply_features` `get_features` |
| Everything else | `call_font` `call_glyphs` `call_outline` `call_module` `api_help` `run_python` |

FontForge has over 300 methods and properties. Giving each its own tool would flood the assistant's context, so common
jobs have a tool and the `call_*` tools reach every other method by name. `api_help` lists them, and `run_python` runs
a script inside FontForge.

## Skill

[.claude/skills/fontforge](.claude/skills/fontforge/SKILL.md) teaches Claude to use these tools well: the order of work,
letter proportions, spacing, kerning, naming, licences and export, with tested recipes. Claude Code loads it in this
folder. To have it everywhere, copy the folder to `~/.claude/skills/`.

## Good to know

- Edits stay in memory until `save_font` or `generate_font`. Existing files are only replaced with `overwrite=true`.
- FontForge cannot write variable axes or colour glyphs (`COLR`, `SVG`, `sbix`, `CBDT`) and drops them silently.
  Opening such a font reports it, and exporting is refused unless `allow_loss=true`. Exports made inside `run_python`
  are not checked.
- `run_python` runs any code with your user's permissions, and other tools read and write files. Approve calls accordingly.
- FontForge runs in its own process. If it crashes or an operation takes over 10 minutes, the server reports it and
  restarts FontForge on the next call; unsaved fonts are lost.
- `.sfd` files can hide Python code that FontForge normally runs when opening them. This server blocks that.
- `render_text` shows advance widths only, without kerning or ligatures.
- FontForge has no window here, so functions that open dialogs or menus return an error.

## Development

```
uv run pytest
```

[tools.py](src/fontforge_mcp/tools.py) holds every tool: the [server](src/fontforge_mcp/server.py) reads the signatures
and the [worker](src/fontforge_mcp/worker.py) runs them inside FontForge. Tests need FontForge installed.

## Licence

[MIT](LICENSE)

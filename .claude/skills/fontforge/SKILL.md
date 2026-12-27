---
name: fontforge
description: Design, edit, inspect and export fonts with the fontforge MCP server, with type-design guidelines for doing it well. Use this whenever the user wants to make or change a font or typeface in any way - draw letters, turn SVG icons or a logo into an icon font, add glyphs, accents or symbols, fix spacing or kerning, add ligatures or other OpenType features, make a bold, italic or small-caps version, rename or merge fonts, convert between TTF, OTF, WOFF and WOFF2, shrink a web font, check a font for errors, or set line spacing, naming and licence data - even if they never mention FontForge, and whenever a .ttf, .otf, .woff, .woff2, .sfd or .ufo file has to be opened or edited.
---

# Making fonts with the fontforge server

The tools are named `mcp__fontforge__*`. If they are missing, the server is not connected: start Claude Code in the
fontforge-mcp project folder and approve the server, or register it with
`claude mcp add --scope user fontforge -- uv run --directory <project folder> fontforge-mcp`, then start a new session.
FontForge itself must be installed.

## Where to look

Read the reference that fits the job before starting; each is short.

| The job | Read |
|---|---|
| Draw letters, choose proportions, space, kern, accents, bold, italic | [references/design.md](references/design.md) |
| Exact call sequences: new typeface, icons from SVG, features, editing an existing font, web fonts, Arabic | [references/recipes.md](references/recipes.md) |
| Line spacing, names, weights, licence, export formats, release checks | [references/production.md](references/production.md) |
| Arguments of FontForge methods reached through `call_font` and the other `call_*` tools | [references/methods.md](references/methods.md) |

## How the server works

- Fonts stay open in memory under ids (`f1`, `f2`). `font` can be left out while exactly one is open.
- Nothing is on disk until `save_font` (the editable `.sfd` project) or `generate_font` (the finished font). If FontForge
  crashes, unsaved work is gone, so save after each stage and before heavy operations.
- Coordinates are font units, y pointing up from the baseline. Draw outer contours clockwise and holes
  counter-clockwise; export converts this for each format.
- Pick the most specific tool. Then `call_font` (many glyphs, use `select`), `call_glyphs` (glyph methods),
  `call_outline` (one layer or contour), `call_module`. Use `run_python` for loops and calculations, such as building many
  letters from shared measurements; it saves dozens of calls.
- `glyphs` and `select` take glyph names (`"A"`, `"eacute"`, `"a.sc"`), or `["*"]` for every glyph.
- **Look at the result.** Call `render_text` after every change to a shape. Numbers do not show a lump in a curve or an
  uneven rhythm. It shows no kerning, ligatures or other features: for those use the proof page below.

## Making a typeface: the order that works

Each stage depends on the one before, so fixing the early ones first avoids redoing everything after.

1. **Brief.** Settle family name, style, purpose (text, display, icons), character set and formats. Ask only what you
   cannot sensibly choose. Start small: a good A-Z a-z 0-9 with basic punctuation beats a large uneven set.
2. **Set up.** `new_font`, then line metrics, names, and `set_guides` for x-height, cap height, ascender and descender.
3. **H, O, n, o first.** These fix stem weight, roundness, height and width for all other letters. Render them together
   and correct them until they look like one family. Do not go on before that.
4. **Derive the rest** from those shapes, reusing the same measurements (design.md says which letter comes from which).
   For sans and monoline designs, [scripts/letters.py](scripts/letters.py) draws bowls, arches, S, e and diagonals; recipes.md
   shows it in use.
5. **Space** the letters, then **kern** the few pairs still wrong. Kerning cannot repair bad spacing.
6. **Accents and features**, once the base letters are final.
7. **Clean, check, export, proof**, as below.

## Finishing a font

1. `save_font` to `.sfd` first. The next steps flatten shapes, and that file is what you edit later.
2. With `select: ["*"]`, `call_font` in this order: `unlinkReferences` (only if parts of a composite overlap),
   `removeOverlap`, `simplify` with `[0.5]`, `addExtrema`, `round`, `correctDirection`. Overlaps go first, because
   `correctDirection` turns overlapping parts into holes.
3. `validate_font` until it returns `{}`, then `render_text` once more, because clean-up can damage a shape.
4. `autoHint`, then export `.otf`; `autoInstr`, then export `.ttf` and `.woff2`. Skip hinting for icon fonts and fonts only
   used large. After `autoInstr`, `validate_font` reports `maxp: ...` for every glyph; that is a false alarm.
5. Do not save over the `.sfd` afterwards; close with `discard_changes`. Open each exported file and validate that.
6. Copy [assets/proof.html](assets/proof.html) next to the exported font and open `proof.html?font=Name.woff2`. It shows
   spacing strings, kerning on and off, and sizes. For a font with few letters pass your own words with `&text=...`.
   `&features=liga,ss01` shows features, `&dir=rtl` is for Arabic or Hebrew. Letters that appear in a different typeface
   there are missing from the font.

## Traps

All of these were seen with FontForge 20251009.

- **Variable and colour fonts lose their axes or colours.** `open_font` reports `lost_on_export` and exports are refused.
  Tell the user what would be lost and pass `allow_loss=true` only if they agree. To only cut such a font down or convert
  it, use fontTools instead (recipes.md, "Shrink or convert"), which keeps everything.
- **Fonts belong to someone.** Before changing a font, read its `copyright` and its licence entries in `sfnt_names`. Many
  commercial and system fonts forbid modification, and open-licensed ones often need a new name (production.md). Say so to
  the user.
- **The default copyright contains the computer's user name.** Set `copyright` in every new font.
- **Default line spacing is poor**: it follows the tallest glyph drawn so far. Set it explicitly (production.md).
- **Same-width fonts break as TrueType.** If every glyph is either one shared width or zero, `.ttf` and `.woff2` get wrong
  widths: icons can collapse to 0, zero-width accents become full width. Give one glyph, such as the space, a different
  width, or for monospaced fonts export `.otf`.
- **Moving or scaling changes every layer.** `call_font transform` with `[[...matrix], ["activeLayer"]]` changes only the
  active one.
- **`stroke` grows outward by half the pen width**, and mitred points (A, V, W) stick out much further. Check
  `boundingBox` and move the point inward (recipes.md).
- **`autoKern` over-tightens.** Treat it as a list of candidate pairs and set the values yourself.
- **In `run_python`** use the provided `export(glyph, path)` instead of `glyph.export()`, assign `glyph.hhints` instead of
  calling `addHint()`, and never read `font.layers[name]`: these break the glyph, hang, or crash.

## Before saying it is done

- `validate_font` returns `{}`, or you have told the user what is left and why.
- You looked at a render of every glyph you made or changed, and at real words.
- `list_glyphs` contains every character that was asked for, plus `space` and a drawn `.notdef`.
- Names, weight, copyright and line metrics are set, and the exported file opens again with `open_font`.
- Tell the user where the `.sfd` and exported files are, and what you did not check. Say plainly that spacing and shapes
  deserve a look by eye: a clean validation says nothing about beauty.
- If you had to choose for the user (licence, copyright line, codepoints), list those choices.

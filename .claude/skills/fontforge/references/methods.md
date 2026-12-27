# Arguments of FontForge methods

`api_help` lists every method but not its arguments. These are the ones worth knowing, from the
[FontForge documentation](https://fontforge.org/docs/scripting/python/fontforge.html). `[ ]` marks optional ones; names with
`=` go into `kwargs`. JSON lists stand for tuples. In arguments, `{"glyph": "A"}`, `{"font": "f2"}`, `{"outline": "A"}` and
`{"base64": "..."}` stand for a glyph, a font, a glyph's contours and raw bytes.

## call_font (acts on `select`)

| Method | Arguments |
|---|---|
| `stroke` | `"circular", width [, cap, join]`; `"elliptical", width, height, angle [, cap, join]`; `"calligraphic", width, height, angle`. Cap: nib, butt, round, bevel. Join: nib, bevel, miter, round, arcs. Angle in radians. `removeinternal=`, `removeexternal=` keep one side only. `removeoverlap=` layer, contour or none; `"contour"`, then `round` and `removeOverlap`, gave the cleanest curves |
| `transform` | `matrix [, flags]`; flags activeLayer, guide, noWidth, round, simplePos, kernClasses |
| `simplify` | `error [, flags]`; flags mergelines, smoothcurves, forcelines, ignoreextrema, setstarttoextremum, removesingletonpoints. 0.5-1 tidies, 2+ changes shapes |
| `round` | `[factor]`; none for whole numbers |
| `changeWeight` | `amount [, "LCG" or "CJK" or "auto"]`; negative makes lighter |
| `condenseExtend` | `counter_scale, counter_add [, side_scale, side_add]`; changes width, keeps stems |
| `italicize` | `italic_angle=-9`, `a=True` one-storey a, `f=` 0 to 2, `lc_condense=`, `uc_condense=` |
| `addSmallCaps` | none, or `scheight=`, `capheight=`, `lcstem=`, `ucstem=`, `symbols=True` |
| `autoWidth` | `gap [, minBearing=, maxBearing=]`; `gap` is the total between two glyphs |
| `autoKern` | `subtable, separation [, left names, right names, minKern=, onlyCloser=, touch=]` |
| `addLookup` | `name, type, flags, features`; features `[["kern", [["latn", ["dflt"]]]]]`; flags ignore_marks, ignore_ligatures, ignore_bases, right_to_left |
| | Types: gsub_single, gsub_multiple, gsub_alternate, gsub_ligature, gsub_contextchain, gpos_single, gpos_pair, gpos_cursive, gpos_mark2base, gpos_mark2ligature, gpos_mark2mark, gpos_contextchain |
| `addLookupSubtable` | `lookup, subtable` |
| `addKerningClass` | `lookup, subtable, first classes, second classes, offsets`; the first second-class is empty (`[]`); offsets has one number per combination, row by row |
| `addAnchorClass` | `subtable, class` |
| `mergeFonts` | `path`, or `{"font": "f2"}` |
| `interpolateFonts` | `fraction, path`; crashes FontForge on some fonts, so prefer the loop in recipes.md, "A family of weights" |
| `generate` | `path`, `bitmap_type=`, `flags=`, `layer=`, `namelist=` |
| | Flags: opentype, old-kern, dummy-dsig, no-FFTM-table, round, no-hints, no-flex, omit-instructions, short-post, apple, symbol, PfEd-comments |
| `generateTtc` | `path, [fonts]`, `ttcflags=["merge"]` shares equal data |
| `compareFonts` | `{"font": "f2"}, report path, ["outlines", "names", "gpos", "gsub"]` |
| `printSample` | `"fontdisplay" or "chars" or "waterfall" or "fontsample", sizes, text, output path` |
| `cidConvertTo` | `"Adobe", "Japan1", 6`. Do not export with ordering `Identity`: it hung for minutes |
| No arguments | `removeOverlap`, `intersect`, `addExtrema`, `correctDirection`, `canonicalContours`, `unlinkReferences`, `build`, `autoHint`, `autoInstr`, `buildOrReplaceAALTFeatures`, `replaceWithReference`, `clear`, `copy`, `paste` |

## call_glyphs

| Method | Arguments |
|---|---|
| `addReference` | `name [, matrix]`; matrix `[xx, xy, yx, yy, dx, dy]`, so `[1, 0, 0, 1, 120, 0]` moves right |
| `addAnchorPoint` | `class, "base" or "mark" or "ligature" or "basemark" or "entry" or "exit", x, y [, ligature part]` |
| `addPosSub` | single: `subtable, glyph`; ligature, multiple, alternate: `subtable, [glyphs]`; kerning: `subtable, other, amount`; single position: `subtable, dx, dy, dwidth, dheight` |
| `getPosSub`, `removePosSub` | `subtable`, or `"*"` |
| `appendAccent` | `name=`; only for a glyph that already refers to its base letter |
| `transform` | `matrix`; moves every layer |
| No arguments | `clear`, `unlinkRef`, `boundingBox`, `autoHint`, `autoInstr`, `addExtrema` |

## call_outline (one layer, or one contour with `contour`)

`transform [matrix]`, `boundingBox`, `reverseDirection`, `isClockwise`, `makeFirst [index]`, `insertPoint [[x, y, on_curve]]`,
`xBoundsAtY [y]`, `yBoundsAtX [x]` (outer limits of the shape at that line), `selfIntersects`, `stemControl [scale]`,
`exclude [{"outline": "B"}]` (called on A it leaves B minus A, so call it on the cutter), `interpolateNewLayer [{"outline": "B"}, 0.5]`.

## Reading errors

- `font must be one of the open fonts`: several are open, or none; pass `font`.
- `Glyph object is not valid`: a script used `glyph.export()` or a closed font. Close the font and open the last `.sfd`.
- `FontForge crashed or exceeded 600s`: reopen from the last save and do the step on fewer glyphs to find the culprit.
- `nothing was imported`: the SVG has no visible shapes, or a bitmap needs `autotrace`.
- `FontForge messages` after a successful result are often harmless notes about old tables; read them, then judge.

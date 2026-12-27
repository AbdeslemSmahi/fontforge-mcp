# Recipes

Every call here has been run against FontForge 20251009. Contents: new typeface, icons from SVG, accents, OpenType
features, kerning by class, changing an existing font, a family of weights, monospaced, shrink or convert, Arabic, tracing a
scan, merging.

## New typeface from centre lines

Drawing the middle of each stroke and letting FontForge add the thickness is the quickest way to consistent stems. It suits
sans, rounded and monoline designs. High-contrast serifs need real outlines through `set_outline`.

[scripts/letters.py](../scripts/letters.py) has the helpers, so nobody has to work out the curves again. After `new_font`,
metrics and names (production.md), load it with `run_python`, then draw. Definitions stay available in later calls. The
numbers below make a plain geometric sans; change them to fit the brief instead of keeping them.

```python
exec(open(r"SKILL_FOLDER/scripts/letters.py", encoding="utf-8").read())
font = fonts["f1"]
CAP, XH, OVER, ASC = 700, 500, 12, 740

pen(90)                                                     # capitals; sets W, H2 (half a stem), V2 (half a bar)
draw("H", [(H2, 0), (H2, CAP)], [(560 - H2, 0), (560 - H2, CAP)], [(H2, 360), (560 - H2, 360)])
draw("O", ring(0, 740, -OVER, CAP + OVER))
draw("C", cee(0, 700, -OVER, CAP + OVER))
draw("S", ess(456, CAP))
draw("E", [(H2, 0), (H2, CAP)], *[[(H2, y), (x, y)] for x, y in ((410, CAP - V2), (378, 360), (418, V2))])
solid("N", box(0, 0, W, CAP), box(580 - W, 0, 580, CAP), slash(0, CAP, 580, 0))
solid("Z", box(10, CAP - 2 * V2, 500, CAP), box(0, 0, 510, 2 * V2), slash(0, 2 * V2, 500, CAP - 2 * V2))
draw("D", [(H2, 0), (H2, CAP)], lobe(0, 610, 0, CAP))
draw("R", [(H2, 0), (H2, CAP)], lobe(0, 432, 280, CAP))
solid("R", slash(205, 280 + V2, 462, 0), add=True)
draw("K", [(H2, 0), (H2, CAP)], [(0.6 * W, 250), (500, CAP + 60)], [(210, 390), (510, -60)], low=0, high=CAP)
top = apex(250, CAP + OVER)                                 # A V W: sharp corner exactly on the overshoot line
foot = 250 * 60 / top                                       # legs run 60 past the line, then low / high cut them flat
draw("A", [(30 - foot, -60), (280, top), (530 + foot, -60)], [(110, 210), (450, 210)], low=0)
draw("V", [(30 - foot, CAP + 60), (280, CAP - top), (530 + foot, CAP + 60)], high=CAP)

pen(85)                                                     # lowercase a little lighter
draw("n", [(H2, 0), (H2, XH)], arch(0, 440))
draw("h", [(H2, 0), (H2, ASC)], arch(0, 440))
draw("o", ring(0, 536, -OVER, XH + OVER))
draw("e", *eye(0, 520, -OVER, XH + OVER, bar=262))
draw("a", [(500 - H2, 0), (500 - H2, XH)], bowl(0, 500, -OVER, XH + OVER))
draw("b", [(H2, 0), (H2, ASC)], bowl(0, 500, -OVER, XH + OVER, "left"))
draw("s", ess(372, XH))
draw("t", [(125 + H2, 0), (125 + H2, 660)], [(0, XH - V2), (320, XH - V2)])
draw("i", [(H2, 0), (H2, XH)])
dot("i", 104, H2 - 52, 600, add=True)
turned = font["n"].foreground                               # u is n turned round
turned.transform((-1, 0, 0, -1, 0, XH))
glyph("u").foreground = turned

dot(".", 112, 0, -4)
solid("acutecomb", [(-74, 575), (14, 735), (112, 735), (-4, 575)])
solid(".notdef", box(50, 0, 450, 700), holes=[box(110, 60, 390, 640)])
for code in (0x20, 0xA0):
    font.createChar(code).width = 265

for row in """H 85 85|O 42 42|C 42 38|S 40 42|E 85 42|N 80 80|Z 38 38|D 85 42|R 85 14|K 85 10|A 10 10|V 10 10
n 74 68|h 78 68|o 38 38|e 38 34|a 38 74|b 78 38|s 34 34|t 14 14|i 78 74|u 68 74|period 48 48""".replace("\n", "|").split("|"):
    name, left, right = row.split()
    font[name].left_side_bearing, font[name].right_side_bearing = int(left), int(right)
font["acutecomb"].width, font[".notdef"].width = 0, 500
font.createChar(0xE9).build()
{g.glyphname: (g.width, g.boundingBox()) for g in font.glyphs()}
```

`SKILL_FOLDER` is the folder that holds SKILL.md. Check the boxes against the target heights, then `render_text` at 160 or
more. Other letters follow the same way: q d p from `bowl`, P B from `lobe`, c from `cee`, G from `cee` plus a bar, m from
two `arch` calls, w W from two apexes, x X from two `slash` shapes, k like K. For a rounded look use `cap="round", join="round"` and no cutting; round ends add half the
pen beyond the end point.

Overlap removal can now and then bend a curve that passes close to a corner, and `validate_font` does not notice. Look at
each finished letter large, and if a counter has a dent, move one stroke by a few units.

## Icons from SVG

An inline SVG is usually better for a website: it needs no font, has a real text alternative and can use several colours.
Mention that once. An icon font still makes sense for apps, documents and tools that only take fonts.

Prepare: one colour, square `viewBox` that is the same for all icons. Strokes are converted automatically.

1. `new_font` with the family name, then `set_font_properties`. The `viewBox` is fitted to the em, its top on the ascent
   (800) and its bottom on the descent (-200), so icons sit like text and these numbers match:

```json
{"copyright": "Copyright 2026 The MyIcons Project Authors", "os2_use_typo_metrics": 1,
 "os2_typoascent_add": 0, "os2_typoascent": 800, "os2_typodescent_add": 0, "os2_typodescent": -200, "os2_typolinegap": 0,
 "hhea_ascent_add": 0, "hhea_ascent": 800, "hhea_descent_add": 0, "hhea_descent": -200, "hhea_linegap": 0,
 "os2_winascent_add": 0, "os2_winascent": 800, "os2_windescent_add": 0, "os2_windescent": 200}
```

2. `create_glyph` `{"name": "space", "codepoint": 32, "width": 250}`. Needed: with only same-width icons, TrueType export
   damages the widths. Add a `.notdef` too (production.md).
3. Per icon: `create_glyph` `{"name": "icon_home", "codepoint": 57344, "width": 1000}` counting up from 57344 (U+E000, the
   private range), then `import_outline` with its path. The `icon_` prefix keeps an icon called `x` apart from the letter.
4. Only if people should be able to type an icon by name: make the letters as empty, narrow glyphs with `run_python`,
   then pass its result as `rules` to `add_substitution` with kind `ligature` and feature `liga`.

```python
f = list(fonts.values())[0]
names = [g.glyphname[5:] for g in f.glyphs() if g.glyphname.startswith("icon_")]
for c in set("".join(names)):
    f.createChar(ord(c)).width = 100
{"icon_" + n: [f[ord(c)].glyphname for c in n] for n in names}
```

5. `save_font`, clean up as in SKILL.md "Finishing a font" without the hinting, `render_text` with the icon glyph names.
6. `generate_font` `.woff2` and `.ttf`, then look at them in a browser. The proof page needs
   `?font=MyIcons-Regular.woff2&text=home%20search&features=liga`; without `text` it shows no icons.
7. Give the user the list of names and codes, and this CSS. The last line of `.icon` matters: letter-spacing or uppercase
   set further up the page otherwise makes typed names vanish or turn into plain letters.

```css
@font-face { font-family: "MyIcons"; src: url("MyIcons-Regular.woff2") format("woff2"); font-display: block; }
.icon { font-family: "MyIcons"; font-style: normal; font-weight: 400; line-height: 1;
        letter-spacing: 0; text-transform: none; white-space: nowrap; font-variant-ligatures: common-ligatures; }
.icon-home::before { content: "\e000"; }
```

```html
<button aria-label="Home"><span class="icon icon-home" aria-hidden="true"></span></button>
<button><span class="icon" aria-hidden="true">home</span> Home</button>   <!-- typed name -->
```

Tell them typed names must match exactly, in lower case; a misspelt name shows only blank space.

## Accents

Quick: draw `acutecomb` (codepoint 769, width 0, centred on x = 0, sitting above x-height), then
`create_glyph` `{"name": "eacute", "codepoint": 233}` and `call_font` `build` with `select: ["eacute"]`. The result is made
of references, and its width follows the base letter. `build` replaces whatever the glyph contained.

Exact: add anchors first, then build. This also lets apps stack marks freely:

```
feature mark {
  markClass [acutecomb gravecomb] <anchor 0 540> @top;
  pos base [a e o n] <anchor 230 540> mark @top;
} mark;
```

The anchor on the mark is laid over the anchor on the base. Give each base its own x, at its optical centre.

## OpenType features

`apply_features` takes Adobe feature code, the most compact way for anything beyond simple cases:

```
languagesystem DFLT dflt;
languagesystem latn dflt;
feature liga { sub f i by f_i; } liga;
feature tnum { sub [zero one two] by [zero.tnum one.tnum two.tnum]; } tnum;
feature ss01 { sub a by a.ss01; } ss01;
feature smcp { sub [a b c] by [a.sc b.sc c.sc]; } smcp;
feature calt { sub n' o by n.ss01; } calt;
```

Check `added_lookups` in the answer: if it is empty, FontForge did not understand the code and added nothing, without
an error; the messages below the answer say where. Every glyph named must exist first. The `languagesystem` lines belong in every block of code you apply: without them the
features are registered only for the default script. Applying the same feature twice adds a second lookup; remove the old one with
`call_font removeLookup [name]` (names from `list_lookups`).

Common tags: `liga` ligatures, `calt` contextual, `kern`, `mark`, `smcp` / `c2sc` small capitals, `onum` / `lnum` old-style
and lining figures, `pnum` / `tnum` proportional and tabular, `frac`, `sups`, `case`, `zero` slashed zero, `ss01`-`ss20`
style sets, `locl` language forms. `call_font addSmallCaps` draws draft small capitals and adds both features.

## Kerning by class

```
languagesystem DFLT dflt;
languagesystem latn dflt;
@A = [A Aacute Agrave]; @V = [V W]; @T = [T]; @o = [a c e o];
feature kern {
  pos A V -90;                      # exceptions for single pairs go above the class rules
  pos @A @V -80;  pos @V @A -80;
  pos @A @T -70;  pos @T @A -70;
  pos @T @o -80;
} kern;
```

`set_kerning` is simpler for a handful of pairs. To get candidates, make
a `gpos_pair` lookup and run `call_font autoKern` `["kern-1", 90, [left names], [right names]]` with
`{"minKern": 10, "onlyCloser": true}`, read them with `call_glyphs getPosSub ["*"]`, then write your own, usually much
smaller, values.

## Changing an existing font

1. `open_font`, `font_info` with `["*name*", "copyright", "sfnt_names", "os2_*", "em"]`. Check the licence and
   `lost_on_export`. Tell the user what you found before editing.
2. `save_font` to a new `.sfd` straight away, so the original is never touched.
3. Rename it (production.md) unless it is the user's own font.
4. When adding glyphs, measure the font first: `call_outline boundingBox` on H, x, O and o, stems with `get_outline` on H
   and n, side bearings with `glyph_info`. Draw to those numbers. Its `em` may be 2048, so scale values from this skill.
5. Edits to a base letter reach its accented forms through references. Edits to a composite need `unlinkRef` first.
6. Render old and new glyphs side by side in words.

## A family of weights

Draw Regular fully, then for Bold open the Regular `.sfd`, save it under a new name and use `changeWeight`, or run the
centre-line script again with a larger `W` and slightly wider letters. Keep heights, metrics and glyph set identical in
all styles. Set names, weight and style bits per style (production.md).

A middle weight from two drawings with the same points in the same order: open a copy of Regular as `f1` and Bold as `f2`,
then `run_python`. (Avoid `interpolateFonts`: on some fonts it crashes FontForge, and unsaved work
is lost.)

```python
a, b, t = fonts["f1"], fonts["f2"], 0.5
skipped = []
for g in a.glyphs():
    if not g.foreground.isEmpty() and g.glyphname in b:
        other = b[g.glyphname]
        if [len(c) for c in g.foreground] != [len(c) for c in other.foreground]:
            skipped.append(g.glyphname); continue
        width = round(g.width + t * (other.width - g.width))
        g.foreground = g.foreground.interpolateNewLayer(other.foreground, t)
        g.width = width
skipped
```

Draw the skipped glyphs by hand, run `build` again on accented ones, and set the kerning anew.

## Monospaced

Choose one width, about 600, and fit every letter to it: wide ones (m, w, M, W) get thinner strokes, narrow ones (i, l, 1, r)
get serifs or long feet. Make 0 different from O, and 1, l and I from each other. Set `os2_panose` to
`[2, 0, 5, 9, 0, 0, 0, 0, 0, 0]`. Export `.otf`: with zero-width accents, TrueType export gives those accents the full width.

## Shrink or convert

If only the format or the character set changes, do not use FontForge; it rebuilds the font. fontTools keeps hinting,
features, variable axes and colours:

```
uv run --with "fonttools[woff]" pyftsubset Font.ttf --unicodes="U+0020-007E,U+00A0-00FF,U+2013-2014,U+2018-201D,U+20AC" --layout-features="*" --flavor=woff2 --output-file=Font.woff2
uv run --with "fonttools[woff]" fonttools ttLib.woff2 compress Font.ttf
```

The first cuts to the listed characters, the second only converts. Cutting counts as modifying the font for licence purposes.

## Arabic

Each joining letter needs four shapes: the encoded isolated one, and unencoded `.init`, `.medi`, `.fina` glyphs. Strokes
that connect must meet exactly at the glyph edge (side bearing 0) at the same height in every letter, or joins show.

```
languagesystem DFLT dflt;
languagesystem arab dflt;
feature init { sub [uni0628 uni0644] by [uni0628.init uni0644.init]; } init;
feature medi { sub uni0628 by uni0628.medi; } medi;
feature fina { sub [uni0628 uni0627] by [uni0628.fina uni0627.fina]; } fina;
feature rlig { sub uni0644.init uni0627.fina by uni0644_uni0627; } rlig;
```

Lam-alef is mandatory. Place dots and vowel marks with `mark` anchors. Arabic usually needs more room above and below than Latin.
Check with the proof page, `&dir=rtl&text=...`. Other joining and Indic scripts need more features than this;
look up the script's OpenType development page first.

## Tracing a scan or bitmap

`import_outline` with `autotrace: true` on a clean, high-contrast, black-on-white picture of one letter, at least 500 pixels
high. The image is fitted to the em, so scale and move it to the cap or x-height afterwards with `transform_glyphs`.
Then `simplify` `[2]`, `addExtrema`, `round`. Expect to redraw: a trace copies every flaw of the scan.

## Merging

`call_font mergeFonts ["other.ttf"]` adds the glyphs missing from the open font. Match `em` first
(`set_font_properties {"em": 1000}` rescales) and check that both licences allow it. For a collection:
`call_font generateTtc ["Family.ttc", [{"font": "f2"}]]`.

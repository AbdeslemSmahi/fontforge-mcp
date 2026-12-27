# From drawing to finished font

Contents: line spacing, names and weights, version, licence, glyph set, formats, release checks. Values in 1000 em; scale
them for other sizes.

## Line spacing

Three sets of numbers exist because macOS, Windows and browsers read different ones. Make them agree, or lines jump between
programs. Google Fonts' rules, which work everywhere:

- Typo and hhea are identical, with line gap 0. Ascender plus descender is about 120-130 % of the em.
- The ascender clears the tallest accented capital (at least À, better Ắ). The descender clears g, p, y.
- Win covers the highest and lowest points of the whole font, or Windows cuts them off.
- All styles of a family use the same values.

```json
{"os2_use_typo_metrics": 1,
 "os2_typoascent_add": 0, "os2_typoascent": 950, "os2_typodescent_add": 0, "os2_typodescent": -250, "os2_typolinegap": 0,
 "hhea_ascent_add": 0, "hhea_ascent": 950, "hhea_descent_add": 0, "hhea_descent": -250, "hhea_linegap": 0,
 "os2_winascent_add": 0, "os2_winascent": 1050, "os2_windescent_add": 0, "os2_windescent": 260,
 "os2_xheight": 500, "os2_capheight": 700}
```

Pass this to `set_font_properties`, adjusted. The `_add` switches matter: at 1, FontForge treats the number as an offset to
its own guess. Win descent is positive, the other descents negative. When editing a released font keep its line spacing,
because documents would reflow. Set x-height and cap height to the flat heights; left alone, FontForge measures what is there and
can pick a round letter with its overshoot.

## Names and weights

Old programs know only four styles per family: Regular, Italic, Bold, Bold Italic. Other weights become their own family
for them, plus a "preferred" pair that modern programs use.

| Style | `familyname` | SubFamily | `os2_weight` | `os2_stylemap` | `macstyle` |
|---|---|---|---|---|---|
| Regular | Demo | Regular | 400 | 64 | 0 |
| Italic | Demo | Italic | 400 | 1 | 2 |
| Bold | Demo | Bold | 700 | 32 | 1 |
| Bold Italic | Demo | Bold Italic | 700 | 33 | 3 |
| SemiBold | Demo SemiBold | Regular | 600 | 64 | 0 |

Weights: Thin 100, ExtraLight 200, Light 300, Regular 400, Medium 500, SemiBold 600, Bold 700, ExtraBold 800, Black 900.

Example for SemiBold, all through `set_font_properties`:

```json
{"fontname": "Demo-SemiBold", "familyname": "Demo SemiBold", "fullname": "Demo SemiBold", "weight": "SemiBold",
 "os2_weight": 600, "os2_stylemap": 64, "macstyle": 0, "version": "1.000",
 "copyright": "Copyright 2026 The Demo Project Authors", "os2_vendor": "NONE", "os2_fstype": 0,
 "sfnt_names": [["English (US)", "SubFamily", "Regular"], ["English (US)", "Preferred Family", "Demo"],
  ["English (US)", "Preferred Styles", "SemiBold"], ["English (US)", "Version", "Version 1.000"],
  ["English (US)", "Designer", "Name"], ["English (US)", "License", "..."], ["English (US)", "License URL", "..."]]}
```

For the four basic styles leave the two "Preferred" entries out. For italics also set `italicangle`, a negative number.
`fontname` has no spaces, at most 63 characters, and is `Family-Style`. Keep family plus style within 32
characters, in plain letters and digits. Width words such as Condensed belong in the family name. Ask the user whose name goes into
copyright and designer; never take it from the computer or from an email address. If nobody can answer, use
"Copyright <year> The <Family> Project Authors", leave the designer out, and say so.

`os2_fstype` 0 allows embedding everywhere, 8 editable, 4 preview and print, 2 forbids it.

Version: raise the whole number for changes that break layouts, the first decimal for a new character set, the second for a
few new glyphs, the third for data fixes.

## Licence

Not legal advice; when it matters, the user should read the licence itself.

- Your own font: ask how it should be licensed. "Free for anyone" normally means the SIL Open Font License (OFL): use it and
  say so. Save the [official text](https://openfontlicense.org/documents/OFL.txt) as `OFL.txt` beside the font with the
  copyright line filled in, set License to "This Font Software is licensed under the SIL Open Font License, Version 1.1."
  and License URL to `https://openfontlicense.org`. Take a copyright line the user dictates word for word.
- Changing an OFL font is allowed. The result must stay under the OFL and keep the copyright notices. If the licence lists
  Reserved Font Names, the changed font must not use them, not even as part of the name, and cutting characters for the
  web counts as a change. It may be sold as part of a bigger package, not on its own.
- Commercial and system fonts (Arial, Georgia, Segoe UI ...) generally may not be modified or converted. Opening them to
  look is one thing; say clearly before producing a changed copy.

## Glyph set

A useful order: ASCII (U+0020-007E), then U+00A0-00FF for Western Europe with `“ ” ‘ ’ – — … • €`, then the rest of the Latin
letters the user's languages need. Google Fonts asks for its "GF Latin Core" set as a minimum
([lists](https://github.com/googlefonts/glyphsets)). Check coverage by codepoint with `run_python`:

```python
f = list(fonts.values())[0]
[chr(c) for c in [*range(0x20, 0x7F), *range(0xA0, 0x100)] if c not in f and c != 0xAD]
```

`create_glyph {"name": ".notdef", "width": 500}` and draw a hollow rectangle in it; it becomes the first glyph on export.

## Formats

| For | Export |
|---|---|
| Websites | `.woff2` only; all current browsers read it |
| Desktop, print design | `.otf` for cubic curves, or `.ttf` |
| Windows screens, Android, office programs, games | `.ttf` |
| Further editing | `.sfd`, or `.ufo` for other font editors |

`.ttf` and `.woff2` turn the curves into quadratic ones, with tiny shape changes. Use flags `["opentype", "no-FFTM-table"]`
to leave FontForge's timestamp table out. Give files the name `Family-Style.ext`. For a website, hand over the CSS as well:

```css
@font-face { font-family: "Demo"; src: url("Demo-Regular.woff2") format("woff2"); font-weight: 400; font-style: normal;
             font-display: swap; }
body { font-family: "Demo", system-ui, sans-serif; }
```

## Release checks

1. `validate_font` returns `{}`; whole-number coordinates, closed paths, points at extremes.
2. Open the exported file, compare the glyph count, and render a word. A `.ttf` has two more, `.null` and
   `nonmarkingreturn`, which FontForge adds.
3. Proof page: spacing, kerning, every feature, small sizes, and the user's own language.
4. For publishing, run an independent checker: `uvx fontbakery check-universal Font.ttf` or Google's newer `fontspector`.
5. If the user installs it, remind them to remove the older version first, since systems cache fonts by name.

## Sources

Google Fonts Guide: [metrics](https://googlefonts.github.io/gf-guide/metrics.html),
[static fonts](https://googlefonts.github.io/gf-guide/statics.html),
[requirements](https://googlefonts.github.io/gf-guide/requirements.html),
[outlines](https://googlefonts.github.io/gf-guide/outlines.html). OpenType:
[OS/2](https://learn.microsoft.com/en-us/typography/opentype/spec/os2),
[name](https://learn.microsoft.com/en-us/typography/opentype/spec/name),
[recommendations](https://learn.microsoft.com/en-us/typography/opentype/spec/recom).
[OFL FAQ](https://openfontlicense.org/ofl-faq/) and
[reserved names](https://openfontlicense.org/ofl-reserved-font-names/).

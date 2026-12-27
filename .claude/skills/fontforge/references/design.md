# Designing letters

Numbers are per 1000 em. Contents: proportions, optical corrections, which letter comes from which, spacing, kerning,
accents, figures and punctuation, bold and italic, judging a render.

## Proportions to start from

Measured in widely used fonts (Arial, Segoe UI, Verdana, Calibri, Trebuchet, Georgia, Times New Roman, Consolas). They are
starting points, not rules; a display face may go far outside them. Widths leave out Consolas, where all are 550.

| | Sans regular | Sans bold | Serif regular |
|---|---|---|---|
| Cap height | 635-727 | same | 660-695 |
| x-height | 465-545 (0.71-0.77 of cap height) | same or +5 | 445-480 (0.67-0.70) |
| Top of b d h l | 0-50 above cap height | same | 30-65 above |
| Descender | -180 to -230 | same | -215 |
| Capital stem (H) | 82-98 | 120-188 | 94-104 |
| Lowercase stem (n) | 0.93-0.98 of the capital stem | same | 0.87 |
| Horizontal bar (H) | 0.85-0.90 of the stem | 0.75-0.90 | 0.4 (high contrast) |
| Thin part of round o | 0.82-0.86 of the lowercase stem | 0.70-0.87 | 0.4 |
| Overshoot of O and o | 6-15 | 8-17 | 13-17 |
| H and O advance width | 620-790 | 630-850 | 720-815 |
| n advance width | 525-635 | 535-710 | 500-590 |
| Space | 225-350, about half of the n width | same | 240-250 |

## Optical corrections

The eye misjudges geometry, so mathematically equal shapes look wrong.

- Round and pointed shapes must pass the flat lines: O, C, S, o, e go slightly above and below. Sharper points need more
  than round ones (A, V, W, v, w).
- A horizontal looks heavier than a vertical of the same thickness, so draw it thinner (table above). This is why a plain
  constant-width stroke looks clumsy in E, H, T, e.
- Diagonals look slightly heavier than verticals: thin them a little in V, W, X, K, and more where two strokes meet.
- Where a curve joins a stem (n, h, m, b, d, p), thin the curve at the join or it clots into a dark spot. With an even pen,
  let the curve start inside the stem, as `arch` and `bowl` in the helper script do.
- Centre lines sit slightly above the true middle: the bar of H, E, B and the waist of S, x, 8.
- The upper half of B, E, S, X, 3, 8 is a little smaller than the lower half, or the letter looks top-heavy.
- When strokes cross (x, X), shift the halves slightly so the line still looks continuous.

## Which letter comes from which

Draw the source, approve it by eye, then reuse its measurements. Copying a shape is a start; each letter still needs its
own adjustment.

| Source | Gives |
|---|---|
| o | c, e, then the bowls of b d p q g |
| n | h, m, u (turned n), r, the stem of i, l, j |
| i dot | period, then comma, colon, semicolon, quotes |
| v | w, y |
| H | I, E, F, L, T, N; its height and stem serve all capitals |
| O | C, G, Q, then the curve of D |
| V | A (turned), W, X, Y, M |
| P | B, R |

`s`, `S`, `a`, `g`, `x`, `z` and `&` have to be drawn on their own (the helper script in recipes.md does all but g and &). Draw `s` and `a` early, since they define the character
of a text face. In E, F, L, P, S and B, a width clearly below H looks right; C, G, O, Q, M, W are as wide or wider.

Curves: put points at the extremes (top, bottom, left, right) and use as few as possible. For a round quarter, handles of
about 0.55 of the radius give a circle; 0.58-0.65 gives the squarer curve most sans faces use. Handles at an extreme must be
exactly horizontal or vertical. Avoid segments of only 1-2 units and lines that are almost, but not quite, straight.

## Spacing

Do this with `set_glyph_properties` on `left_side_bearing` and `right_side_bearing`. Set the left one first; the glyph
moves with it. White between letters should look equal, which is not the same as measuring equal.

1. **H**: the same on both sides. The fonts measured above use 22-29 % of the inner width between the stems.
   Walter Tracy's classic rule starts from half of that inner width, which is much looser; good for display capitals.
2. **O**: about half of H's value. Compare `HHOHH` and `HHOOHH`.
3. **n**: left about 27-35 % of its inner width, right the same or up to 10 units less, because of the round shoulder.
4. **o**: 0.5-0.6 of n's left side. Compare `nnonn`, `nnoonn`.
5. All others from this table, after Walter Tracy. Then judge each one between the standards (`nnanbnn`, `HHAHBHH`).

| Capitals | Left | Right | | Lowercase | Left | Right |
|---|---|---|---|---|---|---|
| A | min | min | | b | n | o |
| B | H | half H | | c | o | less than o |
| C | O | half H | | d | o | n |
| D | H | O | | e | o | less than o |
| E F | H | half H | | h | more than n | n right |
| G | O | less than H | | i l | more than n | n |
| I | H | H | | j | n | n |
| J | min | H | | k | more than n | min |
| K L | H | min | | m | n | n right |
| M | less than H | H | | p | more than n | o |
| N | less than H | less than H | | q | o | n |
| P | H | O | | r | n | min |
| Q | O | O | | u | n right | n right |
| R | H | min | | v w y | min | min |
| T V W X Y | min | min | | | | |
| U | H | less than H | | | | |
| Z | half H | half H | | | | |

"n" means n's left value, "n right" its right value, "less" and "more" about 10 %, "min" 0-20 units. Space S, a, f, g, s, t,
x, z by eye. Text sizes need looser spacing than headlines.

`autoWidth` with `[100]` gives a quick first pass: the number is the whole gap between two neighbours, so each side gets
about half. It treats flat and round sides alike, so correct the round letters after it.

## Kerning

Only after spacing. If a letter needs kerning against almost everything, its side bearings are wrong.

- Usual pairs: A with T V W Y; T V W Y with a e o and with period and comma; L with T V Y and quotes; P and F with A,
  period and comma; r v w y with period and comma. Leave straight-to-straight pairs alone.
- Typical amounts in a sans: 20-60 units tighter; 80-120 for the most open pairs (`To`, `AV`, `P.`). Positive kerning is
  rare, for collisions such as `f"` or `f)`.
- Kern by class, so that A, Agrave, Aacute behave alike (recipes.md has the code).
- Never let letters touch. Check the pairs on the proof page with kerning on and off.

## Accents

Build them from references so that a change to `a` reaches `á`, `à`, `ä`.

- Draw combining marks (U+0300 and up: `gravecomb`, `acutecomb`, `uni0302`, `tildecomb`, `uni0308` ...) with width 0 and
  centred on x = 0 (for a slanted acute or grave, a point between its foot and its middle). Then create the accented glyph by codepoint and use `call_font build`.
- For exact placement add anchors through a `mark` feature first; `build` then uses them (recipes.md).
- Marks over capitals should be flatter and closer than over lowercase: draw `.case` versions if there is room.
- `i` and `j` lose their dot under an accent, so draw `dotlessi` (U+0131) and build from that.

## Figures, punctuation, spaces

- Figures are usually slightly narrower than capitals and about cap height. Make 0 clearly narrower than O. If all share one width
  (tabular) columns line up; otherwise 1 is narrower. Offering the other kind as `tnum` or `pnum` is a common courtesy.
- `$ £ € ¥` and `+ - = < > × ÷` normally take the width of a tabular figure.
- Period: a little larger than the dot of i. Brackets: lighter than capitals, slightly taller, reaching below the baseline.
- Hyphen is short, en dash 500 wide, em dash 1000 wide. No-break space (U+00A0) equals space. Thin space 200.
- Always include `space`, U+00A0 and a visible `.notdef` (a hollow rectangle), so missing characters are noticed.

## Bold and italic

- Bold is a design of its own. `changeWeight` with `[30]` to `[50]` makes a usable draft; widen the letters
  a little, and keep crowded ones (a e g s B R 8 &) lighter than open ones (I l 1). Redraw what clots.
- In the fonts above, bold stems are 1.3-1.9 times the regular stems, while heights and overshoot barely change.
- With two compatible weights (same points in the same order), `interpolateFonts` gives the ones between.
- Slant for italics is mostly 6-9 degrees, 4-14 at the extremes. `italicize` with `{"italic_angle": -9}` slants and
  corrects; a plain `skew` only distorts. Real italics are also slightly narrower, with a one-storey a. Set `italicangle`
  to the same negative number.

## Judging a render

Render `size` 160 or more for shapes, and words at 40-60 for rhythm. Ask: does any letter look darker, taller or wider than
its neighbours? Is the white inside n about as strong as the white between letters? Do l, I and 1, and O and 0, differ?
Useful words: `Hamburgefonstiv`, `minimum`, `adhesion`, `AVATAR`, and text in the user's language.

## Sources

[Design with FontForge](https://github.com/fontforge/designwithfontforge.com/tree/gh-pages/en-US) (order of work, optical
corrections, italics); [Vargas, spacing methods](https://typeculture.com/wp-content/uploads/2016/02/tc_article_49.pdf)
(Tracy's table);
[Microsoft character design standards](https://learn.microsoft.com/en-us/typography/develop/character-design-standards/)
(spaces, figures, dashes). The proportions were measured from the fonts. Kerning amounts, handle lengths and `changeWeight`
values are working experience, not from a standard.

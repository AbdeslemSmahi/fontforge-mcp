"""Helpers for drawing letters of nearly even thickness from the centre lines of their strokes.

Runs inside FontForge. Load it with run_python and use the names in later run_python calls:

    exec(open(r"<path of this file>", encoding="utf-8").read())
    font = fonts["f1"]; CAP, XH, OVER = 700, 500, 12; pen(84)

A stroke is a start point followed by points (straight) or (handle, handle, point) curves. Boxes are given by the outer
edges the letter should have, so the pen thickness is already taken off.
"""
import math

import fontforge

font = None
CAP, XH, OVER = 700, 500, 12
K = 0.56        # curve handle as a share of the radius; 0.5523 is a circle, more is squarer
JOIN = 30       # how far a curve reaches past the middle of the stem it grows from, which thins the join


def pen(stem, flat=0.87):
    """Thickness for the next letters: upright strokes get stem, level ones stem * flat."""
    global W, H2, V2
    W, H2, V2 = stem, stem / 2, stem * flat / 2


pen(84)


def glyph(char):
    """The glyph for a character or a glyph name such as ".notdef" or "acutecomb"."""
    return font.createChar(ord(char)) if len(char) == 1 else font.createChar(fontforge.unicodeFromName(char), char)


def draw(char, *strokes, cap="butt", join="miter", low=None, high=None):
    """Replace a glyph by strokes. low and high cut the result off flat, for the feet and heads of diagonals."""
    g = glyph(char)
    g.clear()
    p = g.glyphPen()
    for start, *rest in strokes:
        p.moveTo(start)
        for s in rest:
            p.curveTo(*s) if isinstance(s[0], tuple) else p.lineTo(s)
        last = rest[-1][-1] if isinstance(rest[-1][0], tuple) else rest[-1]
        p.closePath() if last == start else p.endPath()
    p = None
    # stroke()'s default overlap removal can dent curves, and "none" leaves holes at crossings; this order avoids both.
    g.stroke("elliptical", W, 2 * V2, 0, cap, join, removeoverlap="contour")
    g.round()
    g.removeOverlap()
    for y0, y1 in [(-900, low)] * (low is not None) + [(high, 1900)] * (high is not None):
        cutter = fontforge.layer()
        cutter += _polygon(box(-900, y0, 2900, y1))
        cutter.exclude(g.foreground)  # leaves the glyph minus the cutter, not the other way round
        g.foreground = cutter
    g.round()
    g.correctDirection()


def solid(char, *polygons, holes=(), add=False):
    """Straight-sided shapes from corner points, for diagonals that must stay inside the corners."""
    g = glyph(char)
    layer = g.foreground if add else fontforge.layer()
    for points in polygons:
        layer += _polygon(points)
    if not add:
        g.clear()
    g.foreground = layer
    g.removeOverlap()  # before correctDirection, which would turn overlapping parts into holes
    if holes:
        layer = g.foreground
        for points in holes:
            layer += _polygon(points, hole=True)
        g.foreground = layer
    g.round()
    g.correctDirection()


def dot(char, size, x=0, y=0, add=False):
    """A round dot whose box starts at x, y: period, or the dot of i with add=True."""
    g = glyph(char)
    circle = fontforge.unitShape(0)
    circle.transform((size / 2, 0, 0, size / 2, x + size / 2, y + size / 2))
    layer = g.foreground if add else fontforge.layer()
    layer += circle
    g.foreground = layer
    g.round()
    g.correctDirection()


def _polygon(points, hole=False):
    c = fontforge.contour()
    c.moveTo(*points[0])
    for point in points[1:]:
        c.lineTo(*point)
    c.closed = True
    if bool(c.isClockwise()) == hole:
        c.reverseDirection()
    return c


def box(x0, y0, x1, y1):
    return [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]


def slash(x0, y0, x1, y1, weight=None):
    """Diagonal with level ends for solid(): its left corner starts at x0, y0 and its right corner ends at x1, y1."""
    weight = weight or 0.95 * W
    level = weight
    for _ in range(40):
        level = weight * math.hypot(x1 - level - x0, y1 - y0) / abs(y1 - y0)
    return [(x0, y0), (x0 + level, y0), (x1, y1), (x1 - level, y1)]


def apex(run, target):
    """Height for the centre line of a point (A, V, W) so its sharp corner lands on target; run is half the letter."""
    y = target
    for _ in range(60):
        y = target - math.hypot(H2 * y, V2 * run) / run
    return y


def _split(curve, t):
    """Both halves of a curve (start, handle, handle, end)."""
    def mid(a, b):
        return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
    p0, p1, p2, p3 = curve
    a, b, c = mid(p0, p1), mid(p1, p2), mid(p2, p3)
    d, e = mid(a, b), mid(b, c)
    q = mid(d, e)
    return (p0, a, d, q), (q, e, c, p3)


def _from_x(curve, x):
    """The part of a curve after it crosses x."""
    lo, hi = 0, 1
    for _ in range(40):
        t = (lo + hi) / 2
        before = (_split(curve, t)[0][3][0] < x) == (curve[3][0] > curve[0][0])
        lo, hi = (t, hi) if before else (lo, t)
    return _split(curve, lo)[1]


def _quarters(x0, x1, y0, y1):
    """Counter-clockwise from the right: right>top, top>left, left>bottom, bottom>right."""
    x0, x1, y0, y1 = x0 + H2, x1 - H2, y0 + V2, y1 - V2
    cx, cy, a, b = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 * K, (y1 - y0) / 2 * K
    return [((x1, cy), (x1, cy + b), (cx + a, y1), (cx, y1)), ((cx, y1), (cx - a, y1), (x0, cy + b), (x0, cy)),
            ((x0, cy), (x0, cy - b), (cx - a, y0), (cx, y0)), ((cx, y0), (cx + a, y0), (x1, cy - b), (x1, cy))]


def _join(*curves):
    return [curves[0][0]] + [tuple(c[1:]) for c in curves]


def ring(x0, x1, y0, y1):
    """Closed round: o O 0, and the start of Q."""
    return _join(*_quarters(x0, x1, y0, y1))


def cee(x0, x1, y0, y1, cut=0.38):
    """Round open to the right: c C G. A larger cut opens it further."""
    rt, tl, lb, br = _quarters(x0, x1, y0, y1)
    return _join(_split(rt, cut)[1], tl, lb, _split(br, 1 - cut)[0])


def eye(x0, x1, y0, y1, bar, cut=0.38):
    """The two strokes of e; bar is the middle height of its bar, near the centre of the letter."""
    rt, tl, lb, br = _quarters(x0, x1, y0, y1)
    right = x1 - H2
    return ([(x0 + H2, bar), (right, bar)],
            [(right, bar - V2), rt[0]] + _join(rt, tl, lb, _split(br, 1 - cut)[0])[1:])


def arch(x0, x1, top=None):
    """Shoulder of n h m, growing out of the stem whose outer edge is x0 and coming down as the stem ending at x1."""
    y1 = XH + OVER if top is None else top
    rt, tl, *_ = _quarters(x0 - JOIN, x1, y1 - (x1 - x0) * 0.98, y1)
    left_top = _from_x(tuple(reversed(tl)), x0 + H2)
    return _join(left_top, tuple(reversed(rt))) + [(x1 - H2, 0)]


def bowl(x0, x1, y0, y1, stem="right"):
    """Round running into a stem; x0 and x1 are the outer edges of the whole letter. right: a d q, left: b p."""
    rt, tl, lb, br = _quarters(x0, x1 + JOIN, y0, y1)
    end = tuple(reversed(_from_x(tuple(reversed(br)), x1 - H2)))
    path = _join(_from_x(rt, x1 - H2), tl, lb, end)
    if stem == "right":
        return path
    def flip(p):
        return x0 + x1 - p[0], p[1]
    return [flip(path[0])] + [tuple(flip(p) for p in curve) for curve in path[1:]]


def lobe(x0, x1, y0, y1):
    """Bowl of P R B D: leaves the stem level, round only at x1."""
    ry, xr, cy = (y1 - y0) / 2 - V2, x1 - H2, (y0 + y1) / 2
    rx = min(ry, xr - x0 - W)
    xs, top, bottom = xr - rx, y1 - V2, y0 + V2
    return [(x0 + H2, top), (xs, top), ((xs + rx * K, top), (xr, cy + ry * K), (xr, cy)),
            ((xr, cy - ry * K), (xs + rx * K, bottom), (xs, bottom)), (x0 + H2, bottom)]


def ess(width, top, cut=0.36):
    """The single stroke of s and S; top is XH or CAP. A larger cut shortens both ends."""
    inset, up, low, waist = 0.03 * width, 0.75 * top, 0.27 * top, 0.503 * top
    xa, xb, xc, xd = H2 + inset, width - H2 - inset, H2, width - H2
    y1, y0 = top + OVER - V2, V2 - OVER
    ca, cb = (xa + xb) / 2 + 4, (xc + xd) / 2 - 4
    a, b = (y1 - up) * K, (low - y0) * K
    first = _split(((xb, up), (xb, up + a), (ca + (xb - ca) * K, y1), (ca, y1)), cut)[1]
    last = _split(((cb, y0), (cb - (cb - xc) * K, y0), (xc, low - b), (xc, low)), 1 - cut)[0]
    return _join(first, ((ca, y1), (ca - (ca - xa) * K, y1), (xa, up + a), (xa, up)),
                 ((xa, up), (xa, waist), (xd, waist + 6), (xd, low)),
                 ((xd, low), (xd, low - b), (cb + (xd - cb) * K, y0), (cb, y0)), last)

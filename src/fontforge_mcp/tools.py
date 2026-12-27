"""Every MCP tool. The server imports this file for signatures; the worker runs it inside FontForge."""
import ast
import base64
import ctypes
import fnmatch
import math
import os
import struct
import tempfile
from typing import Any

try:
    import fontforge
    import psMat
except ImportError:
    fontforge = psMat = None  # in the server process, where only the signatures are read

TOOLS = {}


def tool(read_only=False):
    def register(fn):
        fn.read_only = read_only
        TOOLS[fn.__name__] = fn
        return fn

    return register


# ---------------------------------------------------------------- helpers

_fonts = {}
_lost = {}  # font id -> what FontForge will drop when exporting that font
_next_id = 1

LOSSY_TABLES = {
    "fvar": "variable axes", "COLR": "colour layers", "SVG ": "SVG colour glyphs",
    "sbix": "colour bitmaps", "CBDT": "colour bitmaps",
}  # fmt: skip


def _woff2_tables(data):
    known = {10: "glyf", 11: "loca", 32: "CBDT", 34: "COLR", 36: "SVG ", 37: "sbix", 47: "fvar"}
    tags, at = set(), 48
    for _ in range(struct.unpack_from(">H", data, 12)[0]):
        index, transform = data[at] & 63, data[at] >> 6
        at += 1
        tag = known.get(index)
        if index == 63:
            tag = data[at : at + 4].decode("latin-1")
            at += 4
        tags.add(tag)
        # The original length, then a second length when the table is transformed (glyf and loca invert the flag).
        for _ in range(1 + (transform != 3 if tag in ("glyf", "loca") else transform != 0)):
            while data[at] & 128:
                at += 1
            at += 1
    return tags


def _source_losses(path):
    """What FontForge cannot write back from this font file. It says nothing when it drops variable axes."""
    # shortcut: a compressed file (.ttf.gz) or .sfdir folder is not looked into, and a collection counts as a whole;
    # refine this if people open those, or collections that mix variable and static fonts.
    if path and not os.path.isfile(path):  # a font from a collection is reported as "fonts.ttc(Face Name)"
        path = next((path[:i] for i, c in enumerate(path) if c == "(" and os.path.isfile(path[:i])), None)
    if not path:
        return []
    with open(path, "rb") as file:
        data = file.read()
    try:
        if data.startswith(b"SplineFontDB:"):
            tags = {"fvar"} if b"\nMMCounts:" in data else set()
        elif data.startswith(b"wOF2"):
            tags = _woff2_tables(data)
        else:
            entry, starts = 16, [0]
            if data.startswith(b"ttcf"):
                starts = struct.unpack_from(f">{struct.unpack_from('>I', data, 8)[0]}I", data, 12)
            elif data.startswith(b"wOFF"):
                entry = 20
            elif data[:4] not in (b"\0\1\0\0", b"OTTO", b"true"):
                return []
            tags = set()
            for start in starts:
                count, first = (12, 44) if entry == 20 else (4, 12)
                for i in range(struct.unpack_from(">H", data, start + count)[0]):
                    tags.add(data[start + first + entry * i :][:4].decode("latin-1"))
    except (IndexError, struct.error):  # a damaged header that FontForge itself tolerated
        return []
    return sorted({LOSSY_TABLES[t] for t in tags if t in LOSSY_TABLES})


def _refuse_loss(fonts, allow_loss):
    lost = sorted({x for f in fonts for x in _lost[_font_id(f)]})
    if lost and not allow_loss:
        raise ValueError(
            f"FontForge would drop the {' and '.join(lost)} of the original font, keeping only plain outlines in one "
            "style. Ask the user, then pass allow_loss=true to export anyway."
        )


def _fonts_in(value):
    if isinstance(value, fontforge.font):
        return [value]
    return [f for x in value for f in _fonts_in(x)] if isinstance(value, tuple) else []


def open_fonts():
    """Font ids, kept in step with FontForge's own list so run_python may open and close fonts too."""
    global _next_id
    live = fontforge.fonts()
    for key in [k for k, f in _fonts.items() if not any(f is x for x in live)]:
        del _fonts[key], _lost[key]
    for f in live:
        if not any(f is x for x in _fonts.values()):
            _fonts[f"f{_next_id}"] = f
            _lost[f"f{_next_id}"] = [] if f.isnew else _source_losses(f.path)
            _next_id += 1
    return _fonts


def _font(font_id):
    fonts = open_fonts()
    if font_id is None and len(fonts) == 1:
        return next(iter(fonts.values()))
    if font_id not in fonts:
        raise ValueError(f"font must be one of the open fonts: {list(fonts) or 'none open, use open_font or new_font'}")
    return fonts[font_id]


def _font_id(font):
    return next(k for k, f in open_fonts().items() if f is font)


def _glyph(font, name):
    if name not in font:
        raise ValueError(f"no glyph named {name!r} in this font")
    return font[name]


def _glyph_names(font, names):
    if names == ["*"]:
        return [g.glyphname for g in font.glyphs()]
    return [_glyph(font, n).glyphname for n in names]


def _output(path, overwrite):
    path = os.path.abspath(path)
    if not os.path.isdir(os.path.dirname(path)):
        raise ValueError(f"folder does not exist: {os.path.dirname(path)}")
    if os.path.exists(path) and not overwrite:
        raise ValueError(f"{path} already exists; pass overwrite=true to replace it")
    return path


def _input(path):
    path = os.path.abspath(path)
    if not os.path.exists(path):
        raise ValueError(f"file not found: {path}")
    return path


def _members(obj):
    return [n for n in dir(obj) if not n.startswith("__")]


def to_json(v):
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, (bytes, bytearray)):
        return {"base64": base64.b64encode(v).decode()}
    if isinstance(v, dict):
        return {str(k): to_json(x) for k, x in v.items()}
    if isinstance(v, fontforge.font):
        return {"font": _font_id(v)}
    if isinstance(v, fontforge.glyph):
        return {"glyph": v.glyphname}
    if isinstance(v, fontforge.point):
        return [v.x, v.y, bool(v.on_curve), v.type]
    if isinstance(v, fontforge.contour):
        return {"closed": bool(v.closed), "points": [to_json(p) for p in v]}
    if isinstance(v, fontforge.layer):
        return {"quadratic": bool(v.is_quadratic), "contours": [to_json(c) for c in v]}
    if isinstance(v, fontforge.private):
        return {k: to_json(v[k]) for k in v}
    if isinstance(v, fontforge.math):
        # Reading any constant creates the MATH table, so look before touching.
        return {n: to_json(getattr(v, n)) for n in _members(v) if n not in ("clear", "exists")} if v.exists() else None
    if repr(v).startswith("<fontforge.math.device_table"):
        # FontForge crashes when one is iterated or its type is inspected; indexing by pixel size is safe.
        return {size: v[size] for size in range(1, 256) if v[size]}
    if isinstance(v, fontforge.mathKern):
        return {n: to_json(getattr(v, n)) for n in _members(v)}
    if isinstance(v, fontforge.selection):
        return [g.glyphname for g in v.byGlyphs]
    try:
        return [to_json(x) for x in v]
    except TypeError:
        return repr(v)


def _arg(v, font=None):
    """JSON to what FontForge expects: tuples, bytes, and references to fonts, glyphs and outlines."""
    if isinstance(v, list):
        return tuple(_arg(x, font) for x in v)
    if isinstance(v, dict):
        if set(v) == {"base64"}:
            return base64.b64decode(v["base64"])
        if set(v) == {"font"}:
            return _font(v["font"])
        if set(v) == {"glyph"}:
            return _glyph(font, v["glyph"])
        if set(v) == {"outline"}:
            return _glyph(font, v["outline"]).foreground
        return {k: _arg(x, font) for k, x in v.items()}
    return v


def _invoke(obj, method, args=(), kwargs=None, font=None):
    fn = getattr(obj, method)
    if not callable(fn):
        raise ValueError(f"{method} is a property, not a method")
    if method == "addHint":  # loops forever inside FontForge 20251009
        raise ValueError("addHint hangs FontForge; set hhints or vhints with set_glyph_properties instead")
    args, kwargs = _arg(list(args or []), font), _arg(kwargs or {}, font)
    if not (method == "export" and isinstance(obj, fontforge.glyph)):
        return fn(*args, **kwargs)
    # FontForge 20251009 bug: exporting SVG clears the live glyph's internal pointer (the field after the object
    # header) and drops a reference, so the glyph is unusable until the font is reopened. Put both back.
    pointer = ctypes.c_void_p.from_address(id(obj) + object.__basicsize__)
    saved = pointer.value
    try:
        return fn(*args, **kwargs)
    finally:
        if saved and not pointer.value:
            pointer.value = saved
            ctypes.pythonapi.Py_IncRef(ctypes.py_object(obj))


def _holder(obj, name):
    """Resolve "math.AxisHeight" and "private.BlueValues" to the object that holds the value."""
    head, _, rest = name.partition(".")
    return (getattr(obj, head), rest) if rest else (obj, name)


def _get(obj, name):
    holder, key = _holder(obj, name)
    if isinstance(holder, fontforge.math) and not holder.exists():
        return None
    return holder[key] if isinstance(holder, fontforge.private) else getattr(holder, key)


def _set(obj, properties):
    for name, value in properties.items():
        holder, key = _holder(obj, name)
        if isinstance(holder, fontforge.private):
            holder[key] = _arg(value)
        else:
            setattr(holder, key, _arg(value))


def _read(obj, patterns, skip=()):
    names = [n for n in _members(obj) if n not in skip and not callable(getattr(obj, n))]
    found = {}
    for pattern in patterns:
        matches = [pattern] if "." in pattern else fnmatch.filter(names, pattern)
        if not matches:
            raise ValueError(f"no property matches {pattern!r}")
        found.update({n: to_json(_get(obj, n)) for n in matches})
    return found


# ---------------------------------------------------------------- files

@tool()
def new_font(family: str, style: str = "Regular", em: int = 1000, encoding: str = "UnicodeFull"):
    """Create an empty font and return its id."""
    f = fontforge.font()
    f.encoding = encoding
    f.em = em
    f.familyname = family
    f.fullname = f"{family} {style}"
    f.fontname = f"{family}-{style}".replace(" ", "")
    f.weight = style
    return {"font": _font_id(f)}


@tool()
def open_font(path: str, face: str | None = None):
    """Open a font (.sfd .ttf .otf .woff .woff2 .pfb .svg .ufo .bdf .dfont ...) and return its id.
    `face` picks one font inside a collection (.ttc); call_module fontsInFile lists them.
    lost_on_export names what FontForge cannot write back, such as variable axes: tell the user before editing."""
    path = _input(path)
    f = fontforge.open(f"{path}({face})" if face else path)
    info = {"font": _font_id(f), "fontname": f.fontname, "glyphs": sum(1 for _ in f.glyphs())}
    lost = _lost[info["font"]]
    return info | ({"lost_on_export": lost} if lost else {})


@tool(read_only=True)
def list_fonts():
    """List open fonts with their ids, names, file paths and whether they have unsaved changes."""
    return [
        {"font": k, "fontname": f.fontname, "path": None if f.isnew else f.sfd_path or f.path, "unsaved": bool(f.changed)}
        for k, f in open_fonts().items()
    ]


@tool()
def save_font(path: str | None = None, font: str | None = None, overwrite: bool = False):
    """Save the editable FontForge project (.sfd). Without a path it saves back to the project it was opened from."""
    f = _font(font)
    path = path or f.sfd_path
    if not path or not path.lower().endswith((".sfd", ".sfdir")):
        raise ValueError("give a path ending in .sfd; use generate_font for .otf, .ttf, .woff2 and others")
    own = f.sfd_path and os.path.abspath(f.sfd_path) == os.path.abspath(path)
    path = _output(path, overwrite or own)
    f.save(path)
    lost = [x for x in _lost[_font_id(f)] if x != "variable axes"]  # a project does keep the axes
    return {"saved": path} | ({"not_saved": lost} if lost else {})


@tool()
def generate_font(
    path: str,
    flags: list[str] = ["opentype"],
    font: str | None = None,
    overwrite: bool = False,
    allow_loss: bool = False,
):
    """Export a finished font. The extension picks the format: .otf .ttf .woff .woff2 .pfb .svg .ufo .cff ...
    Flags include opentype, old-kern, dummy-dsig, round, no-hints, no-flex, omit-instructions, apple, PfEd-comments.
    For bitmap or layer options use call_font generate; for collections call_font generateTtc.
    Refuses to drop variable axes or colours unless allow_loss is true; ask the user first."""
    path = _output(path, overwrite)
    f = _font(font)
    _refuse_loss([f], allow_loss)
    f.generate(path, flags=tuple(flags))
    return {"generated": path, "bytes": os.path.getsize(path) if os.path.isfile(path) else None}


@tool()
def close_font(font: str | None = None, discard_changes: bool = False):
    """Close a font. Refuses when there are unsaved changes unless discard_changes is true."""
    f = _font(font)
    if f.changed and not discard_changes:
        raise ValueError("unsaved changes: use save_font first, or pass discard_changes=true")
    f.close()
    return {"open_fonts": list(open_fonts())}


# ---------------------------------------------------------------- font and glyph data

SUMMARY = """fontname familyname fullname weight version copyright italicangle em ascent descent capHeight xHeight upos
uwidth encoding is_quadratic is_cid os2_weight os2_width os2_vendor path sfd_path changed layers gsub_lookups
gpos_lookups""".split()


@tool(read_only=True)
def font_info(properties: list[str] = [], font: str | None = None):
    """Read font properties: a summary by default, or the names given. Wildcards work ("os2_*", "hhea_*", "*").
    Also sfnt_names, gasp, "private.BlueValues", "math.AxisHeight". See api_help font for all names."""
    f = _font(font)
    info = _read(f, properties or SUMMARY)
    return info if properties else info | {"glyph_count": sum(1 for _ in f.glyphs())}


@tool()
def set_font_properties(properties: dict[str, Any], font: str | None = None):
    """Set font properties, e.g. {"familyname": "Demo", "os2_weight": 700, "em": 1000, "private.BlueValues": [-10, 0],
    "math.AxisHeight": 250, "sfnt_names": [["English (US)", "Designer", "Me"]]}. Changing em rescales glyphs."""
    f = _font(font)
    _set(f, properties)
    return {n: to_json(_get(f, n)) for n in properties}


@tool(read_only=True)
def list_glyphs(pattern: str = "*", offset: int = 0, limit: int = 200, font: str | None = None):
    """List glyphs as [name, unicode (-1 if none), advance width]. `pattern` filters names, e.g. "*.alt"."""
    found = [g for g in _font(font).glyphs() if fnmatch.fnmatchcase(g.glyphname, pattern)]
    return {"total": len(found), "glyphs": [[g.glyphname, g.unicode, g.width] for g in found[offset : offset + limit]]}


@tool(read_only=True)
def glyph_info(glyph: str, properties: list[str] = ["*"], font: str | None = None):
    """Read glyph properties: metrics, unicode, references, anchorPoints, hints, comment, color and so on.
    Substitutions, kerning and ligatures are under pos_sub. Use get_outline for the contours."""
    g = _glyph(_font(font), glyph)
    info = _read(g, properties, skip=("font", "foreground", "background", "layers", "layerrefs"))
    if properties == ["*"]:
        info = {k: v for k, v in info.items() if v not in (None, [], "")}
        info |= {"bounding_box": g.boundingBox(), "pos_sub": g.getPosSub("*")}
    return info


@tool()
def set_glyph_properties(glyphs: list[str], properties: dict[str, Any], font: str | None = None):
    """Set properties on glyphs (["*"] for all), e.g. {"width": 600, "left_side_bearing": 40, "unicode": 65,
    "glyphname": "A.alt", "vhints": [[50, 80]], "color": 16711680, "anchorPoints": [["top", "base", 250, 700]]}."""
    f = _font(font)
    names = _glyph_names(f, glyphs)
    for name in names:
        _set(f[name], properties)
    return {"changed": len(names)}


@tool()
def create_glyph(name: str | None = None, codepoint: int = -1, width: int | None = None, font: str | None = None):
    """Create an empty glyph from a Unicode codepoint (65 for A), a name, or both."""
    f = _font(font)
    if name is None and codepoint < 0:
        raise ValueError("give a name, a codepoint, or both")
    if (name is not None and name in f) or (codepoint >= 0 and codepoint in f):
        raise ValueError("that glyph already exists")
    g = f.createChar(codepoint, name) if name else f.createChar(codepoint)
    if width is not None:
        g.width = width
    return {"glyph": g.glyphname, "unicode": g.unicode, "width": g.width}


@tool()
def remove_glyphs(glyphs: list[str], font: str | None = None):
    """Delete glyphs from the font."""
    f = _font(font)
    names = _glyph_names(f, glyphs)
    for name in names:
        f.removeGlyph(name)
    return {"removed": names}


# ---------------------------------------------------------------- outlines

@tool(read_only=True)
def get_outline(glyph: str, layer: str = "Fore", font: str | None = None):
    """Get a glyph's contours. Points are [x, y, on_curve, type]; type is 0 corner, 1 curve, 2 hv-curve, 3 tangent.
    Two off-curve points between on-curve points make a cubic segment (one in quadratic layers)."""
    g = _glyph(_font(font), glyph)
    return to_json(g.layers[layer]) | {"width": g.width, "references": to_json(g.references)}


def _contour(data, quadratic):
    contour = fontforge.contour()
    contour.is_quadratic = quadratic
    for x, y, *rest in data["points"]:
        on_curve = bool(rest[0]) if rest else True
        contour += fontforge.point(x, y, on_curve, rest[1] if len(rest) > 1 else fontforge.splineCorner)
    contour.closed = data.get("closed", True)
    return contour


@tool()
def set_outline(glyph: str, contours: list[dict[str, Any]], layer: str = "Fore", font: str | None = None):
    """Replace a glyph's contours. Each is {"points": [[x, y, on_curve, type], ...], "closed": true}, as returned by
    get_outline; on_curve defaults to true and type to corner. Outer contours run clockwise."""
    g = _glyph(_font(font), glyph)
    outline = fontforge.layer()
    outline.is_quadratic = g.layers[layer].is_quadratic
    for data in contours:
        outline += _contour(data, outline.is_quadratic)
    g.layers[layer] = outline
    return to_json(g.layers[layer])


@tool()
def import_outline(glyph: str, path: str, replace: bool = True, autotrace: bool = False, font: str | None = None):
    """Import a drawing (.svg .eps .glif .ps ...) into a glyph. For a bitmap (.png .bmp ...) set autotrace."""
    g = _glyph(_font(font), glyph)
    path = _input(path)
    old = g.foreground
    if replace:
        g.foreground = fontforge.layer()
    try:
        g.importOutlines(path)
        if autotrace:
            g.autoTrace()
        if g.foreground.isEmpty():
            raise ValueError("nothing was imported" + ("" if autotrace else "; bitmaps need autotrace=true"))
    except Exception:
        g.foreground = old
        raise
    return {"contours": len(g.foreground), "bounding_box": g.boundingBox()}


@tool()
def export_glyph(glyph: str, path: str, pixels: int = 512, font: str | None = None, overwrite: bool = False):
    """Export one glyph to .svg .eps .pdf .glif, or to .png .bmp at the given pixel size."""
    g = _glyph(_font(font), glyph)
    path = _output(path, overwrite)
    _invoke(g, "export", [path, pixels, 8] if path.lower().endswith((".png", ".bmp")) else [path])
    return {"exported": path}


def _flat(font, name):
    """A glyph's contours with its references resolved."""
    outline = font[name].foreground
    for ref, matrix, *_ in font[name].references:
        for contour in _flat(font, ref):
            contour.transform(matrix)
            outline += contour
    return outline


@tool(read_only=True)
def render_text(text: str = "", glyphs: list[str] = [], size: int = 128, font: str | None = None):
    """Render characters, or named glyphs, side by side as a PNG image so you can see the design."""
    # shortcut: advance widths only, no kerning or ligatures; use HarfBuzz if shaping has to be checked.
    f = _font(font)
    names = _glyph_names(f, glyphs) if glyphs else []
    missing = [c for c in text if ord(c) not in f]
    if missing:
        raise ValueError(f"the font has no glyph for: {''.join(missing)}")
    names += [f[ord(c)].glyphname for c in text]
    if not names:
        raise ValueError("give text or glyphs")
    line, x = fontforge.layer(), 0
    for name in names:
        outline = _flat(f, name)
        line.is_quadratic = outline.is_quadratic
        outline.transform(psMat.translate(x, 0))
        for contour in outline:
            line += contour
        x += f[name].width
    sheet = fontforge.font()
    try:
        sheet.ascent, sheet.descent = f.ascent, f.descent
        g = sheet.createChar(-1, "sheet")
        g.foreground = line
        g.width = x
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "sheet.png")
            _invoke(g, "export", [path, max(8, min(size, int(3000 * f.em / max(x, 1)))), 8])
            with open(path, "rb") as png:
                return {"png": base64.b64encode(png.read()).decode()}
    finally:
        sheet.close()


@tool()
def transform_glyphs(
    glyphs: list[str],
    scale: list[float] = [1, 1],
    skew: float = 0,
    rotate: float = 0,
    translate: list[float] = [0, 0],
    font: str | None = None,
):
    """Scale, then skew, rotate (both in degrees) and move glyphs (["*"] for all) around the origin.
    This changes every layer; for a single layer use call_outline transform."""
    f = _font(font)
    names = _glyph_names(f, glyphs)
    matrix = psMat.scale(*scale)
    for step in (psMat.skew(math.radians(skew)), psMat.rotate(math.radians(rotate)), psMat.translate(*translate)):
        matrix = psMat.compose(matrix, step)
    f.selection.select(*names)
    f.transform(matrix)
    return {"transformed": len(names), "matrix": matrix}


PROBLEMS = {
    1: "open contour", 2: "self-intersecting", 3: "wrong direction", 4: "flipped reference", 5: "missing extrema",
    6: "GSUB names a missing glyph", 7: "too many points", 8: "too many hints", 9: "bad glyph name",
    10: "maxp: points", 11: "maxp: paths", 12: "maxp: composite points", 13: "maxp: composite paths",
    14: "maxp: instructions too long", 15: "maxp: references", 16: "maxp: references too deep",
    18: "points too far apart", 19: "non-integral coordinates", 20: "missing anchor", 21: "duplicate name",
    22: "duplicate unicode", 23: "overlapping hints",
}  # fmt: skip


@tool(read_only=True)
def validate_font(font: str | None = None):
    """Check every glyph and list problems by glyph name. Most are fixed with call_font and select ["*"]:
    removeOverlap, correctDirection, addExtrema, round."""
    f = _font(font)
    f.validate(True)
    states = {g.glyphname: g.validation_state for g in f.glyphs()}
    problems = {n: [text for bit, text in PROBLEMS.items() if s >> bit & 1] for n, s in states.items()}
    return {n: p for n, p in problems.items() if p}


# ---------------------------------------------------------------- layers and guide lines

# Never read font.layers[name]: each read drops a reference to the font, which can free it (FontForge 20251009).


@tool()
def add_layer(name: str, quadratic: bool | None = None, background: bool = False, font: str | None = None):
    """Add an empty drawing layer to every glyph, e.g. for sketches or an alternative version. font_info lists layers;
    get_outline, set_outline and call_outline take a layer name. `quadratic` defaults to the font's own curve type.
    call_font and call_glyphs change only the active layer (set_font_properties {"activeLayer": name}), except that
    transforms, transform_glyphs included, move every layer; to move one layer use call_outline transform.
    To export a layer use call_font generate with kwargs {"layer": name}."""
    f = _font(font)
    if name in f.layers:
        raise ValueError(f"a layer named {name!r} already exists")
    f.layers.add(name, bool(f.is_quadratic) if quadratic is None else quadratic, background)
    return {"layers": to_json(f.layers)}


@tool()
def remove_layer(name: str, font: str | None = None):
    """Delete a layer and everything drawn on it, in every glyph. Back and Fore cannot be removed."""
    f = _font(font)
    del f.layers[name]
    return {"layers": to_json(f.layers)}


@tool()
def copy_layer(source: str, target: str, glyphs: list[str], font: str | None = None):
    """Copy contours and references from one layer to another (["*"] for all glyphs), replacing the target's."""
    f = _font(font)
    names = _glyph_names(f, glyphs)
    for layer in (source, target):
        if layer not in f.layers:
            raise ValueError(f"no layer named {layer!r}; layers are {to_json(f.layers)}")
    for name in names:
        g = f[name]
        g.layers[target] = g.layers[source]
        g.layerrefs[target] = g.layerrefs[source]
    return {"copied": len(names)}


@tool(read_only=True)
def get_guides(font: str | None = None):
    """List the font's guide lines in the form set_guides takes."""
    guides = []
    for contour in _font(font).guide:
        points = [(p.x, p.y) for p in contour]
        if len(points) == 2 and points[0][1] == points[1][1]:
            guide = {"y": points[0][1]}
        elif len(points) == 2 and points[0][0] == points[1][0]:
            guide = {"x": points[0][0]}
        else:
            guide = to_json(contour)
        guides.append(guide | ({"name": contour.name} if contour.name else {}))
    return guides


@tool()
def set_guides(guides: list[dict[str, Any]], font: str | None = None):
    """Replace the font's guide lines, which show behind every glyph in FontForge and are never exported. Each is
    {"y": 500} (horizontal), {"x": 80} (vertical), or {"points": [[x, y], [x, y]], "closed": false} for any shape,
    plus an optional "name". To add one, pass the result of get_guides with the new guide appended."""
    f = _font(font)
    far = f.em * 2
    layer = fontforge.layer()
    layer.is_quadratic = f.guide.is_quadratic
    for guide in guides:
        if len({"x", "y", "points"} & set(guide)) != 1:
            raise ValueError(f"each guide needs exactly one of x, y or points: {guide}")
        if "y" in guide:
            guide = guide | {"points": [[-far, guide["y"]], [far, guide["y"]]], "closed": False}
        elif "x" in guide:
            guide = guide | {"points": [[guide["x"], -far], [guide["x"], far]], "closed": False}
        contour = _contour(guide, layer.is_quadratic)
        if "name" in guide:
            contour.name = guide["name"]
        layer += contour
    f.guide = layer
    return {"guides": len(guides)}


# ---------------------------------------------------------------- OpenType features

def _subtable(font, lookup, kind, feature, scripts):
    """Find or create a lookup with one subtable."""
    if lookup not in font.gsub_lookups + font.gpos_lookups:
        font.addLookup(lookup, kind, (), ((feature, _arg(scripts)),))
    elif font.getLookupInfo(lookup)[0] != kind:
        raise ValueError(f"lookup {lookup!r} exists with type {font.getLookupInfo(lookup)[0]}; choose another name")
    if not font.getLookupSubtables(lookup):
        font.addLookupSubtable(lookup, f"{lookup}-1")
    return font.getLookupSubtables(lookup)[0]


LATIN = [["DFLT", ["dflt"]], ["latn", ["dflt"]]]


@tool(read_only=True)
def list_lookups(font: str | None = None):
    """List GSUB and GPOS lookups with type, flags, features (tag, scripts, languages) and subtables."""
    f = _font(font)
    return [
        dict(zip(("type", "flags", "features"), f.getLookupInfo(name)), name=name, subtables=f.getLookupSubtables(name))
        for name in f.gsub_lookups + f.gpos_lookups
    ]


@tool()
def add_substitution(
    feature: str,
    kind: str,
    rules: dict[str, list[str]],
    scripts: list = LATIN,
    lookup: str | None = None,
    font: str | None = None,
):
    """Add an OpenType substitution. `kind` is single, multiple, alternate or ligature. `rules` maps a glyph to its
    replacement(s), {"a": ["a.sc"]}; for ligature it maps the ligature to its parts, {"f_i": ["f", "i"]}.
    `feature` is a tag such as liga, smcp, ss01. For contextual rules use apply_features."""
    f = _font(font)
    if kind not in ("single", "multiple", "alternate", "ligature"):
        raise ValueError("kind must be single, multiple, alternate or ligature")
    for name, targets in rules.items():
        _glyph_names(f, [name, *targets])
        if not targets or (kind == "single" and len(targets) != 1):
            raise ValueError(f"wrong number of glyphs for {name!r}")
    subtable = _subtable(f, lookup or f"{feature}-{kind}", f"gsub_{kind}", feature, scripts)
    for name, targets in rules.items():
        f[name].addPosSub(subtable, targets[0] if kind == "single" else tuple(targets))
    return {"subtable": subtable, "rules": len(rules)}


@tool()
def set_kerning(pairs: list[list], scripts: list = LATIN, lookup: str = "kern", font: str | None = None):
    """Set kerning pairs, [["A", "V", -80], ...], in font units. Existing pairs are updated.
    For class kerning use call_font addKerningClass, or autoKern to compute it."""
    f = _font(font)
    for left, right, _ in pairs:
        _glyph_names(f, [left, right])
    subtable = _subtable(f, lookup, "gpos_pair", "kern", scripts)
    for left, right, value in pairs:
        f[left].addPosSub(subtable, right, int(value))
    return {"subtable": subtable, "pairs": len(pairs)}


@tool()
def apply_features(code: str | None = None, path: str | None = None, font: str | None = None):
    """Add OpenType features written in Adobe feature syntax, from text or from a .fea file."""
    f = _font(font)
    if (code is None) == (path is None):
        raise ValueError("give either code or path")
    before = f.gsub_lookups + f.gpos_lookups
    with tempfile.TemporaryDirectory() as folder:
        if code is not None:
            path = os.path.join(folder, "features.fea")
            with open(path, "w", encoding="utf-8") as out:
                out.write(code)
        f.mergeFeature(_input(path))
    return {"added_lookups": [x for x in f.gsub_lookups + f.gpos_lookups if x not in before]}


@tool(read_only=True)
def get_features(font: str | None = None):
    """Return all the font's OpenType features as Adobe feature code."""
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "features.fea")
        _font(font).generateFeatureFile(path)
        with open(path, encoding="utf-8") as code:
            return code.read()


# ---------------------------------------------------------------- the rest of the FontForge API

@tool()
def call_font(
    method: str,
    args: list = [],
    kwargs: dict[str, Any] = {},
    select: list[str] | None = None,
    font: str | None = None,
    allow_loss: bool = False,
):
    """Call any FontForge font method. Many act on the selected glyphs: set `select` to names, or ["*"] for all.
    Examples: removeOverlap, simplify, round, autoHint, autoWidth [50], autoKern, build (accents), stroke
    ["circular", 40], italicize, changeWeight [30], addSmallCaps, unlinkReferences, mergeFonts [path],
    interpolateFonts [0.5, path], addAnchorClass, addKerningClass, removeLookup, cidFlatten, reencode ["unicode"].
    Special values: {"font": "f2"}, {"glyph": "A"}, {"outline": "A"} (its contours), {"base64": "..."} for bytes.
    generate and generateTtc refuse to drop variable axes or colours unless allow_loss is true, as in generate_font."""
    f = _font(font)
    if method in ("generate", "generateTtc"):
        _refuse_loss([f, *_fonts_in(_arg(args, f)), *_fonts_in(tuple(_arg(kwargs, f).values()))], allow_loss)
    if select is not None:
        f.selection.select(*_glyph_names(f, select))
    result = _invoke(f, method, args, kwargs, f)
    return {"ok": True} if result is f else result


@tool()
def call_glyphs(
    method: str, glyphs: list[str], args: list = [], kwargs: dict[str, Any] = {}, font: str | None = None
):
    """Call any FontForge glyph method on each glyph (["*"] for all). Examples: addReference ["acute",
    [1, 0, 0, 1, 120, 0]], addAnchorPoint ["top", "base", 250, 700], addExtrema, unlinkRef,
    getPosSub ["*"], removePosSub, autoHint, autoInstr, clear. Special values work as in call_font."""
    f = _font(font)
    names = _glyph_names(f, glyphs)
    results = {n: _invoke(f[n], method, args, kwargs, f) for n in names}
    returned = {n: to_json(r) for n, r in results.items() if not isinstance(r, fontforge.glyph)}
    return returned or {"changed": len(names)}


@tool()
def call_outline(
    method: str,
    glyph: str,
    args: list = [],
    kwargs: dict[str, Any] = {},
    contour: int | None = None,
    layer: str = "Fore",
    font: str | None = None,
):
    """Call any FontForge layer method on a glyph's outline, or a contour method when `contour` (index) is given.
    Examples: reverseDirection, isClockwise, makeFirst [2], insertPoint, xBoundsAtY [100], selfIntersects,
    stemControl, exclude [{"outline": "B"}]."""
    f = _font(font)
    g = _glyph(f, glyph)
    outline = g.layers[layer]
    target = outline if contour is None else outline[contour]
    result = _invoke(target, method, args, kwargs, f)
    if result is not None and result is not target:
        return result
    if contour is not None:
        outline[contour] = target
    g.layers[layer] = outline
    return {"ok": True}


@tool()
def call_module(function: str, args: list = [], kwargs: dict[str, Any] = {}, module: str = "fontforge"):
    """Call any function of the fontforge or psMat module. Examples: fontsInFile [path], nameFromUnicode [65],
    unicodeFromName ["A"], UnicodeNameFromLib [65], getPrefs, setPrefs, loadNamelist, version."""
    modules = {"fontforge": fontforge, "psMat": psMat}
    if module not in modules:
        raise ValueError("module must be fontforge or psMat")
    return _invoke(modules[module], function, args, kwargs)


@tool(read_only=True)
def api_help(name: str = ""):
    """List the methods and properties of a FontForge object, or describe one: "font", "glyph.stroke", "psMat".
    Objects: fontforge psMat font glyph layer contour point selection private math glyphPen.
    Arguments are documented at https://fontforge.org/docs/scripting/python/fontforge.html"""
    objects = {"fontforge": fontforge, "psMat": psMat}
    for kind in "font glyph layer contour point selection private math glyphPen".split():
        objects[kind] = getattr(fontforge, kind)
    if not name:
        return list(objects)
    kind, _, member = name.partition(".")
    if kind not in objects or (member and not hasattr(objects[kind], member)):
        raise ValueError(f"unknown name {name!r}; objects are {list(objects)}")
    if member:
        return {"name": name, "help": getattr(objects[kind], member).__doc__}
    names = _members(objects[kind])
    methods = [n for n in names if callable(getattr(objects[kind], n))]
    return {"methods": methods, "properties": [n for n in names if n not in methods]}


_namespace = {}


@tool()
def run_python(code: str):
    """Run Python inside FontForge for anything the other tools do not cover (pens, points, loops over glyphs).
    `fontforge`, `psMat` and `fonts` (open fonts by id) are defined, and variables persist between calls.
    Printed text and the value of a final expression are returned. Use export(glyph, path, *args) instead of
    glyph.export(), which breaks the glyph after an SVG, and assign glyph.hhints instead of addHint(), which hangs. Reading
    font.layers[name] can free the font; use glyph.layers[name]. (All bugs in FontForge 20251009.) This can do whatever the user account can."""
    _namespace.update(
        fontforge=fontforge, psMat=psMat, fonts=dict(open_fonts()),
        export=lambda glyph, *args: _invoke(glyph, "export", args),
    )  # fmt: skip
    tree = ast.parse(code)
    last = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
    exec(compile(tree, "<run_python>", "exec"), _namespace)
    return eval(compile(ast.Expression(last.value), "<run_python>", "eval"), _namespace) if last else None

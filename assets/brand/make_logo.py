#!/usr/bin/env python3
"""Build Holdnote's logo files: the Paperclip, with the clip standing in for
the h of "holdnote".

    python3 assets/brand/make_logo.py

Needs fontTools, uharfbuzz, shapely and cairocffi (pip install). Writes solid
shapes only (no strokes, no live text) into assets/brand/, plus the PNGs the
share cards, the README and the Claude Code plugin use. Not shipped in the
skill zip.

The geometry, in Instrument Sans Medium's own units (1000 to the em,
baseline 0), follows the brand book:
- the wire is drawn at Medium's stem weight (104);
- it overshoots the baseline and the ascender by 10, as round letters do;
- its shoulder lands on the n's arch (520);
- the clip takes the h's place and advance, then "oldnote" is set in
  Instrument Sans Medium, tracking -1.2%, and outlined.
"""

from __future__ import annotations

import math
from pathlib import Path

import cairocffi as cairo
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from shapely.geometry import LineString
from shapely.ops import unary_union

REPO = Path(__file__).resolve().parents[2]
FONT = REPO / "assets" / "fonts" / "InstrumentSans_500Medium.ttf"
OUT = REPO / "assets" / "brand"

CHOCOLATE = "#22150F"
PAPER = "#F6F3EE"
CHOC_200 = "#DCCAC1"
CHOC_900 = "#150D09"

# --- the clip -----------------------------------------------------------------
STEM = 104            # Medium's stem weight
OVER = 10             # overshoot past baseline and ascender
ASCENDER = 720
ARCH = 520            # top of the n's arch
H_LSB, H_RSB = 73, 68  # the h's side bearings, so the clip spaces like an h


def clip_centerline(stem: float = STEM, gap: float = 26) -> list[tuple[float, float]]:
    """The wire's centre line, y up, left stem's centre at x = 0."""
    half = stem / 2
    r1 = 94.4                          # the top loop (the clip's outer bend)
    r2 = 158.6                         # the shoulder, like the h's
    x_in = 2 * r1                      # inner stem
    x_right = x_in + 2 * r2            # right stem
    r3 = (x_right - (x_in + stem + gap)) / 2   # the bottom bend, hook clear of the stem
    y_bottom = -OVER + half
    c1 = ASCENDER + OVER - half - r1
    c2 = ARCH - half - r2
    c3 = y_bottom + r3
    hook_top = c3 + 0.66 * r3

    pts: list[tuple[float, float]] = [(0, y_bottom), (0, c1)]
    pts += arc(r1, c1, r1, 180, 0)
    pts += [(x_in, c2)]
    pts += arc(x_in + r2, c2, r2, 180, 0)
    pts += [(x_right, c3)]
    pts += arc(x_right - r3, c3, r3, 0, -180)
    pts += [(x_right - 2 * r3, hook_top)]
    return pts


def arc(cx: float, cy: float, r: float, a0: float, a1: float, n: int = 96):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def clip_shape(stem: float = STEM, gap: float = 26):
    line = LineString(clip_centerline(stem, gap))
    return line.buffer(stem / 2, quad_segs=48, cap_style="round", join_style="round")


def shape_path(shape, tx, ty, scale) -> str:
    """A shapely polygon as an SVG path (y flipped), offset and scaled."""
    def ring(coords):
        pts = [(tx + x * scale, ty - y * scale) for x, y in coords]
        return "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in pts) + " Z"
    polys = getattr(shape, "geoms", [shape])
    out = []
    for p in polys:
        out.append(ring(p.exterior.coords))
        out += [ring(i.coords) for i in p.interiors]
    return " ".join(out)


# --- the letters ----------------------------------------------------------------

def oldnote(start_x: float):
    """'oldnote' shaped with the font's kerning and -1.2% tracking: glyph
    names and pen positions in font units."""
    blob = hb.Blob.from_file_path(str(FONT))
    font = hb.Font(hb.Face(blob))
    buf = hb.Buffer()
    buf.add_str("oldnote")
    buf.guess_segment_properties()
    hb.shape(font, buf, {"kern": True, "liga": False})
    tt = TTFont(FONT)
    order = tt.getGlyphOrder()
    track = -0.012 * 1000
    x, out = start_x, []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        out.append((order[info.codepoint], x + pos.x_offset))
        x += pos.x_advance + track
    return out, x - track


def letters_path(glyphs, tx, ty, scale) -> str:
    tt = TTFont(FONT)
    gs = tt.getGlyphSet()
    pen = SVGPathPen(gs)
    for name, gx in glyphs:
        gs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, tx + gx * scale, ty)))
    return pen.getCommands()


# --- files ------------------------------------------------------------------------

def logo_svg(color: str, height_px: float = 120) -> tuple[str, float, float]:
    """The full logo: clip as the h, then 'oldnote'. Clear space of one eighth
    of the logo's height on every side is built in."""
    ink_top, ink_bottom = ASCENDER + OVER, -OVER
    scale = height_px / (ink_top - ink_bottom)
    pad = height_px / 8
    clip_left = H_LSB + STEM / 2               # clip's left stem centre, h-style
    clip = clip_shape()
    bx0, _, bx1, _ = clip.bounds
    advance = H_LSB + (bx1 - bx0) + H_RSB
    glyphs, end = oldnote(advance)
    tt = TTFont(FONT)
    last = glyphs[-1][0]
    from fontTools.pens.boundsPen import BoundsPen
    bp = BoundsPen(tt.getGlyphSet())
    tt.getGlyphSet()[last].draw(bp)
    right_ink = glyphs[-1][1] + bp.bounds[2]
    left_ink = H_LSB
    w = (right_ink - left_ink) * scale + 2 * pad
    h = height_px + 2 * pad
    tx = pad - left_ink * scale
    ty = pad + ink_top * scale
    d = shape_path(clip, tx + clip_left * scale, ty, scale) + " " + letters_path(glyphs, tx, ty, scale)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.2f} {h:.2f}" '
           f'width="{w:.0f}" height="{h:.0f}"><title>holdnote</title>'
           f'<path fill="{color}" fill-rule="nonzero" d="{d}"/></svg>\n')
    return svg, w, h


def symbol_svg(color: str, size: float = 512, tile: str | None = None,
               small: bool = False) -> str:
    """The clip alone, centred in a square; on a rounded tile for the app icon.
    The small cut has a heavier wire and wider gaps for 24 px and below."""
    stem, gap = (128, 40) if small else (STEM, 26)
    clip = clip_shape(stem, gap)
    x0, y0, x1, y1 = clip.bounds
    room = size * (0.62 if tile else 0.86)
    scale = room / max(x1 - x0, y1 - y0)
    tx = (size - (x1 - x0) * scale) / 2 - x0 * scale
    ty = (size + (y1 - y0) * scale) / 2 + y0 * scale
    bg = (f'<rect width="{size:g}" height="{size:g}" rx="{size * 0.2236:.1f}" fill="{tile}"/>'
          if tile else "")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size:g} {size:g}" '
            f'width="{size:g}" height="{size:g}"><title>holdnote</title>{bg}'
            f'<path fill="{color}" d="{shape_path(clip, tx, ty, scale)}"/></svg>\n')


def site_icon_svg(size: float = 512, small: bool = False) -> str:
    """The clip in paper on a full-bleed chocolate square: the website's icon.
    Search results crop it to a circle, so the clip stays well inside it."""
    stem, gap = (128, 40) if small else (STEM, 26)
    clip = clip_shape(stem, gap)
    x0, y0, x1, y1 = clip.bounds
    scale = size * (0.62 if small else 0.56) / max(x1 - x0, y1 - y0)
    tx = (size - (x1 - x0) * scale) / 2 - x0 * scale
    ty = (size + (y1 - y0) * scale) / 2 + y0 * scale
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size:g} {size:g}">'
            f'<title>Holdnote</title><rect width="{size:g}" height="{size:g}" fill="{CHOCOLATE}"/>'
            f'<path fill="{PAPER}" d="{shape_path(clip, tx, ty, scale)}"/></svg>\n')


def site_icons() -> None:
    """holdnote.app's icons (site/static): the tab icon, the icon Google shows
    beside the result, and the home-screen icon."""
    from PIL import Image
    static = REPO / "site" / "static"
    big, small = site_icon_svg(), site_icon_svg(small=True)
    (static / "icon.svg").write_text(big, encoding="utf-8")
    png_from_svg_path(big, static / "icon-192.png", 192)
    png_from_svg_path(big, static / "apple-touch-icon.png", 180)
    tmp = static / ".ico"
    tmp.mkdir(exist_ok=True)
    for px, svg in ((16, small), (32, small), (48, big)):
        png_from_svg_path(svg, tmp / f"{px}.png", px)
    sizes = [Image.open(tmp / f"{px}.png") for px in (16, 32, 48)]
    sizes[2].save(static / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)], append_images=sizes[:2])
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()


def png_from_svg_path(svg: str, out: Path, width: int, background: str | None = None) -> None:
    """Rasterise our own single-path SVGs with cairo (no SVG library needed)."""
    import re
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
    w0, h0 = vb[2], vb[3]
    height = round(width * h0 / w0)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
    ctx = cairo.Context(surf)
    ctx.scale(width / w0, height / h0)
    if background:
        ctx.set_source_rgb(*hexrgb(background))
        ctx.paint()
    for m in re.finditer(r'<(rect|path)([^>]*)/>', svg):
        attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', m.group(2)))
        ctx.set_source_rgb(*hexrgb(attrs["fill"]))
        if m.group(1) == "rect":
            rounded(ctx, float(attrs["width"]), float(attrs["height"]), float(attrs.get("rx", 0)))
        else:
            draw_d(ctx, attrs["d"])
        ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
        ctx.fill()
    surf.write_to_png(str(out))


def hexrgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rounded(ctx, w, h, r):
    ctx.new_sub_path()
    ctx.arc(w - r, r, r, -math.pi / 2, 0)
    ctx.arc(w - r, h - r, r, 0, math.pi / 2)
    ctx.arc(r, h - r, r, math.pi / 2, math.pi)
    ctx.arc(r, r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def draw_d(ctx, d: str) -> None:
    """M, L, H, V, Q, C, Z path commands (what shapely and fontTools' pen write)."""
    import re
    toks = re.findall(r"[MLHVQCZmlhvqcz]|-?\d*\.?\d+(?:e-?\d+)?", d)
    i, cmd, cur = 0, None, (0.0, 0.0)
    while i < len(toks):
        t = toks[i]
        if t.isalpha():
            cmd = t
            i += 1
            if cmd in "Zz":
                ctx.close_path()
            continue
        if cmd == "M":
            cur = (float(toks[i]), float(toks[i + 1])); ctx.move_to(*cur); i += 2; cmd = "L"
        elif cmd == "L":
            cur = (float(toks[i]), float(toks[i + 1])); ctx.line_to(*cur); i += 2
        elif cmd == "H":
            cur = (float(toks[i]), cur[1]); ctx.line_to(*cur); i += 1
        elif cmd == "V":
            cur = (cur[0], float(toks[i])); ctx.line_to(*cur); i += 1
        elif cmd == "Q":
            qx, qy, x, y = (float(v) for v in toks[i:i + 4])
            x0, y0 = cur
            ctx.curve_to(x0 + 2 / 3 * (qx - x0), y0 + 2 / 3 * (qy - y0),
                         x + 2 / 3 * (qx - x), y + 2 / 3 * (qy - y), x, y)
            cur = (x, y); i += 4
        elif cmd == "C":
            v = [float(t) for t in toks[i:i + 6]]
            ctx.curve_to(*v); cur = (v[4], v[5]); i += 6
        else:
            raise ValueError(f"unsupported path command {cmd}")


def trim(png: Path) -> None:
    """Crop a transparent PNG to its ink, for placing by ink height."""
    from PIL import Image
    im = Image.open(png)
    im.crop(im.getbbox()).save(png)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    files = {
        "holdnote-logo-chocolate.svg": logo_svg(CHOCOLATE)[0],
        "holdnote-logo-paper.svg": logo_svg(PAPER)[0],
        "holdnote-symbol-chocolate.svg": symbol_svg(CHOCOLATE),
        "holdnote-symbol-paper.svg": symbol_svg(PAPER),
        "holdnote-symbol-small-chocolate.svg": symbol_svg(CHOCOLATE, small=True),
        "holdnote-app-icon-chocolate.svg": symbol_svg(PAPER, tile=CHOCOLATE),
        "holdnote-app-icon-dark.svg": symbol_svg(CHOC_200, tile=CHOC_900),
    }
    for name, svg in files.items():
        (OUT / name).write_text(svg, encoding="utf-8")
    # The README shows the logo in both colour schemes
    readme = REPO / "assets" / "readme"
    for colour in ("chocolate", "paper"):
        (readme / f"holdnote-logo-{colour}.svg").write_text(files[f"holdnote-logo-{colour}.svg"],
                                                            encoding="utf-8")
    # The share cards: the paper logo, cropped to its ink
    card = REPO / "assets" / "card" / "holdnote-logo-paper.png"
    png_from_svg_path(files["holdnote-logo-paper.svg"], card, 1200)
    trim(card)
    # The Claude Code plugin icon and the avatar
    png_from_svg_path(files["holdnote-app-icon-chocolate.svg"], REPO / ".claude-plugin" / "icon.png", 1024)
    png_from_svg_path(files["holdnote-app-icon-chocolate.svg"], OUT / "holdnote-app-icon-1024.png", 1024)
    png_from_svg_path(files["holdnote-logo-chocolate.svg"], OUT / "holdnote-logo-chocolate.png", 1600, PAPER)
    site_icons()
    for name in sorted(files):
        print((OUT / name).relative_to(REPO).as_posix())


if __name__ == "__main__":
    main()

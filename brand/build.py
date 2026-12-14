"""Build the Luminor and Kepler logo files: SVGs with fixed colours, and PNGs rasterized from the same geometry.

Run `python3 build.py` in this directory (Python 3.9+ with numpy). The PNG writer and the rasterizer are below, so a
rebuild needs no SVG renderer and gives the same bytes every time.

Geometry is in the logo's own 32x32 viewBox, on a 32x32 tile with rx=5. Luminor's mark, as on luminorliving.com, is
one stroke of width 3.2 with SVG's default butt ends and mitred corners. Kepler's mark is the capital K of Hanken
Grotesk, the site's text and heading face, as a filled outline: `glyph.py` reads it from the font.
"""
import struct
import zlib
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
# From luminorliving.com, _ds/luminor-design-system-…/tokens/colors.css
PRIMARY = "#122E2B"  # --lum-primary: the tile
SIGNAL = "#D9922B"  # --lum-signal: the mark on a light page
SIGNAL_DARK = "#E6A542"  # --lum-signal in [data-theme="dark"]: the mark on a dark page
SURFACE = "#FBFAF8"  # --lum-surface: a light page
SURFACE_DARK = "#0E1F1D"  # --lum-surface in [data-theme="dark"]: a dark page
BORDER_DARK = "#33544E"  # --lum-border-strong in [data-theme="dark"]: the tile's outline on a dark page
STROKE = 3.2
SIZES = (32, 64, 128, 256, 512, 1024)

LUMINOR = [(7, 25), (7, 17), (15, 17), (15, 9), (25, 9)]  # a stroke

# Hanken Grotesk ExtraBold (800, the site's heading weight), Version 3.013, from Google Fonts; SIL Open Font License.
# `python3 glyph.py <font>.ttf K` prints these contours, in font units (1000 per em, y up). All three are convex
# and straight-edged: the stem and the two arms, overlapping.
K_800 = [
    [(178, 206), (178, 387), (470, 697), (663, 697)],
    [(63, 0), (63, 697), (206, 697), (206, 0)],
    [(495, 0), (280, 343), (387, 442), (665, 0)],
]
K_CAP = 18  # the K's height in the tile, from y 7 to 25: about the Luminor mark's (from 7.4 to 25)


def place(contours, cap=K_CAP):
    """The glyph's contours in the tile: scaled to cap units tall, its bounds centred, y down."""
    for c in contours:  # the rasterizer fills each contour as a convex polygon
        turns = [(bx - ax) * (cy - by) - (by - ay) * (cx - bx)
                 for (ax, ay), (bx, by), (cx, cy) in zip(c, c[1:] + c[:1], c[2:] + c[:2])]
        assert all(t > 0 for t in turns) or all(t < 0 for t in turns), f"not convex: {c}"
    xs = [x for c in contours for x, _ in c]
    ys = [y for c in contours for _, y in c]
    scale = cap / (max(ys) - min(ys))
    left = 16 - (max(xs) - min(xs)) * scale / 2
    top = 16 - cap / 2
    return [[(round(left + (x - min(xs)) * scale, 2), round(top + (max(ys) - y) * scale, 2)) for x, y in c]
            for c in contours]


KEPLER = place(K_800)  # filled polygons

# "TR" for the test runner's GitHub App: T and R of the same font, as `glyph.py` prints them, each point (x, y,
# on_curve). The R has quadratic curves and a counter, so these are outlines, filled by the nonzero rule as in the font.
# The font kerns nothing between T and R, so the R starts at the T's advance.
T_800 = [[(219, 0, 1), (219, 569, 1), (9, 569, 1), (9, 697, 1), (573, 697, 1), (573, 569, 1), (364, 569, 1),
          (364, 0, 1)]]
R_800 = [
    [(63, 0, 1), (63, 697, 1), (301, 697, 1), (387, 697, 0), (492, 647, 0), (541, 555, 0), (541, 493, 1),
     (541, 394, 0), (428, 288, 0), (325, 282, 1), (299, 282, 0), (249, 282, 0), (233, 282, 1), (206, 282, 1),
     (206, 0, 1)],
    [(438, 0, 1), (265, 298, 1), (412, 315, 1), (604, 0, 1)],
    [(206, 410, 1), (286, 410, 1), (315, 410, 0), (366, 422, 0), (397, 457, 0), (397, 491, 1), (397, 526, 0),
     (366, 559, 0), (315, 569, 0), (286, 569, 1), (206, 569, 1)],
]
T_ADVANCE = 583
TR_CAP = 13  # the letters' height in the tile: the largest whole number that keeps "TR" inside the safe zone below


def place_outline(contours, cap):
    """Outline contours in the tile: scaled to cap units tall, their bounds centred, y down, curves kept."""
    xs = [x for c in contours for x, _, _ in c]
    ys = [y for c in contours for _, y, _ in c]
    scale = cap / (max(ys) - min(ys))
    left = 16 - (max(xs) - min(xs)) * scale / 2
    top = 16 - cap / 2
    return [[(round(left + (x - min(xs)) * scale, 2), round(top + (max(ys) - y) * scale, 2), on) for x, y, on in c]
            for c in contours]


# The Luminor mark full-bleed: the stroke's bounds (5.4 to 25 across, 7.4 to 25 down) centred, and the whole mark,
# stroke width included, scaled to 0.90: its far corners reach 11.85 units, about the K's 11.89, leaving a visible gap
# inside the safe circle below.
LUMINOR_FIT = (0.90, 15.2, 16.2)

TEST_RUNNER = place_outline(T_800 + [[(x + T_ADVANCE, y, on) for x, y, on in c] for c in R_800], TR_CAP)


def path_d(points):
    (x0, y0), rest = points[0], points[1:]
    return f"M{x0:g} {y0:g}" + "".join(f"L{x:g} {y:g}" for x, y in rest)


def polygons_d(polygons):
    return "".join(f"M{p[0][0]:g} {p[0][1]:g}" + "".join(f"L{x:g} {y:g}" for x, y in p[1:]) + "Z" for p in polygons)


def is_stroke(mark):
    return isinstance(mark[0][0], (int, float))


def is_outline(mark):
    return not is_stroke(mark) and len(mark[0][0]) == 3


def segments(contour):
    """A TrueType contour as segments: ("L", end) or ("Q", control, end), starting from its first on-curve point.
    Two off-curve points in a row imply an on-curve point halfway between them."""
    start = next(i for i, point in enumerate(contour) if point[2])
    points = contour[start:] + contour[:start]
    first, out, control = points[0][:2], [], None
    for x, y, on in points[1:] + points[:1]:
        if on:
            out.append(("Q", control, (x, y)) if control else ("L", (x, y)))
            control = None
        elif control:
            mid = ((control[0] + x) / 2, (control[1] + y) / 2)
            out.append(("Q", control, mid))
            control = (x, y)
        else:
            control = (x, y)
    return first, out


def outline_d(contours):
    parts = []
    for contour in contours:
        (x0, y0), segs = segments(contour)
        parts.append(f"M{x0:g} {y0:g}")
        for seg in segs[:-1] if segs[-1] == ("L", (x0, y0)) else segs:
            if seg[0] == "L":
                parts.append(f"L{seg[1][0]:g} {seg[1][1]:g}")
            else:
                parts.append(f"Q{seg[1][0]:g} {seg[1][1]:g} {round(seg[2][0], 3):g} {round(seg[2][1], 3):g}")
        parts.append("Z")
    return "".join(parts)


def flatten(contour, steps=16):
    """A contour as a polygon, each quadratic curve cut into steps straight pieces."""
    (x0, y0), segs = segments(contour)
    polygon, here = [(x0, y0)], (x0, y0)
    for seg in segs:
        if seg[0] == "L":
            here = seg[1]
            polygon.append(here)
        else:
            (cx, cy), (ex, ey) = seg[1], seg[2]
            for i in range(1, steps + 1):
                t = i / steps
                polygon.append(((1 - t) ** 2 * here[0] + 2 * (1 - t) * t * cx + t * t * ex,
                                (1 - t) ** 2 * here[1] + 2 * (1 - t) * t * cy + t * t * ey))
            here = (ex, ey)
    return polygon[:-1]


def svg(points, tile=True, dark=False, corner=5, fit=None):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32">']
    if tile:
        rx = f' rx="{corner:g}"' if corner else ""
        parts.append(f'<rect width="32" height="32"{rx} fill="{PRIMARY}"/>')
        if dark:
            parts.append(f'<rect x="0.5" y="0.5" width="31" height="31" rx="4.5" fill="none" stroke="{BORDER_DARK}"/>')
    colour = SIGNAL_DARK if dark else SIGNAL
    if fit:  # the mark scaled by s about the tile's centre after moving (cx, cy) there, its stroke with it
        scale, cx, cy = fit
        parts.append(f'<g transform="matrix({scale:g} 0 0 {scale:g} {round(16 - scale * cx, 4):g} '
                     f'{round(16 - scale * cy, 4):g})">')
    if is_stroke(points):
        parts.append(f'<path d="{path_d(points)}" fill="none" stroke="{colour}" stroke-width="{STROKE:g}"/>')
    elif is_outline(points):
        parts.append(f'<path d="{outline_d(points)}" fill="{colour}"/>')
    else:
        parts.append(f'<path d="{polygons_d(points)}" fill="{colour}"/>')
    if fit:
        parts.append("</g>")
    return "".join(parts) + "</svg>\n"


# --- The rasterizer: each layer's coverage, sampled on a supersampled grid ---

def rounded_rect(x, y, left, top, size, r):
    """Points inside a square with rounded corners."""
    cx = np.clip(x, left + r, left + size - r)
    cy = np.clip(y, top + r, top + size - r)
    inside = (x >= left) & (x <= left + size) & (y >= top) & (y <= top + size)
    return inside & ((x - cx) ** 2 + (y - cy) ** 2 <= r * r)


def convex(x, y, polygon):
    """Points inside a convex polygon, given in either winding order."""
    pos = np.ones_like(x, dtype=bool)
    neg = np.ones_like(x, dtype=bool)
    for (ax, ay), (bx, by) in zip(polygon, polygon[1:] + polygon[:1]):
        cross = (bx - ax) * (y - ay) - (by - ay) * (x - ax)
        pos &= cross >= 0
        neg &= cross <= 0
    return pos | neg


def nonzero(x, y, polygons):
    """Points inside polygons by the nonzero winding rule, as SVG and TrueType fill: a counter winds the other way."""
    winding = np.zeros(x.shape, dtype=np.int16)
    for polygon in polygons:
        for (ax, ay), (bx, by) in zip(polygon, polygon[1:] + polygon[:1]):
            if ay == by:
                continue
            side = (bx - ax) * (y - ay) - (by - ay) * (x - ax)
            if ay < by:  # downward on the page, y growing
                winding += ((ay <= y) & (y < by) & (side > 0)).astype(np.int16)
            else:
                winding -= ((by <= y) & (y < ay) & (side < 0)).astype(np.int16)
    return winding != 0


def stroke_pieces(points, width=STROKE, miter_limit=4.0):
    """The stroke as convex pieces: a rectangle per segment (butt ends) and a mitre or bevel per corner."""
    h = width / 2
    p = [np.array(pt, dtype=float) for pt in points]
    dirs = [(b - a) / np.linalg.norm(b - a) for a, b in zip(p, p[1:])]
    normal = [np.array([-d[1], d[0]]) for d in dirs]
    pieces = [[tuple(a + h * n), tuple(b + h * n), tuple(b - h * n), tuple(a - h * n)]
              for a, b, n in zip(p, p[1:], normal)]
    for i in range(1, len(p) - 1):
        d1, d2, v = dirs[i - 1], dirs[i], p[i]
        if np.dot(d1, d2) < -0.999:  # a reversal: the retrace covers it
            continue
        turn = d1[0] * d2[1] - d1[1] * d2[0]
        side = -1 if turn > 0 else 1
        o1, o2 = v + side * h * normal[i - 1], v + side * h * normal[i]
        bisector = (o1 - v) + (o2 - v)
        bisector /= np.linalg.norm(bisector)
        cos_half = np.dot(bisector, side * normal[i - 1])
        if 1 / cos_half <= miter_limit:
            pieces.append([tuple(v), tuple(o1), tuple(v + bisector * h / cos_half), tuple(o2)])
        else:
            pieces.append([tuple(v), tuple(o1), tuple(o2)])
    return pieces


def coverage(size, inside):
    """The share of each pixel's samples for which inside(x, y) holds."""
    ss = 16 if size <= 64 else 8 if size <= 256 else 4
    n = size * ss
    axis = ((np.arange(n, dtype=np.float64) + 0.5) / n) * 32
    x, y = np.meshgrid(axis, axis)
    return inside(x, y).reshape(size, ss, size, ss).mean(axis=(1, 3))


def rgb(hex_colour):
    return np.array([int(hex_colour[i:i + 2], 16) for i in (1, 3, 5)], dtype=float)


def render(size, points, tile, dark, background, corner=5, fit=None):
    colour = np.zeros((size, size, 3))
    alpha = np.zeros((size, size))

    def over(cov, hex_colour):
        nonlocal colour, alpha
        out = cov + alpha * (1 - cov)
        mix = (rgb(hex_colour) * cov[..., None] + colour * (alpha * (1 - cov))[..., None])
        colour = np.where(out[..., None] > 0, mix / np.maximum(out, 1e-12)[..., None], 0)
        alpha = out

    if background:
        over(np.ones((size, size)), background)
    if tile:
        over(coverage(size, lambda x, y: rounded_rect(x, y, 0, 0, 32, corner)), PRIMARY)
        if dark:
            over(coverage(size, lambda x, y: rounded_rect(x, y, 0, 0, 32, 5) & ~rounded_rect(x, y, 1, 1, 30, 4)),
                 BORDER_DARK)
    if is_outline(points):
        polygons = [flatten(contour) for contour in points]
        inside = lambda x, y: nonzero(x, y, polygons)  # noqa: E731
    else:
        pieces = stroke_pieces(points) if is_stroke(points) else points
        inside = lambda x, y: np.logical_or.reduce([convex(x, y, piece) for piece in pieces])  # noqa: E731
    if fit:
        scale, cx, cy = fit
        unfitted = inside
        inside = lambda x, y: unfitted(cx + (x - 16) / scale, cy + (y - 16) / scale)  # noqa: E731
    over(coverage(size, inside), SIGNAL_DARK if dark else SIGNAL)
    rgba = np.dstack([np.round(colour), np.round(alpha * 255)]).astype(np.uint8)
    return rgba


def png(rgba):
    height, width, _ = rgba.shape
    raw = b"".join(b"\x00" + rgba[row].tobytes() for row in range(height))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def write(folder, name, points):
    """One mark's files: four SVGs and, for each size, four PNGs."""
    folder.mkdir(parents=True, exist_ok=True)
    versions = {
        f"{name}": dict(tile=True, dark=False),
        f"{name}-dark": dict(tile=True, dark=True),
        f"{name}-mark": dict(tile=False, dark=False),
        f"{name}-mark-dark": dict(tile=False, dark=True),
    }
    for file, options in versions.items():
        (folder / f"{file}.svg").write_text(svg(points, **options), encoding="utf-8")
    pngs = folder / "png"
    pngs.mkdir(exist_ok=True)
    for size in SIZES:
        for file, options, background in [
            (f"{name}-{size}", versions[name], None),
            (f"{name}-on-light-{size}", versions[name], SURFACE),
            (f"{name}-dark-on-dark-{size}", versions[f"{name}-dark"], SURFACE_DARK),
            (f"{name}-mark-{size}", versions[f"{name}-mark"], None),
        ]:
            (pngs / f"{file}.png").write_bytes(png(render(size, points, background=background, **options)))


# App icons: the platform rounds or masks the square itself (iOS, iPadOS, macOS; Android's maskable icons), so the
# tile is full-bleed, without corners of its own. A maskable icon may lose everything outside a circle of 40% of its
# size around the centre; the K stays inside it.
APP_ICON_SIZES = (180, 192, 512)
SAFE_RADIUS = 0.4 * 32


def write_full_bleed(folder, name, polygons, sizes=APP_ICON_SIZES, fit=None):
    """The app icon: the mark on a square tile, as an SVG and PNGs at the app icon sizes."""
    outline = stroke_pieces(polygons) if is_stroke(polygons) else polygons
    scale, cx, cy = fit or (1, 16, 16)
    furthest = max(scale * ((p[0] - cx) ** 2 + (p[1] - cy) ** 2) ** 0.5 for polygon in outline for p in polygon)
    assert furthest <= SAFE_RADIUS, f"the mark reaches {furthest:.2f} from the centre, beyond the safe zone"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "png").mkdir(exist_ok=True)
    (folder / f"{name}-full-bleed.svg").write_text(svg(polygons, corner=0, fit=fit), encoding="utf-8")
    for size in sizes:
        rgba = render(size, polygons, tile=True, dark=False, background=None, corner=0, fit=fit)
        (folder / "png" / f"{name}-full-bleed-{size}.png").write_bytes(png(rgba))


def preview():
    """The Luminor logo and the Kepler K at 16, 32 and 64 px, on a light and a dark page."""
    marks = [LUMINOR, KEPLER]
    pad, sizes = 16, (16, 32, 64)
    width = pad + sum(s + pad for s in sizes) * len(marks)
    height = pad + (max(sizes) + pad) * 2
    sheet = np.zeros((height, width, 4), dtype=np.uint8)
    for row, (page, dark) in enumerate([(SURFACE, False), (SURFACE_DARK, True)]):
        top = pad // 2 + row * (max(sizes) + pad)
        sheet[top - pad // 2:top - pad // 2 + max(sizes) + pad, :, :3] = rgb(page)
        sheet[top - pad // 2:top - pad // 2 + max(sizes) + pad, :, 3] = 255
        x = pad
        for points in marks:
            for s in sizes:
                tile = render(s, points, tile=True, dark=dark, background=page)
                y = top + pad // 2 + (max(sizes) - s) // 2
                sheet[y:y + s, x:x + s] = tile
                x += s + pad
    return sheet


def preview_full_bleed(mark, sizes=(32, 64, 200)):
    """A full-bleed icon at the sizes it is shown at, on a light and a dark page."""
    pad = 16
    width = pad + sum(s + pad for s in sizes)
    height = (max(sizes) + pad) * 2
    sheet = np.zeros((height, width, 4), dtype=np.uint8)
    sheet[..., 3] = 255
    for row, page in enumerate([SURFACE, SURFACE_DARK]):
        top = row * (max(sizes) + pad)
        sheet[top:top + max(sizes) + pad, :, :3] = rgb(page)
        x = pad
        for s in sizes:
            y = top + pad // 2 + (max(sizes) - s) // 2
            sheet[y:y + s, x:x + s] = render(s, mark, tile=True, dark=False, background=page, corner=0)
            x += s + pad
    return sheet


if __name__ == "__main__":
    write(HERE / "luminor", "luminor", LUMINOR)
    write(HERE / "kepler", "kepler", KEPLER)
    write_full_bleed(HERE / "kepler", "kepler", KEPLER)
    (HERE / "preview.png").write_bytes(png(preview()))
    write_full_bleed(HERE / "luminor", "luminor", LUMINOR, sizes=(180, 192, 200, 512, 1024), fit=LUMINOR_FIT)
    write_full_bleed(HERE / "test-runner", "test-runner", TEST_RUNNER, sizes=(200, 512, 1024))
    (HERE / "test-runner" / "preview.png").write_bytes(png(preview_full_bleed(TEST_RUNNER)))

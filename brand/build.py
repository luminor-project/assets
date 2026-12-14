"""Build the Luminor and Kepler logo files: SVGs with fixed colours, and PNGs rasterized from the same geometry.

Run `python3 build.py` in this directory (Python 3.9+ with numpy). The PNG writer and the rasterizer are below, so a
rebuild needs no SVG renderer and gives the same bytes every time.

Geometry is in the logo's own 32x32 viewBox. Like the original on luminorliving.com, a mark is one stroke of width
3.2 with SVG's default butt ends and mitred corners, on a 32x32 tile with rx=5.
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

# Each mark: a polyline (one continuous path). A K has four free ends, so its path retraces itself; the retraced
# segments lie exactly on top of each other.
LUMINOR = [(7, 25), (7, 17), (15, 17), (15, 9), (25, 9)]
KEPLER = {
    "a-classic": [(10, 7), (10, 25), (10, 16), (23, 7), (10, 16), (23, 25)],
    "b-stairs": [(10, 7), (10, 25), (10, 16), (16, 16), (16, 11), (22, 11), (22, 7), (22, 11), (16, 11), (16, 21),
                 (22, 21), (22, 25)],
    "c-angular": [(11, 7), (11, 25), (11, 16), (20, 7), (24, 7), (20, 7), (11, 16), (20, 25), (24, 25)],
}


def path_d(points):
    (x0, y0), rest = points[0], points[1:]
    return f"M{x0:g} {y0:g}" + "".join(f"L{x:g} {y:g}" for x, y in rest)


def svg(points, tile=True, dark=False):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32">']
    if tile:
        parts.append(f'<rect width="32" height="32" rx="5" fill="{PRIMARY}"/>')
        if dark:
            parts.append(f'<rect x="0.5" y="0.5" width="31" height="31" rx="4.5" fill="none" stroke="{BORDER_DARK}"/>')
    colour = SIGNAL_DARK if dark else SIGNAL
    parts.append(f'<path d="{path_d(points)}" fill="none" stroke="{colour}" stroke-width="{STROKE:g}"/>')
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


def render(size, points, tile, dark, background):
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
        over(coverage(size, lambda x, y: rounded_rect(x, y, 0, 0, 32, 5)), PRIMARY)
        if dark:
            over(coverage(size, lambda x, y: rounded_rect(x, y, 0, 0, 32, 5) & ~rounded_rect(x, y, 1, 1, 30, 4)),
                 BORDER_DARK)
    pieces = stroke_pieces(points)
    over(coverage(size, lambda x, y: np.logical_or.reduce([convex(x, y, piece) for piece in pieces])),
         SIGNAL_DARK if dark else SIGNAL)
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


def preview():
    """The three K variants beside the Luminor logo at 16, 32 and 64 px, on a light and a dark page."""
    marks = [LUMINOR] + list(KEPLER.values())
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


if __name__ == "__main__":
    write(HERE / "luminor", "luminor", LUMINOR)
    for variant, points in KEPLER.items():
        write(HERE / "kepler" / "variants" / variant, f"kepler-{variant}", points)
    (HERE / "kepler" / "variants" / "preview.png").write_bytes(png(preview()))

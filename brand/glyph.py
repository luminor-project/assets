"""Print one glyph's outline from a TrueType font, as the contours build.py takes.

    python3 glyph.py HankenGrotesk-800.ttf K

Reads only the tables an outline needs (head, maxp, cmap format 4, loca, glyf; simple glyphs). Prints the font's
version and units per em, the glyph's advance and bounds, and its contours: each a list of (x, y, on_curve) in font
units, y up.
"""
import struct
import sys
from pathlib import Path


def tables(data):
    count = struct.unpack(">H", data[4:6])[0]
    return {data[12 + 16 * i:16 + 16 * i].decode("latin-1"): struct.unpack(">II", data[20 + 16 * i:28 + 16 * i])
            for i in range(count)}


def glyph_id(data, cmap_at, char):
    count = struct.unpack(">H", data[cmap_at + 2:cmap_at + 4])[0]
    for i in range(count):
        platform, encoding, offset = struct.unpack(">HHI", data[cmap_at + 4 + 8 * i:cmap_at + 12 + 8 * i])
        at = cmap_at + offset
        if (platform, encoding) in ((3, 1), (0, 3)) and struct.unpack(">H", data[at:at + 2])[0] == 4:
            segs = struct.unpack(">H", data[at + 6:at + 8])[0] // 2
            ends = struct.unpack(f">{segs}H", data[at + 14:at + 14 + 2 * segs])
            starts_at = at + 16 + 2 * segs
            starts = struct.unpack(f">{segs}H", data[starts_at:starts_at + 2 * segs])
            deltas = struct.unpack(f">{segs}h", data[starts_at + 2 * segs:starts_at + 4 * segs])
            ranges_at = starts_at + 4 * segs
            ranges = struct.unpack(f">{segs}H", data[ranges_at:ranges_at + 2 * segs])
            code = ord(char)
            for s in range(segs):
                if starts[s] <= code <= ends[s]:
                    if ranges[s] == 0:
                        return (code + deltas[s]) & 0xFFFF
                    g_at = ranges_at + 2 * s + ranges[s] + 2 * (code - starts[s])
                    return (struct.unpack(">H", data[g_at:g_at + 2])[0] + deltas[s]) & 0xFFFF
    raise SystemExit(f"{char!r} is not in the font")


def contours(data, glyf_at, offset):
    at = glyf_at + offset
    n, x_min, y_min, x_max, y_max = struct.unpack(">hhhhh", data[at:at + 10])
    if n < 0:
        raise SystemExit("a composite glyph; not supported")
    ends = struct.unpack(f">{n}H", data[at + 10:at + 10 + 2 * n])
    points = ends[-1] + 1
    p = at + 10 + 2 * n
    p += 2 + struct.unpack(">H", data[p:p + 2])[0]  # instructions
    flags = []
    while len(flags) < points:
        f = data[p]
        p += 1
        flags.append(f)
        if f & 8:
            flags.extend([f] * data[p])
            p += 1

    def coords(short, same):
        nonlocal p
        out, v = [], 0
        for f in flags:
            if f & short:
                d = data[p]
                p += 1
                v += d if f & same else -d
            elif not f & same:
                v += struct.unpack(">h", data[p:p + 2])[0]
                p += 2
            out.append(v)
        return out

    xs, ys = coords(2, 16), coords(4, 32)
    result, start = [], 0
    for end in ends:
        result.append([(xs[i], ys[i], bool(flags[i] & 1)) for i in range(start, end + 1)])
        start = end + 1
    return (x_min, y_min, x_max, y_max), result


def main(font, char):
    data = Path(font).read_bytes()
    t = tables(data)
    units = struct.unpack(">H", data[t["head"][0] + 18:t["head"][0] + 20])[0]
    long_loca = struct.unpack(">h", data[t["head"][0] + 50:t["head"][0] + 52])[0] == 1
    gid = glyph_id(data, t["cmap"][0], char)
    loca = t["loca"][0]
    offset = (struct.unpack(">I", data[loca + 4 * gid:loca + 4 * gid + 4])[0] if long_loca
              else 2 * struct.unpack(">H", data[loca + 2 * gid:loca + 2 * gid + 2])[0])
    metrics = struct.unpack(">H", data[t["hmtx"][0] + 4 * gid:t["hmtx"][0] + 4 * gid + 2])[0] \
        if gid < struct.unpack(">H", data[t["hhea"][0] + 34:t["hhea"][0] + 36])[0] else None
    bounds, outline = contours(data, t["glyf"][0], offset)
    name_at = t["name"][0]
    count, strings = struct.unpack(">HH", data[name_at + 2:name_at + 6])
    names = {}
    for i in range(count):
        platform, _, lang, nid, length, off = struct.unpack(">6H", data[name_at + 6 + 12 * i:name_at + 18 + 12 * i])
        if platform == 3 and lang == 0x409:
            names[nid] = data[name_at + strings + off:name_at + strings + off + length].decode("utf-16-be")
    print(f"# {names.get(4)}, {names.get(5)}; {units} units per em; advance {metrics}; bounds {bounds}")
    print(outline)


if __name__ == "__main__":
    main(*sys.argv[1:])

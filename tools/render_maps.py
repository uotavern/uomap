#!/usr/bin/env python3
"""Render the facet images the site needs from Ultima Online client files.

Usage: python3 tools/render_maps.py <client_dir> [output_dir]

Each pixel is one map tile, coloured from radarcol.mul by the topmost land
or static tile. Reads map{n}LegacyMUL.uop (or map{n}.mul), staidx{n}.mul,
statics{n}.mul and radarcol.mul. Needs: pip install numpy Pillow
"""
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

# facet name -> (file index, width, height)
FACETS = {
    "felucca": (0, 7168, 4096),
    "trammel": (1, 7168, 4096),
    "ilshenar": (2, 2304, 1600),
    "malas": (3, 2560, 2048),
    "tokuno": (4, 1448, 1448),
}
LAND = np.dtype([("header", "<u4"), ("tiles", [("id", "<u2"), ("z", "i1")], 64)])
INDEX = np.dtype([("offset", "<i4"), ("length", "<i4"), ("extra", "<i4")])
M = 0xFFFFFFFF
# js/data.js stretches these two images over 7170x4098, so pad them to that size
# to keep one pixel per tile.
CANVAS = {"felucca": (7170, 4098), "trammel": (7170, 4098)}


def uop_hash(name):
    """Bob Jenkins' hashlittle2, as used for UOP entry names."""
    s = name.encode("ascii")
    rot = lambda v, n: ((v << n) | (v >> (32 - n))) & M
    a = b = c = (len(s) + 0xDEADBEEF) & M
    while len(s) > 12:
        x, y, z = struct.unpack("<3I", s[:12])
        a, b, c = (a + x) & M, (b + y) & M, (c + z) & M
        a = ((a - c) & M) ^ rot(c, 4); c = (c + b) & M
        b = ((b - a) & M) ^ rot(a, 6); a = (a + c) & M
        c = ((c - b) & M) ^ rot(b, 8); b = (b + a) & M
        a = ((a - c) & M) ^ rot(c, 16); c = (c + b) & M
        b = ((b - a) & M) ^ rot(a, 19); a = (a + c) & M
        c = ((c - b) & M) ^ rot(b, 4); b = (b + a) & M
        s = s[12:]
    x, y, z = struct.unpack("<3I", s.ljust(12, b"\0"))
    a, b, c = (a + x) & M, (b + y) & M, (c + z) & M
    c = ((c ^ b) - rot(b, 14)) & M
    a = ((a ^ c) - rot(c, 11)) & M
    b = ((b ^ a) - rot(a, 25)) & M
    c = ((c ^ b) - rot(b, 16)) & M
    a = ((a ^ c) - rot(c, 4)) & M
    b = ((b ^ a) - rot(a, 14)) & M
    c = ((c ^ b) - rot(b, 24)) & M
    return (b << 32) | c


def read_uop(path, index):
    data = path.read_bytes()
    magic, _, _, block, _, _ = struct.unpack_from("<IIIqII", data)
    if magic != 0x50594D:
        sys.exit(f"{path} is not a UOP file")
    entries = {}
    while block:
        count, following = struct.unpack_from("<iq", data, block)
        for i in range(count):
            offset, header, packed, size, key, _, flag = struct.unpack_from(
                "<qiiiQIh", data, block + 12 + i * 34)
            if offset:
                if flag:
                    sys.exit(f"{path} has compressed entries, which are not supported")
                entries[key] = data[offset + header:offset + header + size]
        block = following
    parts = []
    while (key := uop_hash(f"build/map{index}legacymul/{len(parts):08d}.dat")) in entries:
        parts.append(entries[key])
    if len(parts) != len(entries):
        print(f"  note: used {len(parts)} of {len(entries)} entries in {path.name}")
    return b"".join(parts)


def find(client, name):
    for path in client.iterdir():
        if path.name.lower() == name.lower():
            return path
    return None


def render(client, index, width, height, colors):
    bw, bh = width // 8, height // 8
    uop = find(client, f"map{index}LegacyMUL.uop")
    raw = read_uop(uop, index) if uop else find(client, f"map{index}.mul").read_bytes()
    if len(raw) < bw * bh * LAND.itemsize:
        sys.exit(f"map{index}: {len(raw)} bytes is too short for {width}x{height}")
    # Blocks run down each column; tiles run along each row of a block.
    land = np.frombuffer(raw, LAND, bw * bh)["tiles"].reshape(bw, bh, 8, 8)
    land = land.transpose(1, 2, 0, 3).reshape(height, width)
    color = colors[land["id"] & 0x3FFF]
    top = land["z"].astype(np.int16)

    idx = np.frombuffer(find(client, f"staidx{index}.mul").read_bytes(), INDEX)[:bw * bh]
    statics = find(client, f"statics{index}.mul").read_bytes()
    for block in np.flatnonzero((idx["offset"] >= 0) & (idx["length"] > 0)):
        bx, by = divmod(int(block), bh)
        offset, length = int(idx["offset"][block]), int(idx["length"][block])
        for tile, x, y, z, _ in iter_statics(statics, offset, length):
            px, py = bx * 8 + x, by * 8 + y
            entry = 0x4000 + tile
            if z >= top[py, px] and entry < len(colors) and colors[entry]:
                top[py, px] = z
                color[py, px] = colors[entry]

    rgb = np.stack([(color >> s & 31) * 255 // 31 for s in (10, 5, 0)], axis=-1)
    return Image.fromarray(rgb.astype(np.uint8))


def iter_statics(data, offset, length):
    return struct.iter_unpack("<HBBbH", data[offset:offset + length // 7 * 7])


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    client = Path(sys.argv[1])
    out = Path(sys.argv[2] if len(sys.argv) == 3 else "images")
    out.mkdir(parents=True, exist_ok=True)
    colors = np.frombuffer(find(client, "radarcol.mul").read_bytes(), "<u2").astype(np.uint32)
    for name, (index, width, height) in FACETS.items():
        path = out / f"map_{name}.png"
        image = render(client, index, width, height, colors)
        if name in CANVAS:
            image = image.crop((0, 0, *CANVAS[name]))
        image.save(path, optimize=True)
        print(f"{path}: {image.width}x{image.height}, {path.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()

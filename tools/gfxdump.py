"""Unpack every image in the game's archives to PNG: LZ, nested (offset, size) tables, TIM.

usage: gfxdump.py TREE OUTDIR     (TREE = dumpsxiso's file tree)
Writes OUTDIR/<ARCHIVE>/<entry>[.sub...].png and OUTDIR/index.tsv.
"""
import struct
import sys
from pathlib import Path

from PIL import Image

import far
import lz

ARCHIVES = ["GRAPH", "MG", "MG0", "MG1", "MG2", "MG9"]


def colour(value):
    r, g, b = ((value >> shift & 31) * 255 // 31 for shift in (0, 5, 10))
    return (r, g, b)


def tim(data, pos=0):
    """(image, info, end) for the TIM at pos, or None."""
    try:
        magic, flags = struct.unpack_from("<II", data, pos)
        if magic != 0x10 or flags & ~0xF or flags & 7 > 3:
            return None
        bpp = (4, 8, 16, 24)[flags & 7]
        off, clut, clut_at = pos + 8, None, None
        if flags & 8:
            size, cx, cy, cw, ch = struct.unpack_from("<IHHHH", data, off)
            if size != 12 + cw * ch * 2:
                return None
            clut = struct.unpack_from(f"<{cw * ch}H", data, off + 12)
            clut_at = (cx, cy, cw, ch)
            off += size
        size, x, y, w, h = struct.unpack_from("<IHHHH", data, off)
        if size != 12 + w * h * 2 or not w or not h or off + size > len(data):
            return None
        pix = data[off + 12:off + size]
        width = w * 16 // bpp
        img = Image.new("RGB", (width, h))
        if bpp == 16:
            img.putdata([colour(v) for v in struct.unpack(f"<{w * h}H", pix)])
        elif bpp == 24:
            img = Image.frombytes("RGB", (width, h), pix[:width * h * 3])
        else:
            if clut is None:
                clut = tuple(range(0, 32768, 32768 // (1 << bpp)))
            idx = pix if bpp == 8 else [n for b in pix for n in (b & 15, b >> 4)]
            img.putdata([colour(clut[i % len(clut)]) for i in idx])
        return img, f"{bpp}bpp {width}x{h} vram {x},{y} clut {clut_at}", off + size
    except (struct.error, ValueError):
        return None


def unpack(data):
    """The blob behind either LZ header, or the data itself."""
    if len(data) > 8:
        if int.from_bytes(data[3:6], "big") == len(data):
            try:
                return lz.decompress(data), "lz"
            except (ValueError, IndexError):
                pass
        raw, total = struct.unpack_from("<II", data, 0)
        if 8 < total <= len(data) < total + 2048 and total < raw < 0x200000:
            try:
                return lz.decompress_words(data), "lz2"
            except ValueError:
                pass
    return data, ""


def table(data):
    """Sub-entries of an (offset, size) table at the start of data, or []."""
    if len(data) < 16:
        return []
    first = struct.unpack_from("<I", data, 0)[0]
    if not 8 <= first <= 0x1000 or first % 4 or first > len(data):
        return []
    subs, prev = [], first
    for pos in range(0, first - 7, 8):
        off, size = struct.unpack_from("<II", data, pos)
        if not size:
            break
        if off < prev or off + size > len(data):
            return []
        prev = off + size
        subs.append(data[off:off + size])
    return subs


def walk(data, name, outdir, rows, depth=0):
    data, how = unpack(data)
    found, pos = 0, 0
    while True:
        pos = data.find(b"\x10\0\0\0", pos)
        if pos < 0:
            break
        hit = None if pos % 4 else tim(data, pos)
        if hit:
            img, info, end = hit
            label = f"{name}@{pos:x}" if pos else name
            img.save(outdir / f"{label}.png")
            rows.append((outdir.name, label, how, info))
            found, pos = found + 1, end
        else:
            pos += 1
    if not found and depth < 3:
        for i, sub in enumerate(table(data)):
            walk(sub, f"{name}.{i:03d}", outdir, rows, depth + 1)


def main():
    tree, out = Path(sys.argv[1]), Path(sys.argv[2])
    rows = []
    for arc in ARCHIVES:
        outdir = out / arc
        outdir.mkdir(parents=True, exist_ok=True)
        for i, entry in enumerate(far.read(tree / f"{arc}.FAR")):
            walk(entry, f"{i:04d}", outdir, rows)
        print(arc, sum(r[0] == arc for r in rows))
    with open(out / "index.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("archive\tname\tpacking\tinfo\n")
        f.writelines("\t".join(r) + "\n" for r in rows)


if __name__ == "__main__":
    main()

"""The textured GPU primitives in a RAM dump (tools/debug/fullram.lua): which part of which atlas is drawn where.

    python -X utf8 tools/debug/prims.py DUMP [--all]

Per sprite: address, code, screen x,y, texture u,v, size, CLUT x,y; per quad: its corners. Without --all only those on
the screen. The page of a sprite is set by an earlier draw-mode primitive, so it isn't shown.
"""
import struct
import sys
from pathlib import Path

SIZES = {0x64: None, 0x74: (8, 8), 0x7C: (16, 16)}


def sprites(ram):
    for at in range(0, len(ram) - 24, 4):
        code = ram[at + 7]
        if code & 0xFC in SIZES and ram[at + 3] in (3, 4):
            x, y, u, v, clut, w, h = struct.unpack_from("<hhBBHHH", ram, at + 8)
            w, h = SIZES[code & 0xFC] or (w, h)
            if 0 < w <= 256 and 0 < h <= 256:
                yield at, code, (x, y), (u, v), (w, h), clut
        if code & 0xFC == 0x2C and ram[at + 3] in (9, 10):
            v = struct.unpack_from("<" + "hhBBH" * 4, ram, at + 8)
            xy = [(v[i], v[i + 1]) for i in range(0, 20, 5)]
            uv = [(v[i + 2], v[i + 3]) for i in range(0, 20, 5)]
            if uv[3][0] >= uv[0][0] and uv[3][1] >= uv[0][1]:
                yield at, code, xy[0], uv[0], (uv[3][0] - uv[0][0], uv[3][1] - uv[0][1]), v[4]


def main():
    ram, everything = Path(sys.argv[1]).read_bytes(), "--all" in sys.argv
    for at, code, (x, y), (u, v), (w, h), clut in sprites(ram):
        if everything or -w < x < 320 and -h < y < 240:
            print(f"{0x80000000 + at:08x} {code:02x} xy {x:4},{y:4}  uv {u:3},{v:3}  {w:3}x{h:<3} clut {clut % 64 * 16},{clut >> 6}")


if __name__ == "__main__":
    main()

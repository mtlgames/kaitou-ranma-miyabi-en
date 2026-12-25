"""FAR archives (SCENARIO, GRAPH, SOUND, MG*): a table of (u32 start sector, u32 byte size), then
sector-aligned entries. The table ends at a zero size or where the first entry begins.

usage: far.py list FILE.FAR | far.py unpack FILE.FAR OUTDIR
"""
import struct
import sys
from pathlib import Path

SECTOR = 2048


def slot_entries(data):
    """All non-zero (index, sector, byte_size) entries before the first entry's sector.
    Skips empty mid-table slots such as MG2.FAR slots 3..13 (sector=130, size=0)."""
    end = struct.unpack_from("<I", data, 0)[0] * SECTOR
    out = []
    for pos in range(0, end, 8):
        sector, size = struct.unpack_from("<II", data, pos)
        if size:
            out.append((pos // 8, sector, size))
    return out


def entries(data):
    return [(sector, size) for _, sector, size in slot_entries(data)]


def read(path):
    data = Path(path).read_bytes()
    return [data[s * SECTOR:s * SECTOR + n] for s, n in entries(data)]


def main():
    cmd, path = sys.argv[1], sys.argv[2]
    data = Path(path).read_bytes()
    for i, (s, n) in enumerate(entries(data)):
        blob = data[s * SECTOR:s * SECTOR + n]
        if cmd == "list":
            print(i, s, n, blob[:12].hex(" "))
        else:
            out = Path(sys.argv[3])
            out.mkdir(parents=True, exist_ok=True)
            (out / f"{i:04d}.bin").write_bytes(blob)


if __name__ == "__main__":
    main()

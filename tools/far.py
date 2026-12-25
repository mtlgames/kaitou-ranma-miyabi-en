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


def rebuild(data, new):
    """The archive with entries replaced ({slot index: bytes}); later entries move, empty slots keep pointing at the
    entry that follows them. Unchanged input gives back the same bytes."""
    slots = [struct.unpack_from("<II", data, pos) for pos in range(0, struct.unpack_from("<I", data, 0)[0] * SECTOR, 8)]
    last = max(i for i, (_, size) in enumerate(slots) if size)
    table, body = bytearray(data[:slots[0][0] * SECTOR]), bytearray()
    first = sector = slots[0][0]
    for i, (old, size) in enumerate(slots):
        if i > last and not (size == 0 and old):
            break
        blob = new.get(i, data[old * SECTOR:old * SECTOR + size])
        struct.pack_into("<II", table, 8 * i, sector, len(blob))
        if i in new:
            body += blob + b"\0" * (-len(blob) % SECTOR)
        elif size:
            span = size + (-size % SECTOR)
            body += data[old * SECTOR:old * SECTOR + span].ljust(span, b"\0")
        if i == last:
            end = len(body) - (-len(blob) % SECTOR)
        sector = first + len(body) // SECTOR
    if len(data) % SECTOR:  # the original's last entry isn't padded either
        del body[end:]
    return bytes(table + body)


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

"""Phase 1 done-when: docs/re records the formats and the graphics survey, and the recorded formats hold
on the disc: every script parses and every jump lands, every LZ entry decodes to its header size.

usage: python -X utf8 tools/check_phase1.py
"""
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))

import check_rom  # noqa: E402
import far  # noqa: E402
import lz  # noqa: E402

TREE = ROOT / "work/disc/tree"


def dump_disc():
    exe = next((ROOT / "tools/mkpsxiso").rglob("dumpsxiso*"))
    TREE.parent.mkdir(parents=True, exist_ok=True)
    cue = next((ROOT / "rom").glob("*.cue"))
    # Relative -x: the path is written verbatim into layout.xml.
    subprocess.run([str(exe), "-x", "work/disc/tree", "-s", "work/disc/layout.xml", str(cue)],
                   cwd=ROOT, check=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)


def check_scripts():
    jumps = messages = 0
    for n, data in enumerate(far.read(TREE / "SCENARIO.FAR")):
        pos, starts, targets = 0, set(), []
        while pos < len(data):
            op, length = data[pos], data[pos + 1]
            assert length >= 2 and pos + length <= len(data), f"script {n}: bad length at {pos:#x}"
            starts.add(pos)
            if op == 0x12:
                targets.append(pos + struct.unpack_from("<h", data, pos + 2)[0])
            elif op == 0xFF and length > 2:
                data[pos + 2:pos + length].rstrip(b"\0").decode("cp932")
                messages += 1
            pos += length
        assert all(t in starts or t == len(data) for t in targets), f"script {n}: jump off an instruction"
        jumps += len(targets)
    return jumps, messages


def check_lz():
    bytes_lz = words_lz = 0
    for data in far.read(TREE / "GRAPH.FAR"):
        if len(data) > 8 and int.from_bytes(data[3:6], "big") == len(data):
            lz.decompress(data)
            bytes_lz += 1
    for name in ("MG0", "MG9"):
        for data in far.read(TREE / f"{name}.FAR"):
            total = int.from_bytes(data[4:8], "little")
            if total == len(data):
                lz.decompress_words(data)
                words_lz += 1
    assert bytes_lz >= 900 and words_lz >= 10, f"too few LZ entries: {bytes_lz}, {words_lz}"
    return bytes_lz, words_lz


def main():
    check_rom.check()
    for name in ("README.md", "text.md", "archives.md", "graphics.md", "graphics.tsv"):
        assert (ROOT / "docs/re" / name).stat().st_size > 0, f"docs/re/{name} is empty"
    rows = (ROOT / "docs/re/graphics.tsv").read_text(encoding="utf-8").splitlines()[1:]
    assert len(rows) >= 164 and all(r.count("\t") == 3 for r in rows), "graphics.tsv rows"
    if not (TREE / "SCENARIO.FAR").exists():
        dump_disc()
    print("jumps %d, messages %d" % check_scripts())
    print("LZ entries %d + %d" % check_lz())
    print("phase 1 ok, %d graphics rows" % len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())

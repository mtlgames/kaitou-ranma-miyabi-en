"""English codec, inserter and engine patch."""
import re
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))

import boxgroups  # noqa: E402
import entext  # noqa: E402
import extract  # noqa: E402
import far  # noqa: E402
import insert  # noqa: E402

TREE = extract.TREE


def instructions(script):
    out, pos = [], 0
    while pos < len(script):
        out.append(pos)
        pos += script[pos + 1]
    assert pos == len(script)
    return out


def test_codec_splits_controls_from_letters():
    assert entext.encode("A/Nb#3c&060/P") == b"A/Nb#3c&060/P"
    assert entext.encode("50/50 #x <y> a&b") == b"50\x0150 \x02x \x04y> a\x03b"
    assert entext.encode("＜Bob＞") == b"\x81\x83Bob\x81\x84"
    with pytest.raises(entext.EncodeError):
        entext.encode("漢")


def test_every_code_has_a_glyph_and_width():
    widths = entext.width_table()
    assert len(widths) == 128
    for char, code in entext.CODES.items():
        assert 0 < widths[code] <= 16
        assert char == " " or any(entext.bitmap(char)), char


def test_far_rebuild_without_changes_is_identical():
    for name in ("SCENARIO.FAR", "GRAPH.FAR", "MG.FAR"):
        data = (TREE / name).read_bytes()
        assert far.rebuild(data, {}) == data, name


def test_script_jumps_follow_grown_messages():
    """Grow every message of every script by 2 to 20 bytes: each jump must still reach the same instruction."""
    jumps = 0
    for n, data in enumerate(far.read(TREE / "SCENARIO.FAR")):
        assert insert.build_script(data, {}) == data, n
        old = instructions(data)
        messages = [p for p in old if data[p] == 0xFF and data[p + 2:p + data[p + 1]].rstrip(b"\0")]
        new = {}
        for k, p in enumerate(messages):
            body = data[p + 2:p + data[p + 1]].rstrip(b"\0")
            new[p] = (body + b"x" * (2 + k % 19))[:251]
        grown = insert.build_script(data, new)
        moved = dict(zip(old, instructions(grown)))
        for p in old:
            assert data[p] == grown[moved[p]]
            for field in insert.jump_fields(data, p):
                target = p + struct.unpack_from("<h", data, p + field)[0]
                got = moved[p] + struct.unpack_from("<h", grown, moved[p] + field)[0]
                assert got == moved[target], (n, hex(p))
                jumps += 1
    assert jumps == 6798  # 2672 of 0x12, 133 of 0x18, 2086 of 0x1A, 1907 of 0x1C


def test_flag_branch_is_a_jump():
    """0x1A (handler 0x8002E978) adds the s16 at +4 when a flag is set. Left out, script 90 froze the game on its way
    to script 9: the branch landed in the middle of a message."""
    data = bytes((0x1A, 6, 1, 0x60, 10, 0, 0xFF, 4, 0x41, 0, 0x00, 2))
    grown = insert.build_script(data, {6: b"A much longer line."})
    assert list(insert.jump_fields(data, 0)) == [4]
    assert grown[struct.unpack_from("<h", grown, 4)[0]] == 0x00


def hooks(source):
    """[(start, end)] of the code asm/<source>.asm may write: its .org blocks, bounded by .area or line count."""
    out, start = [], None
    names = dict(re.findall(r"^(\w+)\s+equ\s+(0x[0-9A-Fa-f]+)", source, re.M))
    for line in source.splitlines():
        code = line.split(";")[0].strip()
        if code.startswith(".org"):
            word = code.split()[1]
            start = int(names.get(word, word), 16)
            out.append([start, start])
        elif code.startswith(".area") and code.split()[1].startswith("0x"):
            out[-1][1] = int(code.split()[1][:10], 16)
        elif start and code and code[0] != "." and not code.endswith(":") and out[-1][1] < start + 0x100:
            out[-1][1] = max(out[-1][1], start + 4 * (1 + (out[-1][1] - start) // 4))
    return out


@pytest.mark.parametrize("source,base", [("text", 0x8000F800), ("mg1", 0x80120000), ("mg2", 0x80120000), ("mg3", 0x80120000)])
def test_patches_stay_inside_their_hooks(source, base, tmp_path):
    exe = (TREE / extract.EXE).read_bytes() if hasattr(extract, "EXE") else (TREE / insert.EXE).read_bytes()
    _, codes = insert.font_and_codes(exe, far.read(TREE / "GRAPH.FAR")[5])
    data = exe if source == "text" else far.read(TREE / "MG.FAR")[int(source[2])]
    tables = {"text": {"WIDTHS": entext.width_table(), "CODES": codes}, "mg1": {}, "mg2": {"ROWS": insert.preload_rows()},
              "mg3": {"PIXELS": entext.width_table()}}[source]
    new = insert.assemble(source, data, tmp_path, **tables)
    assert len(new) == len(data) and new != data
    files = [source, "menu"] if source == "text" else [source]  # text.asm includes menu.asm
    ranges = [r for f in files for r in hooks((ROOT / "asm" / f"{f}.asm").read_text(encoding="utf-8"))]
    if source == "mg2":
        ranges = [[0x80126154, 0x80126154 + 13 * 36]]
    stray = [hex(base + i) for i, (a, b) in enumerate(zip(data, new))
             if a != b and not any(s <= base + i < e for s, e in ranges)]
    assert not stray, stray[:10]


def test_every_string_has_a_measured_box():
    limits = boxgroups.limits()
    for doc in insert.load_docs():
        for e in doc["entries"]:
            if e["status"] != "data":
                assert boxgroups.group(e) in limits, e["id"]

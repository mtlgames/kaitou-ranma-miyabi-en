"""Put the English text, font and text engine into an unpacked disc tree (build.py calls patch_tree).

Where things go (docs/re/engine.md):
  SCENARIO.FAR     messages rewritten in place in the instruction stream, jumps recomputed
  GRAPH.FAR 25-35  string tables rebuilt
  GRAPH.FAR 5      loaded to 0x800F0000 at boot: the glyphs, then a string pool for the EXE's and MG.FAR's strings
  SLPS_018.25      asm/text.asm, and every pointer to a moved string
  MG.FAR 0-3       pointers to the moved strings
A string without English keeps its Japanese bytes.
"""
import json
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))

import boxgroups  # noqa: E402
import compose  # noqa: E402
import entext  # noqa: E402
import extract  # noqa: E402
import far  # noqa: E402
import tbl  # noqa: E402

FONT_BASE = 0x800F0000  # GRAPH.FAR entry 5
FONT_END = 0x800F8000  # the script buffer starts here
SCRIPT_MAX = 0x800F8000, 0x80100000  # script buffer: the game writes to 0x80100000 up (tools/debug/freeram.py)
SCRIPT_ROOM = SCRIPT_MAX[1] - SCRIPT_MAX[0]
MESSAGE_MAX = 252  # one instruction is at most 254 bytes: opcode, length, text, NUL, even
CODE_TABLE = 0x80083C20
KANA_GLYPHS = 169  # the first glyphs of the original table are kana; the BIOS font has those too
EXE = "SLPS_018.25"


def load_docs():
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted((ROOT / "script").glob("*/*.json"))]


def full_width(text):
    """ASCII as full-width Shift-JIS, for the memory card's block title: the console's card screen draws it."""
    return "".join("　" if c == " " else chr(ord(c) + 0xFEE0) for c in text).encode("cp932")


class Text:
    """Bytes for each entry: a build's override (marker build), else the composed English, else the Japanese."""

    def __init__(self, override=None):
        self.codec = tbl.Table.load(ROOT / "tbl" / "jp.tbl")
        self.override = override
        self.changed = 0

    def bytes(self, entry):
        if boxgroups.group(entry) == "save_title" and entry["en"] and not self.override:
            self.changed += 1
            return full_width(entry["en"])
        text = self.override(entry) if self.override else compose.compose(entry)
        if not text:
            return None
        self.changed += 1
        try:
            return entext.encode(text, japanese=entry["status"] == "data")
        except entext.EncodeError as err:
            sys.exit(f"{entry['id']}: {err}")


def jump_fields(data, pos):
    """Where the instruction at pos keeps its jumps (s16, relative to pos): 0x12 always jumps, 0x18, 0x1A (a flag
    test) and 0x1C on a condition; 0x1C with mode 0x10 is a switch of (value, jump) pairs. These are the handlers
    that add an argument to the instruction pointer (0x8002E700, 0x8002E930, 0x8002E9C4, 0x8002D32C)."""
    op, length = data[pos], data[pos + 1]
    if op == 0x12:
        return [2]
    if op in (0x18, 0x1A) and length == 6:
        return [4]
    if op == 0x1C:
        return range(6, length, 4) if data[pos + 3] == 0x10 else [6]
    return []


def build_script(data, new):
    """A script with messages replaced ({offset: bytes}) and its jumps recomputed."""
    out, moved, jumps, pos = bytearray(), {}, [], 0
    while pos < len(data):
        op, length = data[pos], data[pos + 1]
        moved[pos] = len(out)
        if op == 0xFF and pos in new:
            body = new[pos] + b"\0"
            body += b"\0" * (len(body) % 2)
            out += bytes((0xFF, len(body) + 2)) + body
        else:
            jumps += [(pos, len(out), field) for field in jump_fields(data, pos)]
            out += data[pos:pos + length]
        pos += length
    moved[pos] = len(out)
    for old, here, field in jumps:
        target = old + struct.unpack_from("<h", data, old + field)[0]
        struct.pack_into("<h", out, here + field, moved[target] - here)
    return bytes(out)


def patch_scenario(tree, docs, text):
    path = tree / "SCENARIO.FAR"
    data = path.read_bytes()
    scripts, new = far.read(path), {}
    for doc in docs:
        msgs = {}
        for e in doc["entries"]:
            raw = text.bytes(e)
            if raw is not None:
                if len(raw) + 1 > MESSAGE_MAX:
                    sys.exit(f"{e['id']}: {len(raw)} bytes, a message holds {MESSAGE_MAX - 1}")
                msgs[int(e["off"], 16)] = raw
        if msgs:
            n = doc["entry"]
            new[n] = build_script(scripts[n], msgs)
            if len(new[n]) > SCRIPT_ROOM:
                sys.exit(f"script {n}: {len(new[n])} bytes, the buffer holds {SCRIPT_ROOM}")
    write(path, far.rebuild(data, new))


def patch_graph(tree, docs, text, font):
    path = tree / "GRAPH.FAR"
    new = {5: font} if font else {}
    for doc in docs:
        raws = [text.bytes(e) for e in doc["entries"]]
        if any(r is not None for r in raws):
            new[doc["entry"]] = build_table(doc, raws, text.codec)
    write(path, far.rebuild(path.read_bytes(), new))


def build_table(doc, raws, codec):
    out = bytearray(int(doc["text_start"], 16))
    for i, off in enumerate(doc["top_offsets"]):
        struct.pack_into("<I", out, i * 4, int(off, 16))
    for e, raw in zip(doc["entries"], raws):
        at = len(out)
        out += (codec.encode(e["jp"]) if raw is None else raw) + b"\0"
        out += b"\0" * (len(out) % 2)  # the speaker-tag test reads a halfword
        for slot in e["ptrs"]:
            struct.pack_into("<I", out, int(slot, 16), at)
    return bytes(out)


def font_and_codes(exe, kana_font):
    """(glyph bitmaps, code table): the English letters, the narrow tag brackets, the kanji the BIOS font lacks."""
    codes, glyphs = [], bytearray()
    for char, code in entext.CODES.items():
        codes.append(code)
        glyphs += entext.bitmap(char)
    for char, like in (("＜", "<"), ("＞", ">")):
        codes.append(int.from_bytes(entext.TAGS[char], "big"))
        glyphs += entext.bitmap(like)
    at, n = CODE_TABLE - extract.EXE_BASE, 0
    while code := struct.unpack_from("<H", exe, at + 2 * n)[0]:
        if n >= KANA_GLYPHS:
            codes.append(code)
            glyphs += kana_font[30 * n:30 * n + 30]
        n += 1
    return bytes(glyphs), struct.pack(f"<{len(codes) + 1}H", *codes, 0)


class Pool:
    """Strings appended after the glyphs in GRAPH.FAR entry 5."""

    def __init__(self, glyphs):
        self.data = bytearray(glyphs)
        self.at = {}

    def add(self, raw):
        if raw not in self.at:
            self.data += b"\0" * (len(self.data) % 2)
            self.at[raw] = FONT_BASE + len(self.data)
            self.data += raw + b"\0"
            if FONT_BASE + len(self.data) > FONT_END:
                sys.exit("string pool full: 0x800F0000-0x800F7FFF")
        return self.at[raw]


def repoint(data, entry, addr):
    """Point every reference of an EXE or MG.FAR string at its new address."""
    for slot in entry["u32_ptrs"]:
        struct.pack_into("<I", data, int(slot, 16), addr)
    for lui, low, kind in entry["code_refs"]:
        lui, low = int(lui, 16), int(low, 16)
        reg = struct.unpack_from("<I", data, lui)[0] >> 16 & 31
        for off in range(lui + 4, low, 4):  # nothing else may use the register this lui set
            insn = struct.unpack_from("<I", data, off)[0]
            if insn >> 26 >= 8 and insn >> 26 != 15 and insn >> 21 & 31 == reg:
                sys.exit(f"{entry['id']}: {off:#x} shares the lui at {lui:#x}")
        high = addr >> 16 if kind == "ori" or not addr & 0x8000 else (addr >> 16) + 1
        struct.pack_into("<H", data, lui, high)
        struct.pack_into("<H", data, low, addr & 0xFFFF)


def patch_strings(data, docs, text, pool):
    """Move the strings to the pool. "!" replaces each original, so a reference nobody found shows up on screen."""
    for doc in docs:
        for e in doc["entries"]:
            raw = text.bytes(e)
            if raw is None:
                continue
            repoint(data, e, pool.add(raw))
            old, off = text.codec.encode(e["jp"]), int(e["off"], 16)
            if data[off:off + len(old)] == old:  # asm/mg2.asm has replaced some already
                data[off:off + len(old)] = b"!".ljust(len(old), b"\0")


def assemble(source, data, work, **tables):
    """data with asm/<source>.asm applied; tables are the files its .incbin lines name."""
    armips = ROOT / "tools" / "armips" / "armips.exe"
    if not armips.exists():
        armips = armips.with_suffix("")
    work.mkdir(parents=True, exist_ok=True)
    files = {"OUT": work / f"{source}_out.bin"}
    for name, content in {"IN": bytes(data), **tables}.items():
        files[name] = work / f"{source}_{name.lower()}.bin"
        files[name].write_bytes(content)
    cmd = [str(armips), str(ROOT / "asm" / f"{source}.asm"), "-erroronwarning"]
    for name, path in files.items():
        cmd += ["-strequ", name, path.resolve().as_posix()]
    r = subprocess.run(cmd, cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"armips failed:\n{r.stdout}{r.stderr}")
    return files["OUT"].read_bytes()


def preload_rows():
    """Every one-byte glyph as NUL-ended rows of 36 bytes, for a table the game passes through sprintf."""
    codes = [bytes([c]) for c in entext.CODES.values() if c < 0x80]
    rows, row = [], b""
    for code in codes:
        code = b"%%" if code == b"%" else code
        if len(row + code) > 35:
            rows, row = rows + [row], b""
        row += code
    return b"".join(r.ljust(36, b"\0") for r in rows + [row])


def write(path, data):
    """Replace a staged file: unlink first, the stage is hardlinked to the clean dump."""
    path.unlink()
    path.write_bytes(data)


def patch_tree(tree, work, override=None):
    tree = Path(tree)
    text = Text(override)
    by_source = {}
    for doc in load_docs():
        by_source.setdefault(doc["source"], []).append(doc)

    exe_path = tree / EXE
    glyphs, codes = font_and_codes(exe_path.read_bytes(), far.read(tree / "GRAPH.FAR")[5])
    pool = Pool(glyphs)
    work = Path(work)
    exe = bytearray(assemble("text", exe_path.read_bytes(), work, WIDTHS=entext.width_table(), CODES=codes))
    patch_strings(exe, by_source["SLPS_018.25"], text, pool)
    write(exe_path, bytes(exe))

    mg_path = tree / "MG.FAR"
    menus = [bytearray(x) for x in far.read(mg_path)]
    menus[1] = bytearray(assemble("mg1", menus[1], work))
    menus[2] = bytearray(assemble("mg2", menus[2], work, ROWS=preload_rows()))
    menus[3] = bytearray(assemble("mg3", menus[3], work, PIXELS=entext.width_table()))
    for doc in by_source["MG.FAR"]:
        patch_strings(menus[doc["entry"]], [doc], text, pool)
    write(mg_path, far.rebuild(mg_path.read_bytes(), {i: bytes(x) for i, x in enumerate(menus)}))

    patch_scenario(tree, by_source["SCENARIO.FAR"], text)
    patch_graph(tree, by_source["GRAPH.FAR"], text, bytes(pool.data))
    return {"strings": text.changed, "pool": len(pool.data)}

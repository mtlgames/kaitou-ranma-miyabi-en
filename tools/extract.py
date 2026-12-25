"""Extract all translatable text and build tbl/jp.tbl for Kaitou Ranma Miyabi (PS1).

    python -X utf8 tools/extract.py dump [--force]   # write tbl/jp.tbl and script/**/*.json
    python -X utf8 tools/extract.py verify             # roundtrip + pointer + coverage verification

Sources extracted from work/disc/tree/:
  - SCENARIO.FAR (317 scripts, opcode 0xFF messages) -> script/scenario/scn_NNN.json
  - GRAPH.FAR entries 25-35 (2-level offset tables)  -> script/graph/graph_NNN.json
  - MG.FAR entries 0-3 (overlay at 0x80120000)       -> script/mg/mg_NNN.json
  - SLPS_018.25 (11 string pools, RAM 0x80010000)    -> script/exe/exe.json

Never overwrites existing non-empty English translations unless --force is passed.
"""
import argparse
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))

import far  # noqa: E402
import tbl  # noqa: E402

TREE = ROOT / "work" / "disc" / "tree"
TBL_PATH = ROOT / "tbl" / "jp.tbl"
SCRIPT_DIR = ROOT / "script"

EXE_BASE = 0x8000F800  # file offset 0x800 loads at RAM 0x80010000
MG_BASE = 0x80120000

SPEAKER_RE = re.compile(r"^#\d＜([^＞]+)＞")
JP_CHAR_RE = re.compile(r"[\u3041-\u309f\u30a1-\u30fa\u4e00-\u9fff]")
KANA_RE = re.compile(r"[\u3041-\u309f\u30a1-\u30fa]")
BAD_CHAR_RE = re.compile(r"[\x00-\x1f\x7f\uff61-\uff9f\ue000-\uf8ff]")

# Verified contiguous string pools in SLPS_018.25: (ram_start, ram_end, pool_name, box_type)
EXE_POOLS = [
    (0x800123E4, 0x80012401, "version", "save_header"),
    (0x800124DC, 0x80012944, "memcard", "memcard"),
    (0x80012944, 0x80012959, "preload_main", "preload"),
    (0x80012BF4, 0x80013069, "dojo_ui", "dojo_dialogue"),
    (0x80013910, 0x8001395B, "preload_battle", "preload"),
    (0x80013974, 0x800139A1, "battle_moves", "battle_label"),
    (0x80013CDC, 0x800145DE, "items_events", "ui_label"),
    (0x8009BF6C, 0x8009BF89, "nav_labels", "ui_label"),
    (0x8009BFC4, 0x8009BFDC, "dojo_labels", "ui_label"),
    (0x8009C120, 0x8009C155, "battle_labels", "battle_label"),
    (0x8009C1C8, 0x8009C1ED, "actors", "ui_label"),
    (0x8009C20C, 0x8009C413, "places_items", "ui_label"),
]

# Preload charset strings (rebuilt from English text in engine phase, not dialogue)
EXE_PRELOAD_ADDRS = {0x80012944, 0x80013910}

# Verified text ranges in MG.FAR overlays (load base 0x80120000): (entry, lo, hi, box)
MG_RANGES = [
    (0, 0x0004, 0x01D7, "mg_menu"),
    (1, 0x002C, 0x014F, "mg_help"),
    (2, 0x01A4, 0x0313, "mg_help"),
    (3, 0x11F0, 0x1965, "album_title"),
]
MG_PRELOAD_OFFS = {(0, 0x010C), (0, 0x0170)}


def _dest_reg(insn):
    """Return the GPR modified by a MIPS R3000 instruction, or None."""
    op = insn >> 26
    if op == 0x00:  # SPECIAL
        fn = insn & 0x3F
        if fn in (0x08, 0x0C, 0x0D, 0x18, 0x19, 0x1A, 0x1B, 0x11, 0x13):
            return None
        return (insn >> 11) & 0x1F  # rd
    if op in (0x08, 0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F,
              0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26):
        return (insn >> 16) & 0x1F  # rt
    if op == 0x03:  # jal
        return 31
    return None


def find_mips_refs(data, base, ram_lo, ram_hi, start_off=0):
    """Find lui+addiu / lui+ori address references in MIPS code.
    Returns {ram_addr: [[lui_off, lo_off, 'addiu'|'ori'], ...]} with file offsets relative to data start.
    Respects MIPS delay slots: caller-saved regs are cleared after a jal's delay slot instruction.
    """
    refs = {}
    last_lui = {}
    pending_clear = None  # None, "all", or "caller"
    for off in range(start_off, len(data) - 3, 4):
        insn = struct.unpack_from("<I", data, off)[0]
        op = insn >> 26
        rs = (insn >> 21) & 0x1F
        rt = (insn >> 16) & 0x1F
        imm = insn & 0xFFFF
        if op == 0x0F and rs == 0:  # lui rt, imm
            last_lui[rt] = (off, imm)
        elif op in (0x09, 0x0D) and rs in last_lui:
            lui_off, hi = last_lui[rs]
            if off - lui_off <= 64:
                if op == 0x09:  # addiu
                    simm = imm - 0x10000 if imm >= 0x8000 else imm
                    addr = ((hi << 16) + simm) & 0xFFFFFFFF
                    kind = "addiu"
                else:  # ori
                    addr = ((hi << 16) | imm) & 0xFFFFFFFF
                    kind = "ori"
                if ram_lo <= addr < ram_hi:
                    refs.setdefault(addr, []).append([lui_off, off, kind])
        # Apply clobbers queued by the previous instruction's branch/call delay slot
        if pending_clear == "all":
            last_lui.clear()
            pending_clear = None
        elif pending_clear == "caller":
            for r in (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 24, 25):
                last_lui.pop(r, None)
            pending_clear = None
        # Track register clobbering for normal instructions (skip lui, already updated above)
        if not (op == 0x0F and rs == 0):
            dest = _dest_reg(insn)
            if dest is not None and dest in last_lui:
                del last_lui[dest]
        if op == 0x00 and (insn & 0x3F) in (0x08, 0x09):  # jr / jalr
            pending_clear = "all"
        elif op == 0x03:  # jal
            pending_clear = "caller"
    return refs


def decode_mips_ref(data, lui_off, lo_off, kind):
    lui_insn = struct.unpack_from("<I", data, lui_off)[0]
    lo_insn = struct.unpack_from("<I", data, lo_off)[0]
    assert (lui_insn >> 26) == 0x0F, f"not lui at {lui_off:#x}: {lui_insn:#x}"
    hi = lui_insn & 0xFFFF
    imm = lo_insn & 0xFFFF
    if kind == "addiu":
        assert (lo_insn >> 26) == 0x09, f"not addiu at {lo_off:#x}: {lo_insn:#x}"
        simm = imm - 0x10000 if imm >= 0x8000 else imm
        return ((hi << 16) + simm) & 0xFFFFFFFF
    if kind == "ori":
        assert (lo_insn >> 26) == 0x0D, f"not ori at {lo_off:#x}: {lo_insn:#x}"
        return ((hi << 16) | imm) & 0xFFFFFFFF
    raise ValueError(f"unknown ref kind {kind!r}")


def find_u32_ptrs(data, base, ram_lo, ram_hi, start_off=0):
    """Return {ram_addr: [file_off, ...]} for aligned u32 pointers in [ram_lo, ram_hi)."""
    out = {}
    for off in range(start_off, len(data) - 3, 4):
        val = struct.unpack_from("<I", data, off)[0]
        if ram_lo <= val < ram_hi:
            out.setdefault(val, []).append(off)
    return out


# Message windows that opcode 0x14 opens: (x, y, w, h, framed) -> box name (docs/re/engine.md)
WINDOWS = {
    (8, 140, 312, 76, 1): "frame",
    (16, 152, 288, 76, 0): "low",
    (8, 136, 296, 96, 1): "tall",
    (8, 136, 296, 96, 0): "tall_plain",
    (72, 152, 240, 72, 0): "right",
    (72, 164, 240, 64, 0): "right_low",
    (28, 16, 256, 204, 0): "scene_menu",
}


def message_boxes(data):
    """{message offset: box}: the window last opened before it ("start" = the one the previous script left open);
    "choice_..." when the player picks one of its lines (opcode 0x16 follows)."""
    out, window, pos = {}, "start", 0
    while pos < len(data):
        op, length = data[pos], data[pos + 1]
        if op == 0x14 and length == 12:
            x, y, w, h = struct.unpack_from("<4h", data, pos + 2)
            if w > 0 or h > 0:
                window = WINDOWS[x, y, w, h, data[pos + 11]]
        if op == 0xFF:
            after = pos + length
            choice = after < len(data) and data[after] == 0x16
            out[pos] = f"{'choice' if choice else 'dlg'}_{window}"
        pos += length
    return out


def collect_raw_strings(tree=TREE):
    """Read all original raw byte strings from all 4 sources."""
    # 1. SCENARIO.FAR
    scenarios = []
    for si, data in enumerate(far.read(tree / "SCENARIO.FAR")):
        pos = 0
        msgs = []
        empty_ff = 0
        while pos < len(data):
            op, length = data[pos], data[pos + 1]
            assert length >= 2 and pos + length <= len(data), f"scn:{si} bad length at {pos:#x}"
            if op == 0xFF:
                raw_body = data[pos + 2:pos + length]
                stripped = raw_body.rstrip(b"\0")
                if not stripped:
                    empty_ff += 1
                else:
                    assert b"\0" not in stripped, f"scn:{si}@{pos:#x} internal NUL"
                    msgs.append((pos, length, stripped, len(raw_body) - len(stripped)))
            pos += length
        assert pos == len(data), f"scn:{si} trailing bytes"
        scenarios.append((si, len(data), empty_ff, msgs))

    # 2. GRAPH.FAR 25-35
    graphs = []
    g_ents = far.read(tree / "GRAPH.FAR")
    for gi in range(25, 36):
        data = g_ents[gi]
        first_nz = next(v for i in range(0, len(data), 4) if (v := struct.unpack_from("<I", data, i)[0]) != 0)
        top_count = first_nz // 4
        top_offsets = list(struct.unpack_from(f"<{top_count}I", data, 0))
        first_sub = next(x for x in top_offsets if x != 0)
        text_start = struct.unpack_from("<I", data, first_sub)[0]
        sub_count = (text_start - first_nz) // 4
        sub_vals = list(struct.unpack_from(f"<{sub_count}I", data, first_nz))
        ptrs_by_off = {}
        for k, target in enumerate(sub_vals):
            ptrs_by_off.setdefault(target, []).append(first_nz + k * 4)
        pos = text_start
        strs = []
        while pos < len(data):
            nul = data.index(b"\0", pos)
            raw = data[pos:nul]
            z = 1
            while nul + z < len(data) and data[nul + z] == 0:
                z += 1
            strs.append((pos, raw, z, ptrs_by_off.get(pos, [])))
            pos = nul + z
        assert set(sub_vals) == {s[0] for s in strs}, f"graph:{gi} pointer/string mismatch"
        graphs.append((gi, len(data), top_offsets, first_nz, text_start, sub_vals, strs))

    # 3. MG.FAR 0-3
    mgs = []
    mg_ents = far.read(tree / "MG.FAR")
    for mi, lo, hi, box in MG_RANGES:
        data = mg_ents[mi]
        u32s = find_u32_ptrs(data, MG_BASE, MG_BASE + lo, MG_BASE + hi)
        crefs = find_mips_refs(data, MG_BASE, MG_BASE + lo, MG_BASE + hi)
        pos = lo
        strs = []
        while pos < hi:
            if data[pos] == 0:
                pos += 1
                continue
            nul = data.index(b"\0", pos)
            if nul > hi:
                break
            raw = data[pos:nul]
            # Skip non-text bytes embedded between MG[0] strings (sprite/UI structs)
            if any(b < 0x20 for b in raw):
                pos = nul + 1
                continue
            try:
                raw.decode("cp932")
            except UnicodeDecodeError:
                pos = nul + 1
                continue
            ram = MG_BASE + pos
            ur = u32s.get(ram, [])
            cr = crefs.get(ram, [])
            if not ur and not cr:
                pos = nul + 1
                continue
            # Slot capacity includes trailing NUL padding up to next byte that isn't NUL
            z = 1
            while nul + z < hi and data[nul + z] == 0:
                z += 1
            strs.append((pos, ram, raw, z, ur, cr, box))
            pos = nul + 1
        mgs.append((mi, len(data), lo, hi, strs))

    # 4. SLPS_018.25
    exe = (tree / "SLPS_018.25").read_bytes()
    u32s = find_u32_ptrs(exe, EXE_BASE, 0x80010000, 0x8009D000, start_off=0x800)
    crefs = find_mips_refs(exe, EXE_BASE, 0x80010000, 0x8009D000, start_off=0x800)
    exe_strs = []
    for a0, a1, pool, box in EXE_POOLS:
        pos = a0 - EXE_BASE
        end = a1 - EXE_BASE
        while pos < end:
            if exe[pos] == 0:
                pos += 1
                continue
            nul = exe.index(b"\0", pos)
            raw = exe[pos:nul]
            ram = pos + EXE_BASE
            z = 1
            while nul + z < end and exe[nul + z] == 0:
                z += 1
            exe_strs.append((pos, ram, raw, z, u32s.get(ram, []), crefs.get(ram, []), pool, box))
            pos = nul + 1

    return scenarios, graphs, mgs, exe_strs


def build_table(scenarios, graphs, mgs, exe_strs):
    """Build deterministic Shift-JIS Table covering printable ASCII + every byte/pair in all sources."""
    tokens = {}
    # Printable ASCII 0x20..0x7E
    for b in range(0x20, 0x7F):
        tokens[bytes([b])] = chr(b)

    def scan(raw):
        i = 0
        while i < len(raw):
            b = raw[i]
            if 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC:
                pair = raw[i:i + 2]
                tokens[pair] = pair.decode("cp932")
                i += 2
            else:
                single = raw[i:i + 1]
                tokens[single] = single.decode("cp932")
                i += 1

    for _, _, _, msgs in scenarios:
        for _, _, raw, _ in msgs:
            scan(raw)
    for _, _, _, _, _, _, strs in graphs:
        for _, raw, _, _ in strs:
            scan(raw)
    for _, _, _, _, strs in mgs:
        for _, _, raw, _, _, _, _ in strs:
            scan(raw)
    for _, _, raw, _, _, _, _, _ in exe_strs:
        scan(raw)

    # Check zero duplicate Unicode mappings
    seen = {}
    for code, ch in tokens.items():
        if ch in seen:
            raise ValueError(f"duplicate tbl mapping for {ch!r}: {seen[ch].hex()} and {code.hex()}")
        seen[ch] = code

    lines = [
        "# Shift-JIS (cp932) table for Kaitou Ranma Miyabi (PS1).",
        "# Generated by tools/extract.py covering printable ASCII and all characters used in the game.",
        "# Literal control codes (/N, /P, #0..#7, &nnn, <1, <2) are ASCII in Shift-JIS.",
        "",
    ]
    for code in sorted(tokens, key=lambda c: (len(c), c)):
        val = r"\s" if tokens[code] == " " else tokens[code]
        lines.append(f"{code.hex().upper()}={val}")
    return lines, tbl.Table(lines)


def _speaker_of(text):
    m = SPEAKER_RE.match(text)
    return m.group(1) if m else ""


def _write_json(path, obj, force):
    if path.exists() and not force:
        old = json.loads(path.read_text(encoding="utf-8"))
        if any(e.get("en") for e in old.get("entries", [])):
            raise SystemExit(f"refusing to overwrite existing translations in {path} (pass --force)")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def dump(force=False, tree=TREE):
    scenarios, graphs, mgs, exe_strs = collect_raw_strings(tree)
    tbl_lines, codec = build_table(scenarios, graphs, mgs, exe_strs)

    TBL_PATH.parent.mkdir(parents=True, exist_ok=True)
    TBL_PATH.write_text("\n".join(tbl_lines) + "\n", encoding="utf-8", newline="\n")

    # 1. SCENARIO.FAR
    scripts = far.read(tree / "SCENARIO.FAR")
    for si, size, empty_ff, msgs in scenarios:
        entries, boxes = [], message_boxes(scripts[si])
        for k, (off, length, raw, pad) in enumerate(msgs):
            jp, used = codec.decode(raw, length=len(raw))
            assert used == len(raw) and codec.encode(jp) == raw
            e = {
                "id": f"scn:{si:03d}:{k:03d}",
                "off": f"{off:#x}",
                "max": 252,
                "speaker": _speaker_of(jp),
                "box": boxes[off],
                "jp": jp,
                "en": "",
                "status": "todo",
                "notes": "",
            }
            if len(raw) + pad != length - 2:
                raise AssertionError(f"scn:{si}@{off:#x} padding mismatch")
            entries.append(e)
        doc = {
            "source": "SCENARIO.FAR",
            "entry": si,
            "size": size,
            "empty_ff": empty_ff,
            "entries": entries,
        }
        _write_json(SCRIPT_DIR / "scenario" / f"scn_{si:03d}.json", doc, force)

    # 2. GRAPH.FAR 25-35
    for gi, size, top_offsets, first_nz, text_start, sub_vals, strs in graphs:
        entries = []
        for k, (off, raw, pad, ptrs) in enumerate(strs):
            jp, used = codec.decode(raw, length=len(raw))
            assert used == len(raw) and codec.encode(jp) == raw
            speaker = _speaker_of(jp)
            e = {
                "id": f"graph:{gi:03d}:{k:03d}",
                "off": f"{off:#x}",
                "ptrs": [f"{p:#x}" for p in ptrs],
                "speaker": speaker,
                "box": "dojo_dialogue" if speaker or jp.endswith("/P") else "dojo_line",
                "jp": jp,
                "en": "",
                "status": "todo",
                "notes": "",
            }
            if pad != 1:
                e["pad"] = pad
            entries.append(e)
        doc = {
            "source": "GRAPH.FAR",
            "entry": gi,
            "size": size,
            "top_offsets": [f"{o:#x}" for o in top_offsets],
            "sub_table_start": f"{first_nz:#x}",
            "text_start": f"{text_start:#x}",
            "sub_count": len(sub_vals),
            "entries": entries,
        }
        _write_json(SCRIPT_DIR / "graph" / f"graph_{gi:03d}.json", doc, force)

    # 3. MG.FAR 0-3
    for mi, size, lo, hi, strs in mgs:
        entries = []
        for k, (off, ram, raw, pad, ur, cr, box) in enumerate(strs):
            jp, used = codec.decode(raw, length=len(raw))
            assert used == len(raw) and codec.encode(jp) == raw
            is_preload = (mi, off) in MG_PRELOAD_OFFS
            e = {
                "id": f"mg:{mi:03d}:{off:04x}",
                "off": f"{off:#x}",
                "ram": f"{ram:#x}",
                "u32_ptrs": [f"{p:#x}" for p in ur],
                "code_refs": [[f"{a:#x}", f"{b:#x}", kind] for a, b, kind in cr],
                "max": len(raw) + pad - 1,
                "box": "preload" if is_preload else box,
                "jp": jp,
                "en": "",
                "status": "data" if is_preload else "todo",
                "notes": "glyph preload charset; rebuild from English text" if is_preload else "",
            }
            entries.append(e)
        doc = {
            "source": "MG.FAR",
            "entry": mi,
            "base": f"{MG_BASE:#x}",
            "size": size,
            "text_range": [f"{lo:#x}", f"{hi:#x}"],
            "entries": entries,
        }
        _write_json(SCRIPT_DIR / "mg" / f"mg_{mi:03d}.json", doc, force)

    # 4. SLPS_018.25
    entries = []
    for off, ram, raw, pad, ur, cr, pool, box in exe_strs:
        jp, used = codec.decode(raw, length=len(raw))
        assert used == len(raw) and codec.encode(jp) == raw
        is_preload = ram in EXE_PRELOAD_ADDRS
        note = ""
        if is_preload:
            note = "glyph preload charset; rebuild from English text"
        elif ram == 0x800123E4:
            note = "save/version header string - verify before editing"
        e = {
            "id": f"exe:{ram:08X}",
            "off": f"{off:#x}",
            "ram": f"{ram:#x}",
            "pool": pool,
            "u32_ptrs": [f"{p:#x}" for p in ur],
            "code_refs": [[f"{a:#x}", f"{b:#x}", kind] for a, b, kind in cr],
            "max": len(raw) + pad - 1,
            "box": box,
            "jp": jp,
            "en": "",
            "status": "data" if is_preload else "todo",
            "notes": note,
        }
        entries.append(e)
    doc = {
        "source": "SLPS_018.25",
        "base": f"{EXE_BASE:#x}",
        "pools": [[f"{a:#x}", f"{b:#x}", name] for a, b, name, _ in EXE_POOLS],
        "entries": entries,
    }
    _write_json(SCRIPT_DIR / "exe" / "exe.json", doc, force)

    print(
        f"extracted: {len(tbl_lines) - 4} tbl entries, "
        f"{sum(len(s[3]) for s in scenarios)} scenario, "
        f"{sum(len(g[6]) for g in graphs)} graph, "
        f"{sum(len(m[4]) for m in mgs)} mg, "
        f"{len(exe_strs)} exe"
    )


def _rebuild_graph_entry(doc, codec):
    top_offsets = [int(o, 16) for o in doc["top_offsets"]]
    sub_start = int(doc["sub_table_start"], 16)
    text_start = int(doc["text_start"], 16)
    sub_count = doc["sub_count"]
    out = bytearray(text_start)
    for i, o in enumerate(top_offsets):
        struct.pack_into("<I", out, i * 4, o)
    for e in doc["entries"]:
        assert int(e["off"], 16) == len(out), f"{e['id']}: offset mismatch {len(out):#x} vs {e['off']}"
        raw = codec.encode(e["jp"])
        pad = e.get("pad", 1)
        str_off = len(out)
        out += raw + b"\0" * pad
        for ps in e["ptrs"]:
            poff = int(ps, 16)
            assert sub_start <= poff < sub_start + sub_count * 4, f"{e['id']}: bad ptr slot {ps}"
            struct.pack_into("<I", out, poff, str_off)
    return bytes(out)


def verify(tree=TREE):
    """Verify 100% roundtrip, pointer integrity, and text-range coverage against original disc."""
    codec = tbl.Table.load(TBL_PATH)

    # 1. SCENARIO.FAR: byte-exact roundtrip of all 317 scripts (every 0xFF message + instruction stream)
    scn_orig = far.read(tree / "SCENARIO.FAR")
    scn_files = sorted((SCRIPT_DIR / "scenario").glob("scn_*.json"))
    assert len(scn_files) == len(scn_orig), f"scenario file count {len(scn_files)} != {len(scn_orig)}"
    scn_msgs = 0
    scn_empty = 0
    scn_bytes = 0
    for path, orig in zip(scn_files, scn_orig):
        doc = json.loads(path.read_text(encoding="utf-8"))
        si = doc["entry"]
        assert len(orig) == doc["size"], f"scn:{si} size mismatch"
        rebuilt = bytearray(orig)
        by_off = {int(e["off"], 16): e for e in doc["entries"]}
        pos = 0
        seen_offs = set()
        empty_ff = 0
        while pos < len(orig):
            op, length = orig[pos], orig[pos + 1]
            if op == 0xFF:
                raw_body = orig[pos + 2:pos + length]
                if not raw_body.rstrip(b"\0"):
                    empty_ff += 1
                else:
                    assert pos in by_off, f"scn:{si} missing msg at {pos:#x}"
                    seen_offs.add(pos)
                    enc = codec.encode(by_off[pos]["jp"]) + b"\0"
                    if len(enc) % 2:
                        enc += b"\0"
                    assert len(enc) + 2 == length, f"scn:{si}@{pos:#x} length {len(enc) + 2} != {length}"
                    assert enc == raw_body, f"scn:{si}@{pos:#x} bytes mismatch"
                    rebuilt[pos + 2:pos + length] = enc
                    scn_msgs += 1
            pos += length
        assert seen_offs == set(by_off), f"scn:{si} extra extracted msgs"
        assert empty_ff == doc["empty_ff"], f"scn:{si} empty_ff mismatch"
        assert bytes(rebuilt) == orig, f"scn:{si} rebuilt bytes mismatch"
        scn_empty += empty_ff
        scn_bytes += len(orig)

    # 2. GRAPH.FAR 25-35: byte-exact rebuild of every entry
    g_orig = far.read(tree / "GRAPH.FAR")
    g_files = sorted((SCRIPT_DIR / "graph").glob("graph_*.json"))
    assert len(g_files) == 11, f"graph file count {len(g_files)} != 11"
    g_count = 0
    for path in g_files:
        doc = json.loads(path.read_text(encoding="utf-8"))
        gi = doc["entry"]
        rebuilt = _rebuild_graph_entry(doc, codec)
        assert rebuilt == g_orig[gi], f"graph:{gi} rebuild mismatch (got {len(rebuilt)}B vs {len(g_orig[gi])}B)"
        g_count += len(doc["entries"])

    # 3. MG.FAR 0-3: byte-exact encode + pointer verification + unmasked gap check
    mg_orig = far.read(tree / "MG.FAR")
    mg_count = 0
    for mi, lo, hi, _ in MG_RANGES:
        doc = json.loads((SCRIPT_DIR / "mg" / f"mg_{mi:03d}.json").read_text(encoding="utf-8"))
        orig = mg_orig[mi]
        assert len(orig) == doc["size"], f"mg:{mi} size mismatch"
        covered = set()
        for e in doc["entries"]:
            off = int(e["off"], 16)
            ram = int(e["ram"], 16)
            assert ram == MG_BASE + off, f"{e['id']} ram mismatch"
            raw = codec.encode(e["jp"])
            assert orig[off:off + len(raw) + 1] == raw + b"\0", f"{e['id']} byte mismatch"
            assert e["u32_ptrs"] or e["code_refs"], f"{e['id']} has no references"
            for ps in e["u32_ptrs"]:
                assert struct.unpack_from("<I", orig, int(ps, 16))[0] == ram, f"{e['id']} bad u32 ptr {ps}"
            for lui_s, lo_s, kind in e["code_refs"]:
                assert decode_mips_ref(orig, int(lui_s, 16), int(lo_s, 16), kind) == ram, (
                    f"{e['id']} bad code ref {lui_s}/{lo_s}"
                )
            covered.update(range(off, off + len(raw) + 1))
            mg_count += 1
        # Unmasked scan outside [lo, hi) for any real NUL-terminated kana string
        for addr, rlist in sorted(find_u32_ptrs(orig, MG_BASE, MG_BASE, MG_BASE + len(orig)).items()):
            off = addr - MG_BASE
            if off in covered:
                continue
            try:
                nul = orig.index(b"\0", off)
                if 4 <= nul - off <= 120:
                    s = orig[off:nul].decode("cp932")
                    if not BAD_CHAR_RE.search(s) and len(KANA_RE.findall(s)) >= 2:
                        raise AssertionError(f"uncovered MG[{mi}] u32 kana string at {off:#x}: {s!r}")
            except (ValueError, UnicodeDecodeError):
                pass

    # 4. SLPS_018.25: byte-exact encode + pointer verification + unmasked gap check
    exe = (tree / "SLPS_018.25").read_bytes()
    doc = json.loads((SCRIPT_DIR / "exe" / "exe.json").read_text(encoding="utf-8"))
    exe_covered = set()
    for e in doc["entries"]:
        off = int(e["off"], 16)
        ram = int(e["ram"], 16)
        assert ram == EXE_BASE + off, f"{e['id']} ram mismatch"
        raw = codec.encode(e["jp"])
        assert exe[off:off + len(raw) + 1] == raw + b"\0", f"{e['id']} byte mismatch"
        assert e["u32_ptrs"] or e["code_refs"], f"{e['id']} has no references"
        for ps in e["u32_ptrs"]:
            assert struct.unpack_from("<I", exe, int(ps, 16))[0] == ram, f"{e['id']} bad u32 ptr {ps}"
        for lui_s, lo_s, kind in e["code_refs"]:
            assert decode_mips_ref(exe, int(lui_s, 16), int(lo_s, 16), kind) == ram, (
                f"{e['id']} bad code ref {lui_s}/{lo_s}"
            )
        exe_covered.update(range(off, off + len(raw) + 1))

    # Every byte inside EXE_POOLS must be either covered string bytes or NUL padding
    for a0, a1, pool, _ in EXE_POOLS:
        for ram in range(a0, a1):
            off = ram - EXE_BASE
            if off not in exe_covered and exe[off] != 0:
                raise AssertionError(f"uncovered byte in EXE pool {pool} at {ram:#x}: {exe[off]:#x}")

    # Full unmasked scan of SLPS_018.25 for any uncovered u32-referenced JP strings
    for addr in sorted(find_u32_ptrs(exe, EXE_BASE, 0x80010000, 0x8009D000, start_off=0x800)):
        off = addr - EXE_BASE
        if off in exe_covered:
            continue
        try:
            nul = exe.index(b"\0", off)
            chunk = exe[off:nul]
            if 2 <= len(chunk) <= 200:
                s = chunk.decode("cp932")
                if JP_CHAR_RE.search(s) and not BAD_CHAR_RE.search(s):
                    raise AssertionError(f"uncovered EXE u32 JP string at {addr:#x}: {s!r}")
        except (ValueError, UnicodeDecodeError):
            pass

    # 5. MG2.FAR mid-zero handling regression check
    mg2_slots = far.slot_entries((tree / "MG2.FAR").read_bytes())
    assert len(mg2_slots) == 19 and mg2_slots[-1][0] == 29, f"MG2.FAR slots mismatch: {len(mg2_slots)}"

    summary = {
        "scenario_scripts": len(scn_files),
        "scenario_messages": scn_msgs,
        "scenario_empty_ff": scn_empty,
        "scenario_bytes": scn_bytes,
        "graph_entries": len(g_files),
        "graph_strings": g_count,
        "mg_strings": mg_count,
        "exe_strings": len(doc["entries"]),
        "mg2_nonzero_entries": len(mg2_slots),
    }
    print(f"extract verify ok: {summary}")
    return summary


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_dump = sub.add_parser("dump", help="write tbl/jp.tbl and script/**/*.json")
    p_dump.add_argument("--force", action="store_true", help="overwrite files containing English text")
    sub.add_parser("verify", help="verify roundtrip, pointers and coverage against original disc")
    args = ap.parse_args()
    if args.cmd == "dump":
        dump(force=args.force)
    else:
        verify()


if __name__ == "__main__":
    main()

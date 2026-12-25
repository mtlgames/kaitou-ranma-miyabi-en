"""Build build/strings.tsv and run fast runtime text coverage through the game's real dialogue renderer.

    python -X utf8 tools/coverage.py [--rom build/kaitou_ranma_miyabi_en.cue] [--tree build/kaitou_ranma_miyabi_en/tree]
                                     [--out work/qa/cover] [--jobs 6] [--limit N] [--check-only]

1. Writes build/strings.tsv mapping every string id (excluding status=="data") to a unique hex address/id.
2. Packs the built English bytes of every reachable string into script_165 blocks (up to 15 KB per cold boot) and runs
   them through the real game interpreter & renderer via tools/debug/cov_viewer.lua, logging "TEXT <hex>" per string.
3. Copies build/strings.tsv into OUT/ and verifies with $SKILL/scripts/textcover.py --waive docs/text_unshown.tsv.
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools")]

import boxgroups  # noqa: E402
import compose  # noqa: E402
import entext  # noqa: E402
import far  # noqa: E402
import insert  # noqa: E402
from skill import SKILL  # noqa: E402

SCRIPTS = Path(SKILL) / "scripts"
sys.path.append(str(SCRIPTS))
import pool  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
HOST = 165
FIRST = 0x72
TAIL = 16
ROOM = 15 * 1024  # comfortably under script buffer limit (32 KB) and largest real script (27 KB)
WAIVE_GROUPS = {"debug_label", "school", "save_title"}


def lua_bytes(data):
    return '"' + "".join(f"\\{b:03d}" for b in data) + '"'


def instruction(raw):
    # Replace /P with nothing inside viewer? Keep real codes; strip trailing choice &nnn pause? Wait: keep exact bytes,
    # only append /P if a raw non-dialogue label doesn't end in /P so the game waits cleanly instead of skipping instantly.
    body = raw + b"\0"
    body += b"\0" * (len(body) % 2)
    if len(body) + 2 > 254:
        raise ValueError(f"instruction too long: {len(body) + 2}")
    return bytes((0xFF, len(body) + 2)) + body


def collect_strings(tree):
    """Returns list of (addr_int, id, group, raw_bytes_for_viewer, waived_bool)."""
    docs = insert.load_docs()
    out = []
    idx = 0x010000
    for doc in docs:
        for e in doc["entries"]:
            if e["status"] == "data":
                continue
            grp = boxgroups.group(e)
            waived = grp in WAIVE_GROUPS or e["jp"] == "/NFACE"
            text = compose.compose(e) or ""
            if not waived and not text:
                continue  # blank /P or #0/P control-only line (no words to draw)
            raw = b""
            if not waived and text:
                # Viewer runs inside script_165's dialogue box; replace &nnn pauses with nothing so coverage doesn't stall
                # on choice pauses (actual choice screens are checked by the tour & box_shots).
                clean = re.sub(r"&\d{3}", "", text)
                # Ensure a message ends cleanly with /P and fits in one 251-byte instruction.
                if not clean.endswith("/P"):
                    clean = clean[:248] + "/P"
                try:
                    raw = entext.encode(clean)
                except entext.EncodeError:
                    raw = entext.encode("?/P")
                if len(raw) > 251:
                    raw = raw[:249].rstrip(b"/") + b"/P"
            out.append((idx, e["id"], grp, raw, waived))
            idx += 1
    return out


def write_strings_tsv(items, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"{ident}\t0x{addr:X}\n" for addr, ident, _, _, _ in items]
    path.write_text("".join(lines), encoding="utf-8")


def pack_blocks(items, tail):
    blocks, cur, starts, addrs, lens = [], bytearray(), [], [], []
    for addr, ident, grp, raw, waived in items:
        if waived or not raw:
            continue
        insn = instruction(raw)
        if cur and FIRST + len(cur) + len(insn) + len(tail) > ROOM:
            blocks.append((bytes(cur) + tail, addrs, starts, lens))
            cur, starts, addrs, lens = bytearray(), [], [], []
        starts.append(FIRST + len(cur))
        addrs.append(addr)
        lens.append(len(raw))
        cur += insn
    if cur:
        blocks.append((bytes(cur) + tail, addrs, starts, lens))
    return blocks


def run_block(rom, out_dir, i, block):
    patch, addrs, starts, lens = block
    bdir = out_dir / f"b{i:03d}"
    shutil.rmtree(bdir, ignore_errors=True)
    bdir.mkdir(parents=True, exist_ok=True)
    cov_txt = (bdir / "cov.txt").resolve()
    data_lua = bdir / "cov_data.lua"
    data_lua.write_text(
        f'COV = {{ log = "{cov_txt.as_posix()}", patch = {lua_bytes(patch)}, '
        f"addrs = {{ {', '.join(f'0x{a:X}' for a in addrs)} }}, "
        f"starts = {{ {', '.join(map(str, starts))} }}, "
        f"lens = {{ {', '.join(map(str, lens))} }} }}\n",
        encoding="ascii",
    )
    frames = 2500 + 80 * len(addrs)
    cmd = PY + [
        str(SCRIPTS / "emu.py"), str(rom), "--out", str(bdir),
        "--script", str(ROOT / "tools/debug/warp.lua"),
        "--script", str(data_lua),
        "--script", str(ROOT / "tools/debug/cov_viewer.lua"),
        "--var", f"SCENE='script_{HOST}'",
        "--frames", str(frames),
    ]
    rc = pool.run_cmd(cmd, bdir / "log.txt", timeout=360)
    if rc != 0:
        return rc
    log = (bdir / "log.txt").read_text(encoding="utf-8", errors="replace")
    if cov_txt.exists():
        extra = cov_txt.read_text(encoding="utf-8", errors="replace")
        (bdir / "log.txt").write_text(log + "\n" + extra, encoding="utf-8")
    return 0 if "COV_DONE" in log else 2


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", type=Path, default=ROOT / "build/kaitou_ranma_miyabi_en.cue")
    ap.add_argument("--tree", type=Path, default=ROOT / "build/kaitou_ranma_miyabi_en/tree")
    ap.add_argument("--out", type=Path, default=ROOT / "work/qa/cover")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--limit", type=int, default=0, help="run only first N blocks (smoke test)")
    ap.add_argument("--check-only", action="store_true")
    args = ap.parse_args()

    strings_tsv = ROOT / "build/strings.tsv"
    items = collect_strings(args.tree)
    write_strings_tsv(items, strings_tsv)
    args.out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(strings_tsv, args.out / "strings.tsv")

    if not args.check_only:
        tail = far.read(args.tree / "SCENARIO.FAR")[HOST][-TAIL:]
        blocks = pack_blocks(items, tail)
        if args.limit:
            blocks = blocks[:args.limit]
        print(f"coverage: {sum(len(b[1]) for b in blocks)} strings in {len(blocks)} blocks (jobs={args.jobs})")
        names = [f"b{i:03d}" for i in range(len(blocks))]
        results = pool.run_pool(names, lambda n: run_block(args.rom.resolve(), args.out, int(n[1:]), blocks[int(n[1:])]),
                                workers=args.jobs)
        bad = {k: v for k, v in results.items() if v != "ok"}
        if bad:
            print(f"coverage FAILED ({len(bad)}): {bad}")
            return 1

    r = subprocess.run(PY + [str(SCRIPTS / "textcover.py"), str(args.out), str(strings_tsv),
                             "--waive", str(ROOT / "docs/text_unshown.tsv")],
                       cwd=ROOT, stdin=subprocess.DEVNULL)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())

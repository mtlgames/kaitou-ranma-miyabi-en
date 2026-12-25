"""String viewer: show any string in the game's own dialogue box, from a cold boot, one shot per page.

    python -X utf8 tools/debug/view.py ID... [--tree work/disc/tree] [--rom DISC.cue] [--out work/qa/view]

IDs:
    scn:N         every message of script N (SCENARIO.FAR entry)
    scn:N:K       message K of script N (0-based, counting non-empty messages)
    raw:FILE@OFF  the NUL-terminated Shift-JIS string at byte OFF of a disc file (EXE, GRAPH.FAR, MG.FAR text)
--tree must be the unpacked tree of the disc given by --rom (for a build: work/build/tree).
Shots: OUT/<n>_<page>.png in the order of the ids; OUT/ids.txt maps n to id; OUT/sheet.png.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(ROOT / "tools"))

import far  # noqa: E402
from skill import SCRIPTS  # noqa: E402

HOST = 165  # the script whose scene hosts the messages
FIRST = 0x72  # offset of its first message
TAIL = 16  # its closing instructions (the last bytes, wherever a build's text length puts them), kept after ours
ROOM = 16 * 1024  # keep the buffer well inside what the largest real script uses (27 KB)


def messages(script):
    out, p = [], 0
    while p < len(script):
        op, length = script[p], script[p + 1]
        if op == 0xFF and script[p + 2:p + length].rstrip(b"\0"):
            out.append(script[p + 2:p + length].rstrip(b"\0"))
        p += length
    return out


def resolve(ids, tree):
    scripts = far.read(tree / "SCENARIO.FAR")
    out = []
    for ident in ids:
        kind, _, rest = ident.partition(":")
        if kind == "scn":
            n, _, k = rest.partition(":")
            found = messages(scripts[int(n)])
            picks = [int(k)] if k else range(len(found))
            out += [(f"scn:{n}:{i}", found[i]) for i in picks]
        elif kind == "raw":
            name, off = rest.rsplit("@", 1)
            data = (tree / name).read_bytes()
            start = int(off, 0)
            out.append((ident, data[start:data.index(b"\0", start)]))
        else:
            sys.exit(f"unknown id {ident!r}")
    return out


def instruction(text):
    body = text + b"\0"
    body += b"\0" * (len(body) % 2)
    if len(body) + 2 > 254:
        sys.exit(f"text longer than one instruction holds: {text.decode('cp932', 'replace')[:40]}...")
    return bytes((0xFF, len(body) + 2)) + body


def lua_bytes(data):
    return '"' + "".join(f"\\{b:03d}" for b in data) + '"'


def view_data(strings, tree):
    tail = far.read(tree / "SCENARIO.FAR")[HOST][-TAIL:]
    patch, starts = b"", []
    for _, text in strings:
        starts.append(FIRST + len(patch))
        patch += instruction(text)
    patch += tail
    if FIRST + len(patch) > ROOM:
        sys.exit(f"{len(strings)} strings need {len(patch)} bytes, over {ROOM}: split the run")
    ids = ", ".join(f'"{i}"' for i, _ in strings)
    return f"VIEW = {{ patch = {lua_bytes(patch)}, ids = {{ {ids} }}, starts = {{ {', '.join(map(str, starts))} }} }}\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--tree", default="work/disc/tree")
    ap.add_argument("--rom", default="rom/Kaitou Ranma Miyabi (Japan).cue")
    ap.add_argument("--out", default="work/qa/view")
    a = ap.parse_args()
    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    strings = resolve(a.ids, ROOT / a.tree)
    data = out / "view_data.lua"
    data.write_text(view_data(strings, ROOT / a.tree), encoding="ascii")
    (out / "ids.txt").write_text("".join(f"{n:04d}\t{i}\n" for n, (i, _) in enumerate(strings, 1)), encoding="utf-8")
    frames = 3000 + 800 * len(strings)
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(ROOT / a.rom), "--out", str(out),
                        "--script", str(ROOT / "tools/debug/warp.lua"), "--script", str(data),
                        "--script", str(ROOT / "tools/debug/viewer.lua"), "--var", "SCENE='script_%d'" % HOST,
                        "--frames", str(frames), "--sheet"], cwd=ROOT, stdin=subprocess.DEVNULL)
    shown = sum(1 for line in (out / "log.txt").read_text(encoding="utf-8").splitlines() if line.startswith("SHOWN"))
    print(f"shown {shown}/{len(strings)} strings -> {out}")
    return r.returncode or (0 if shown == len(strings) else 1)


if __name__ == "__main__":
    sys.exit(main())

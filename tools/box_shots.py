"""Prove every text box on the marker build: from a cold boot, reach each box and find its marker text in the frame.

    python -X utf8 tools/box_shots.py [--rom build/marker.cue] [--jobs 8] [--scan] [GROUP ...]

tools/debug/box_shots.tsv names a scene, a string and a frame for each box (docs/boxes.tsv). Only frames near that one
are shot; --scan shoots every 20th frame of the whole run instead (slow), to find a new row's frame. All lines of the string must be on
the screen, pixel for pixel as the font draws them, inside the 320 pixels. The frame is kept as
work/qa/shots/box_<group>.png. The ticker scrolls through a 160 px window, so its id and the next few letters will do.
Exit 1 if a box was not proved.
"""
import argparse
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "debug")]

import entext  # noqa: E402
import far  # noqa: E402
import findtext  # noqa: E402
import insert  # noqa: E402
import marker  # noqa: E402
import shot  # noqa: E402

SHOTS = ROOT / "work" / "qa" / "shots"
FRAMES = ROOT / "work" / "qa" / "box"


def wanted(group, entry):
    """Alternatives, each a list of strings that must all be in one frame."""
    lines = [re.sub(entext.CONTROL, "", x) for x in entext.lines(marker.marker(entry))]
    lines = [x.strip() for x in lines if x.strip()]
    if group == "ticker":
        text = lines[0].replace("%s", "")
        return [[text[:k]] for k in range(20, text.index("]") + 3, -1)]
    return [lines]


def search(row, entries, frames):
    group, spec, ident, _ = row
    # the last match: windows slide in with their text
    for path in sorted((frames / spec.split(":")[0]).glob("f0*.png"), reverse=True):
        frame = findtext.load(path)
        for strings in wanted(group, entries[ident]):
            hits = []
            for s in strings:
                at = findtext.find(frame, s)
                if not at:
                    break
                hits.append((at[0], entext.width(s)))
            else:
                left, right = min(x for (x, _), _ in hits), max(x + w for (x, _), w in hits)
                return path, left, right, hits[0][0][1] + entext.TOP
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("groups", nargs="*")
    ap.add_argument("--rom", default="build/marker.cue")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--interpreter", action="store_true", help="slow CPU core with exact load delays; keeps no shots")
    a = ap.parse_args()
    table = (ROOT / "tools/debug/box_shots.tsv").read_text(encoding="utf-8").splitlines()
    rows = [tuple(x.split("\t")) for x in table if x and x[0] != "#"]
    rows = [r for r in rows if not a.groups or r[0] in a.groups]
    entries = {e["id"]: e for doc in insert.load_docs() for e in doc["entries"]}
    SHOTS.mkdir(parents=True, exist_ok=True)

    pool_size = len(far.read(ROOT / Path(a.rom).with_suffix("") / "tree" / "GRAPH.FAR")[5])
    frames = FRAMES.with_name("box_interpreter") if a.interpreter else FRAMES
    how = SimpleNamespace(rom=a.rom, out=frames.relative_to(ROOT).as_posix(), every=20,
                          extra=["--script", str(ROOT / "tools/debug/guard.lua"), "--var", f"POOL_SIZE={pool_size}"]
                          + ["--debugger"] * a.interpreter)

    def run(spec):
        near = {int(r[3]) + d for r in rows if r[1] == spec for d in range(-40, 41, 10)}
        return shot.run(spec, how, None if a.scan else sorted(near))

    bad = 0
    with ThreadPoolExecutor(a.jobs) as pool:
        for scene, code, tail in pool.map(run, sorted({r[1] for r in rows})):
            log = frames / scene.split(":")[0] / "log.txt"
            log = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
            if code or "POOL_OK" not in log or "POOL_CHANGED" in log:
                bad += 1
                print(f"{scene}: emulator exit {code} {tail}", *[x for x in log.splitlines() if "POOL" in x])
        for row, hit in zip(rows, pool.map(lambda r: search(r, entries, frames), rows)):
            if not hit:
                bad += 1
                print(f"{row[0]}: {row[2]} not found in {row[1]}")
                continue
            path, left, right, top = hit
            if not a.interpreter:
                shutil.copyfile(path, SHOTS / f"box_{row[0]}.png")
            print(f"{row[0]}: x {left}-{right}, y {top}, {row[2]} in {row[1].split(':')[0]}/{path.name}")
    print(f"{len(rows)} boxes, {bad} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

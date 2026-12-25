"""Find the proof byte of each non-script scene: one RAM byte that is steady in that scene, the same on every given
build, and different in every other scene. Prints the FLAGS lines for scene_table.py; "keep" = the present one is fine.

    python -X utf8 tools/debug/flags.py [--rom CUE ...] [--jobs 6] [--reuse]

Give the original and a build with text of other lengths (the marker), so bytes that depend on the text drop out.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(ROOT / "tools"))

from scene_table import FLAGS  # noqa: E402
from skill import SCRIPTS  # noqa: E402

OUT = ROOT / "work" / "flags"
BASE = 0x80090000
SHARED = {("yabusame_help", "yabusame_play")}  # no byte tells these apart; tools/box_shots.py proves the help's text
LATE = 8 # the dumps stop this many frames before the run ends


def dump(job):
    build, rom, scene = job
    out = OUT / f"{build}_{scene}"
    out.mkdir(parents=True, exist_ok=True)
    last = FLAGS[scene][2] - LATE
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(ROOT / rom), "--out", str(out),
                        "--script", str(ROOT / "tools/debug/warp.lua"), "--script", str(ROOT / "tools/debug/ramdump.lua"),
                        "--var", f"SCENE='{scene}'", "--var", f"LAST={last}",
                        "--var", f"DUMP='{(OUT / f'{build}_{scene}').as_posix()}'", "--frames", str(last + LATE)],
                       cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    return job, r.returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", nargs="+", default=["rom/Kaitou Ranma Miyabi (Japan).cue", "build/marker.cue"])
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--reuse", action="store_true", help="compare the dumps of the last run")
    a = ap.parse_args()
    jobs = [(b, rom, scene) for b, rom in enumerate(a.rom) for scene in FLAGS]
    if not a.reuse:
        jobs.sort(key=lambda j: -FLAGS[j[2]][2])  # long ones first
        with ThreadPoolExecutor(a.jobs) as pool:
            for job, code in pool.map(dump, jobs):
                if code:
                    sys.exit(f"{job}: emulator exit {code}")
    # value[scene] = the byte where it is steady over all frames and builds, else -1
    value, seen = {}, {}
    for scene in FLAGS:
        files = [OUT / f"{b}_{scene}_{k}.bin" for b in range(len(a.rom)) for k in range(3)]
        all_ = np.stack([np.frombuffer(f.read_bytes(), np.uint8) for f in files]).astype(np.int16)
        seen[scene] = all_
        value[scene] = np.where((all_ == all_[0]).all(0), all_[0], -1)
    missing = 0
    for scene, (addr, old, frames) in FLAGS.items():
        v = value[scene]
        good = v > 0
        for other in FLAGS:
            if other != scene and (scene, other) not in SHARED:
                good &= (seen[other] != v).all(0)
        if good[addr - BASE] and v[addr - BASE] == old:
            print(f"    keep {scene}")
            continue
        picks = np.nonzero(good)[0]
        missing += not len(picks)
        print(f'    "{scene}": ' + (", ".join(f"(0x{BASE + int(p):X}, 0x{int(v[p]):02X}, {frames})" for p in picks[:4]) or "NONE"),
              f"# {len(picks)} candidates")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())

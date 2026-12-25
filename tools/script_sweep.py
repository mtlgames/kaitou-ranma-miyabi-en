"""Boot every scenario script of a build, press through it, and fail on any game exception.

    python -X utf8 tools/script_sweep.py [--rom CUE] [--frames 12000] [--jobs 6] [--down] [N ...]

A branch that lands off an instruction freezes the game only on the path that takes it (script 90, release
playtest), so no boot test sees it. Each script is warped to from a cold boot; circle is pressed every 40 frames,
with --down after moving the cursor down (the other answer of a choice). Writes work/qa/sweep[_down]/failed.txt.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))

import far  # noqa: E402
from skill import SKILL  # noqa: E402

SCRIPTS = Path(SKILL) / "scripts"
# --down only. script_316 is the developers' picture viewer (nothing calls the debug menu that runs it): it unpacks a
# picture slot it never loaded, on the original too, so what happens depends on the bytes left there.
KNOWN_DOWN = {316: "developer picture viewer unpacks an unloaded slot"}
sys.path.append(str(SCRIPTS))
import pool  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scripts", nargs="*", type=int)
    ap.add_argument("--rom", type=Path, default=ROOT / "build/kaitou_ranma_miyabi_en.cue")
    ap.add_argument("--frames", type=int, default=12000)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--down", action="store_true")
    args = ap.parse_args()
    out = ROOT / "work/qa" / ("sweep_down" if args.down else "sweep")
    out.mkdir(parents=True, exist_ok=True)
    todo = args.scripts or list(range(len(far.read(ROOT / "work/disc/tree/SCENARIO.FAR"))))
    failures = {}

    def one(n):
        run = out / f"{n:03d}"
        cmd = [sys.executable, "-X", "utf8", str(SCRIPTS / "emu.py"), str(args.rom.resolve()), "--bios",
               str(ROOT / "tools/bios/scph5500.bin"), "--out", str(run), "--script", "tools/debug/warp.lua",
               "--var", f"SCENE='script_{n}'", "--var", "WMASH=40", "--frames", str(args.frames)]
        if args.down:
            cmd += ["--var", "WDOWN=1"]
        r = subprocess.run(cmd, cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                           errors="replace")
        if r.returncode:
            failures[n] = " | ".join((r.stdout + r.stderr).strip().splitlines()[-3:])
            print(f"failed once or twice: script_{n}\t{failures[n][-300:]}", flush=True)
        else:
            failures.pop(n, None)  # the pool's second try passed
        return r.returncode

    pool.run_pool(todo, one, workers=args.jobs)
    for n in [n for n in failures if args.down and n in KNOWN_DOWN]:
        print(f"known, not ours: script_{n}: {KNOWN_DOWN[n]}")
        del failures[n]
    text = "".join(f"script_{n}\t{why}\n" for n, why in sorted(failures.items()))
    (out / "failed.txt").write_text(text, encoding="utf-8", newline="\n")
    print(f"sweep: {len(todo)} scripts, {len(failures)} failed")
    print(text[:4000], end="")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

"""Is the RAM the English build uses really free? Fill it with a pattern, tour every scene, list what got written.

    python -X utf8 tools/debug/freeram.py [--rom DISC.cue] [--jobs 4] [--extra N,N,...]

Ranges: freeram.lua. --extra adds scenes script_<N>. Exit 1 when any scene wrote into a range.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(ROOT / "tools"))

from skill import SCRIPTS  # noqa: E402


def run(scene, frames, rom):
    out = ROOT / "work" / "qa" / "freeram" / scene
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(ROOT / rom), "--out", str(out),
                    "--script", str(ROOT / "tools/debug/warp.lua"), "--script", str(ROOT / "tools/debug/freeram.lua"),
                    "--var", f"SCENE='{scene}'", "--var", "WMASH=40", "--frames", str(frames)],
                   cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    log = (out / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines()
    filled = any("FREERAM filled" in x for x in log)
    hits = [x for x in log if "FREERAM HIT" in x]
    return scene, filled, hits


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default="rom/Kaitou Ranma Miyabi (Japan).cue")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--extra", default="")
    a = ap.parse_args()
    jobs = []
    for line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            name, _, frames = line.split("\t")[:3]
            jobs.append((name, int(frames) + 1500))
    jobs += [(f"script_{n}", 6000) for n in a.extra.split(",") if n]
    bad = 0
    with ThreadPoolExecutor(a.jobs) as pool:
        for scene, filled, hits in pool.map(lambda j: run(*j, a.rom), jobs):
            if hits or not filled:
                bad += 1
                print(scene, "not filled" if not filled else f"{hits[0]} ... {hits[-1]}")
    print(f"free RAM: {len(jobs) - bad}/{len(jobs)} scenes left the ranges alone")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

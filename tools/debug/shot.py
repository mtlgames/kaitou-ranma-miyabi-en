"""Warp to scenes on any build and take shots, several at once.

    python -X utf8 tools/debug/shot.py SCENE[:FRAMES[:MASH]] ... [--rom build/marker.cue] [--every 250] [--out work/qa/shot]

Each scene gets OUT/<scene>/f*.png and sheet.png. MASH presses circle every MASH frames.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(ROOT / "tools"))

from skill import SCRIPTS  # noqa: E402


def frames_of(scene):
    for line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines():
        if line.split("\t")[0] == scene:
            return line.split("\t")[2]
    return "3000"


def run(spec, a, shots=None):
    """One scene. shots = the frames to shoot (the run ends after the last one) instead of every a.every frames."""
    scene, frames, mash = (spec.split(":") + ["", ""])[:3]
    out = ROOT / a.out / scene
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    cmd = [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(ROOT / a.rom), "--out", str(out),
           "--script", str(ROOT / "tools/debug/warp.lua"), "--var", f"SCENE='{scene}'"]
    if shots:
        cmd += ["--frames", str(max(shots) + 1), "--shots", ",".join(map(str, shots))]
    else:
        cmd += ["--frames", frames or frames_of(scene), "--shot-every", str(a.every), "--sheet"]
    if mash:
        cmd += ["--var", f"WMASH={mash}"]
    cmd += getattr(a, "extra", [])
    r = subprocess.run(cmd, cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    return scene, r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1:]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="+")
    ap.add_argument("--rom", default="build/marker.cue")
    ap.add_argument("--every", type=int, default=250)
    ap.add_argument("--out", default="work/qa/shot")
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    bad = 0
    with ThreadPoolExecutor(a.jobs) as pool:
        for scene, code, tail in pool.map(lambda s: run(s, a), a.scenes):
            bad += code != 0
            print(scene, "ok" if code == 0 else f"exit {code} {tail}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

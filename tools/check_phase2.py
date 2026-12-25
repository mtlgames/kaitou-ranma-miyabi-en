"""Phase 2 done-when: every scene in tools/debug/scenes.tsv is reached from a cold boot (state and proof shot in
work/states), and the string viewer shows strings in the game's own box.

    python -X utf8 tools/check_phase2.py [--rom DISC.cue] [--tree TREE] [--jobs 4]

No save cases: the debug tool reaches every scene without a memory card, so there are no edited saves to boot.
"""
import argparse
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parent.parent
# lines with speaker names from two scripts
VIEW_IDS = ["scn:157:0", "scn:157:1", "scn:300:0"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default="rom/Kaitou Ranma Miyabi (Japan).cue")
    ap.add_argument("--tree", default="work/disc/tree")
    ap.add_argument("--jobs", default="4")
    a = ap.parse_args()
    py = [sys.executable, "-X", "utf8"]
    subprocess.run(py + ["tools/check_rom.py"], cwd=ROOT, check=True)
    if not (ROOT / a.tree / "SCENARIO.FAR").exists():
        subprocess.run(py + ["tools/check_phase1.py"], cwd=ROOT, check=True)
    subprocess.run(py + [str(Path(SCRIPTS) / "scene_states.py"), "regen", "tools/debug/scenes.tsv", "--rom", a.rom,
                         "--warp", "tools/debug/warp.lua", "--out", "work/states", "--jobs", a.jobs],
                   cwd=ROOT, check=True, stdin=subprocess.DEVNULL)
    subprocess.run(py + ["tools/debug/view.py", *VIEW_IDS, "--rom", a.rom, "--tree", a.tree], cwd=ROOT, check=True)
    print("phase 2 ok")


if __name__ == "__main__":
    main()

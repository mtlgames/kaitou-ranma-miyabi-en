"""Write tools/debug/scenes.tsv: every debug-tool scene, the RAM value that proves it was reached and its run
length. Run again if a flag or a script's instruction list changes.

    python -X utf8 tools/debug/scene_table.py [--tree work/disc/tree]

Script scenes are proven by a hash of the opcodes at 0x800F8000 (same as warp.lua's ophash); translation keeps
the instruction list, so the values hold for a build too. The other scenes are proven by one byte found by
comparing RAM dumps of all scenes (docs/re/debug.md).
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(ROOT / "tools"))

import far  # noqa: E402

# name: (RAM address, byte value, frames)
FLAGS = {
    "title_menu": (0x8009CEB8, 0x05, 7500),
    "title_load": (0x8009CEB8, 0x06, 7500),
    "title_config": (0x8009CE72, 0x09, 7500),
    "dojo": (0x8009D908, 0x10, 3000),
    "town": (0x8009D909, 0x91, 3000),
    "map": (0x8009CB61, 0x18, 3000),
    "dojo_stats": (0x8009BFB4, 0x01, 3600),
    "dojo_sidestats": (0x8009BFAE, 0x01, 3600),
    "dojo_menu": (0x8009D908, 0x28, 3600),
    "dojo_save": (0x8009CA74, 0x02, 3600),
    "dojo_load": (0x8009CDF0, 0x01, 3600),
    "dojo_config": (0x8009D8FC, 0x10, 3600),
    "dojo_train": (0x8009CDE6, 0x01, 3600),
    "dojo_requests": (0x8009BFE0, 0x7C, 3600),
    "dojo_end": (0x8009CB56, 0xFF, 3600),
    "town_move": (0x8009CB56, 0x04, 3600),
    "town_items": (0x8009CDC0, 0x01, 3600),
    "tournament": (0x8009B394, 0x60, 11000),
    "staff_roll": (0x80094F38, 0x8C, 6000),
    "extra_menu": (0x80094F24, 0x01, 3600),
    "yabusame": (0x8009D904, 0x80, 4400),
    "kenjutsu": (0x8009D914, 0x50, 4400),
    "album": (0x8009CAAE, 0x03, 4400),
    "yabusame_help": (0x80095A81, 0x02, 4400),
    "yabusame_play": (0x8009D8FD, 0x83, 4400),
    "kenjutsu_help": (0x8009E7D1, 0x58, 4400),
    "kenjutsu_play": (0x8009CE72, 0x0D, 4400),
}
# Story coverage: the opening, each heroine's event, endings, a match, a tournament card and dummy entries.
# Every string of every script is shown by view.py; these prove scripts of each kind start from a cold boot.
SCRIPTS = [0, 100, 165, 183, 195, 197, 206, 217, 234, 236, 243, 270, 279, 300, 308]
GAMEOVER = (157, 4800)


def ophash(script):
    h = p = 0
    for _ in range(64):
        if p + 1 >= len(script) or script[p + 1] < 2:
            break
        h = (h * 31 + script[p] + 1) % 2147483647
        p += script[p + 1]
    return h


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tree", default="work/disc/tree")
    a = ap.parse_args()
    scripts = far.read(ROOT / a.tree / "SCENARIO.FAR")
    lines = ["# scene\taddr=value\tframes (written by tools/debug/scene_table.py)"]
    lines += [f"{n}\t0x{addr:08X}=0x{val:X}\t{frames}" for n, (addr, val, frames) in FLAGS.items()]
    lines += [f"script_{n}\t0x800F8000=0x{ophash(scripts[n]):X}\t3000" for n in SCRIPTS]
    n, frames = GAMEOVER
    lines.append(f"gameover\t0x800F8000=0x{ophash(scripts[n]):X}\t{frames}")
    (ROOT / "tools/debug/scenes.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(lines) - 1} scenes")


if __name__ == "__main__":
    main()

"""Last frame of each named scene on a build, side by side: a quick look at menus and pictures after a graphics change.

    python -X utf8 tools/scene_shots.py dojo town_move ... [--rom build/kaitou_ranma_miyabi_en.cue] [--out work/qa/look]
                                        [--script tools/debug/warp.lua] [--jobs 4]
Scenes are the names in tools/debug/scenes.tsv or script_<n>. Writes OUT/<scene>.png and OUT/sheet.png.
"""
import argparse
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))

from skill import SKILL  # noqa: E402

SCRIPTS = Path(SKILL) / "scripts"


def frames():
    table = {}
    for line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines():
        if line and line[0] != "#":
            name, _, n = line.split("\t")[:3]
            table[name] = int(n)
    return table


def shoot(name, args, table):
    out = args.out / name
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    n = table.get(name, 3000)
    with open(out / "log.txt", "w", encoding="utf-8") as log:
        code = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS / "emu.py"), str(args.rom), "--out", str(out),
                               "--script", str(args.script), "--var", f"SCENE='{name}'", "--frames", str(n)],
                              cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT).returncode
    if code or not (out / "final.png").exists():
        return f"{name}: emu.py exit {code}, see {out / 'log.txt'}"
    shutil.copy(out / "final.png", args.out / f"{name}.png")
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="+")
    ap.add_argument("--rom", type=Path, default=ROOT / "build/kaitou_ranma_miyabi_en.cue")
    ap.add_argument("--out", type=Path, default=ROOT / "work/qa/look")
    ap.add_argument("--script", type=Path, default=ROOT / "tools/debug/warp.lua")
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    table = frames()
    with ThreadPoolExecutor(args.jobs) as pool:
        bad = [b for b in pool.map(lambda s: shoot(s, args, table), args.scenes) if b]
    good = [args.out / f"{s}.png" for s in args.scenes if not any(b.startswith(f"{s}:") for b in bad)]
    if good:
        subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS / "sheet.py"), *map(str, good), "--cols", "3", "--div", "1",
                        "--max", "12", "--out", str(args.out / "sheet.png")], cwd=ROOT, stdin=subprocess.DEVNULL, check=True)
    if bad:
        sys.exit("\n".join(bad))


if __name__ == "__main__":
    main()

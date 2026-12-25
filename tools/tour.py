"""QA tour runner (phase 8): boots every scene from a cold boot via warp.lua and builds readable sheets.

    python -X utf8 tools/tour.py [--rom build/kaitou_ranma_miyabi_en.cue] [--out work/qa/tour]
                                 [--jobs 6] [--resume] [SCENE ...]

Produces flat sheet PNGs under OUT/ (same filenames for EN and JP so qa_gate.py and vqa.py --jp pair them directly):
  - Menu/UI/graphics scenes: full-frame 320x240 PNG (or multi-tile contact sheet at --div 1 for animated/sequence scenes).
  - Dialogue/script scenes: full-frame <scene>.png AND zoomed dialogue-box crop <scene>_dlg.png (--crop 8,162,304,70 --zoom 2).
  - Special graphics scenes: staff_roll (frames 2000..16000), rank_0/7/8/14/15 (Sword Lesson rank cards).
  - Stress case: stress_bag (20 widest item names in the two-column bag menu).

Uses $SKILL/scripts/pool.py for capped parallelism, timeouts with tree kill, and one automatic retry.
"""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))

from skill import SKILL  # noqa: E402

SCRIPTS = Path(SKILL) / "scripts"
sys.path.append(str(SCRIPTS))
import pool  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
EMU = str(SCRIPTS / "emu.py")
SHEET = str(SCRIPTS / "sheet.py")
WARP = str(ROOT / "tools/debug/warp.lua")
RANK = str(ROOT / "tools/debug/rank.lua")
STRESS = str(ROOT / "tools/debug/stress.lua")

# Dialogue box crop in 320x240 native coordinates (captures speaker line + 3-4 text lines + scroll border + wait icon).
DLG_CROP = "8,162,304,72"

# (name, warp_scene, frames, extra_args, shot_spec)
# shot_spec:
#   "final"                     -> single final.png
#   ("frames", [f1, f2, ...])   -> contact sheet of those frames at --div 1, cols=2 (max=4 per page)
#   ("every", step, start, end) -> contact sheet of periodic frames at --div 1, cols=2 (max=4 per page)
#   "dlg"                       -> final.png (full frame) AND final cropped to DLG_CROP at --zoom 2 as <name>_dlg.png
#   ("dlg_frames", [f1, ...])   -> full frame sheet (max 4) AND zoomed DLG_CROP sheet (cols=2, zoom=2, max=4)
def build_specs():
    specs = [
        # Title & main menus
        ("title_menu", "title_menu", 7500, [], "final"),
        ("title_load", "title_load", 7500, [], "final"),
        ("title_config", "title_config", 7500, [], "final"),
        # Dojo & submenus
        ("dojo", "dojo", 3000, [], "final"),
        ("dojo_stats", "dojo_stats", 3600, [], "final"),
        ("dojo_sidestats", "dojo_sidestats", 3600, [], "final"),
        ("dojo_menu", "dojo_menu", 3600, [], "final"),
        ("dojo_save", "dojo_save", 3600, [], "final"),
        ("dojo_load", "dojo_load", 3600, [], "final"),
        ("dojo_config", "dojo_config", 3600, [], "final"),
        ("dojo_train", "dojo_train", 3600, [], "final"),
        ("dojo_requests", "dojo_requests", 3600, [], "final"),
        ("dojo_end", "dojo_end", 3600, [], "final"),
        # Dojo week flow (orders, ticker, balloons) - single full-scale frames so reviewers can read every pixel
        ("dojo_week", "dojo_week", 4600, [], ("frames1", [3840, 4000])),
        # Town & map
        ("town", "town", 3000, [], "final"),
        ("town_move", "town_move", 3600, [], "final"),
        ("town_items", "town_items", 3600, [], "final"),
        ("town_bag", "town_bag", 3000, [], "final"),
        ("stress_bag", "town_items", 3000, ["--script", STRESS], "final"),
        ("map", "map", 3000, [], "final"),
        # Extra menu & album
        ("extra_menu", "extra_menu", 3600, [], "final"),
        ("extra_full", "extra_full", 3200, [], ("frames1", [2400, 3100])),
        ("album", "album", 4400, [], "final"),
        ("album_full", "album_full", 3600, [], ("frames1", [2680])),
        # Minigames
        ("yabusame", "yabusame", 4400, [], "final"),
        ("yabusame_help", "yabusame_help", 4400, [], "final"),
        ("yabusame_play", "yabusame_play", 4400, [], "final"),
        ("kenjutsu", "kenjutsu", 4400, [], "final"),
        ("kenjutsu_help", "kenjutsu_help", 4400, [], "final"),
        ("kenjutsu_play", "kenjutsu_play", 4400, [], "final"),
        # Game Over & Tournament
        ("gameover", "gameover", 4800, [], "final"),
        ("tournament", "tournament", 11000, [], ("frames1", [10800])),
        # Staff roll (key pages + "The End" card around frame 16000, full scale)
        ("staff_roll", "staff_roll", 17200, [], ("frames1", [3500, 14000, 16000])),
        # Rank cards (Sword Lesson) - full-scale frames: "Your rank" bubble + rank card
        ("rank_0", "kenjutsu_play", 6200, ["--script", RANK, "--var", "RANK=0", "--mash", "61", "--mash-key", "cross"], ("frames1", [5500, 6100])),
        ("rank_7", "kenjutsu_play", 6200, ["--script", RANK, "--var", "RANK=7", "--mash", "61", "--mash-key", "cross"], ("frames1", [5500, 6100])),
        ("rank_8", "kenjutsu_play", 6200, ["--script", RANK, "--var", "RANK=8", "--mash", "61", "--mash-key", "cross"], ("frames1", [5500, 6100])),
        ("rank_14", "kenjutsu_play", 6200, ["--script", RANK, "--var", "RANK=14", "--mash", "61", "--mash-key", "cross"], ("frames1", [5500, 6100])),
        ("rank_15", "kenjutsu_play", 6200, ["--script", RANK, "--var", "RANK=15", "--mash", "61", "--mash-key", "cross"], ("frames1", [5500, 6100])),
        # Dialogue & script scenes (full frame + zoomed dialogue box crop)
        ("script_0", "script_0", 3000, [], "dlg"),
        ("script_1", "script_1", 3400, ["--var", "WMASH=80"], ("dlg_frames1", [2400])),
        ("script_7", "script_7", 3800, ["--var", "WMASH=60"], "dlg"),
        ("script_8", "script_8", 3600, ["--var", "WMASH=60"], "dlg"),
        ("script_46", "script_46", 8200, ["--var", "WMASH=100"], ("dlg_frames", [7500, 7750])),
        ("script_80", "script_80", 3600, ["--var", "WMASH=70"], "dlg"),
        ("script_81", "script_81", 3400, ["--var", "WMASH=90"], "dlg"),
        ("script_100", "script_100", 3000, [], "dlg"),
        ("script_122", "script_122", 3000, ["--var", "WMASH=120"], "final"),
        ("script_165", "script_165", 3000, [], "dlg"),
        ("script_183", "script_183", 3000, [], "dlg"),
        ("script_195", "script_195", 3000, [], "dlg"),
        ("script_197", "script_197", 3000, [], "dlg"),
        ("script_206", "script_206", 3000, [], "dlg"),
        ("script_217", "script_217", 3000, [], "dlg"),
        ("script_234", "script_234", 3000, [], "dlg"),
        ("script_236", "script_236", 3000, [], "dlg"),
        ("script_243", "script_243", 3000, [], "dlg"),
        ("script_270", "script_270", 3000, [], "dlg"),
        ("script_279", "script_279", 3000, [], "dlg"),
        ("script_284", "script_284", 3000, ["--var", "WMASH=100"], "dlg"),
        ("script_300", "script_300", 3000, [], "dlg"),
        ("script_308", "script_308", 3000, [], "dlg"),
        ("script_312", "script_312", 2400, ["--var", "WMASH=90"], "dlg"),
        ("script_313", "script_313", 2600, ["--var", "WMASH=60"], "dlg"),
        ("script_314", "script_314", 2400, [], "dlg"),
    ]
    return specs


def job_key(rom_path, spec):
    st = Path(rom_path).stat()
    h = hashlib.sha1(f"{st.st_size}:{int(st.st_mtime)}:{spec!r}".encode("utf-8"))
    return h.hexdigest()[:16]


def make_sheets(name, run_dir, out_dir, shot_spec):
    if shot_spec == "final":
        shutil.copy2(run_dir / "final.png", out_dir / f"{name}.png")
    elif shot_spec == "dlg":
        shutil.copy2(run_dir / "final.png", out_dir / f"{name}.png")
        subprocess.run(PY + [SHEET, str(run_dir / "final.png"), "--crop", DLG_CROP, "--zoom", "2",
                             "--out", str(out_dir / f"{name}_dlg.png")],
                       cwd=ROOT, stdin=subprocess.DEVNULL, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif shot_spec[0] == "frames1":
        frames = [run_dir / f"f{f:06d}.png" for f in shot_spec[1] if (run_dir / f"f{f:06d}.png").exists()]
        if not frames:
            raise RuntimeError(f"{name}: no requested frames found in {run_dir}")
        for idx, fp in enumerate(frames, 1):
            dest = out_dir / (f"{name}.png" if idx == 1 else f"{name}_{idx}.png")
            shutil.copy2(fp, dest)
    elif shot_spec[0] == "dlg_frames1":
        frames = [run_dir / f"f{f:06d}.png" for f in shot_spec[1] if (run_dir / f"f{f:06d}.png").exists()]
        if not frames:
            raise RuntimeError(f"{name}: no requested frames found in {run_dir}")
        shutil.copy2(frames[0], out_dir / f"{name}.png")
        subprocess.run(PY + [SHEET, str(frames[0]), "--crop", DLG_CROP, "--zoom", "2",
                             "--out", str(out_dir / f"{name}_dlg.png")],
                       cwd=ROOT, stdin=subprocess.DEVNULL, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif shot_spec[0] == "frames":
        frames = [run_dir / f"f{f:06d}.png" for f in shot_spec[1] if (run_dir / f"f{f:06d}.png").exists()]
        if not frames:
            raise RuntimeError(f"{name}: no requested frames found in {run_dir}")
        subprocess.run(PY + [SHEET, *map(str, frames), "--cols", "2", "--div", "1", "--max", "4",
                             "--out", str(out_dir / f"{name}.png")],
                       cwd=ROOT, stdin=subprocess.DEVNULL, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif shot_spec[0] == "dlg_frames":
        frames = [run_dir / f"f{f:06d}.png" for f in shot_spec[1] if (run_dir / f"f{f:06d}.png").exists()]
        if not frames:
            raise RuntimeError(f"{name}: no requested frames found in {run_dir}")
        subprocess.run(PY + [SHEET, *map(str, frames), "--cols", "2", "--div", "1", "--max", "4",
                             "--out", str(out_dir / f"{name}.png")],
                       cwd=ROOT, stdin=subprocess.DEVNULL, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(PY + [SHEET, *map(str, frames), "--crop", DLG_CROP, "--zoom", "2", "--cols", "2", "--max", "4",
                             "--out", str(out_dir / f"{name}_dlg.png")],
                       cwd=ROOT, stdin=subprocess.DEVNULL, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def run_one(rom, out_dir, spec):
    name, warp_scene, frames, extra, shot_spec = spec
    run_dir = out_dir / "_runs" / name
    shutil.rmtree(run_dir, ignore_errors=True)
    run_dir.mkdir(parents=True, exist_ok=True)
    cmd = PY + [EMU, str(rom), "--out", str(run_dir), "--script", WARP, "--var", f"SCENE='{warp_scene}'",
                "--frames", str(frames)] + list(extra)
    if isinstance(shot_spec, tuple) and shot_spec[0] in ("frames", "frames1", "dlg_frames", "dlg_frames1"):
        cmd += ["--shots", ",".join(str(f) for f in shot_spec[1])]
    rc = pool.run_cmd(cmd, run_dir / "log.txt", timeout=180)
    if rc != 0:
        return rc
    if not (run_dir / "final.png").exists() and shot_spec in ("final", "dlg"):
        return 2
    make_sheets(name, run_dir, out_dir, shot_spec)
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--rom", type=Path, default=ROOT / "build/kaitou_ranma_miyabi_en.cue")
    ap.add_argument("--out", type=Path, default=ROOT / "work/qa/tour")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()

    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "_runs").mkdir(parents=True, exist_ok=True)
    specs = build_specs()
    if args.scenes:
        want = set(args.scenes)
        specs = [s for s in specs if s[0] in want]
        missing = want - {s[0] for s in specs}
        if missing:
            sys.exit(f"unknown scenes: {sorted(missing)}")

    rom = args.rom.resolve()
    by_name = {s[0]: s for s in specs}
    print(f"tour: {len(specs)} scenes -> {out_dir} (rom: {rom.name}, jobs: {args.jobs})")
    results = pool.run_pool(
        list(by_name),
        lambda n: run_one(rom, out_dir, by_name[n]),
        workers=args.jobs,
        key=(lambda n: job_key(rom, by_name[n])) if args.resume else None,
        marker=(lambda n: out_dir / "_runs" / f"{n}.ok") if args.resume else None,
        cost=lambda n: by_name[n][2],
    )
    bad = {n: st for n, st in results.items() if st not in ("ok", "skipped")}
    if bad:
        print(f"tour FAILED ({len(bad)}): {bad}")
        return 1
    skipped = sum(1 for st in results.values() if st == "skipped")
    sheets = sorted(p.name for p in out_dir.glob("*.png"))
    print(f"tour ok: {len(sheets)} sheets in {out_dir} ({skipped} skipped)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

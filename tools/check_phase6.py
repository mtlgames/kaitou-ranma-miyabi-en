"""Phase 6 done-when: the whole game is translated, reviewed and read through, and every drawn text is redrawn or ruled.

usage: python -X utf8 tools/check_phase6.py

1. `batches.py lint`: every Japanese string has English that passes every check (width, glossary, bytes)
2. every batch in work/tl has a review report, and each Critical or Important finding in it was followed (the string
   changed since the review) or has a line in docs/review-rulings.tsv
3. every chapter's story-pass report was made from the script as it is now and ends in "ok", with no Critical or
   Important finding, and its verdict (qa_gate.py) is current
4. every row of docs/re/graphics.tsv is drawn by a gfx/*.tsv group, a copy of such an image, or listed in
   gfx/keep.tsv with a reason; tests/test_gfx.py passes
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))

import gfx  # noqa: E402
import review_batches  # noqa: E402
import story_pass  # noqa: E402
from skill import SKILL  # noqa: E402

MENU_SHEETS = {f"GRAPH/{name}" for name in gfx.PAGE}  # gfx/sprites.tsv repacks these


def run(*cmd):
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, cmd)], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       encoding="utf-8")
    return [] if r.returncode == 0 else [f"{Path(cmd[0]).name if cmd[0] != '-m' else cmd[1]} exits {r.returncode}: " + (r.stdout + r.stderr)[-1500:]]


def reviews():
    now, ruled, bad = story_pass.english(), story_pass.rulings(), []
    for tl in sorted((ROOT / "work/tl").glob("b[0-9][0-9][0-9].tsv")):
        report, hashes = (review_batches.OUT / f"{tl.stem}{end}" for end in (".report.md", ".txt.hashes"))
        if not report.exists():
            bad.append(f"{tl.stem}: no review report")
            continue
        seen = dict(line.split("\t")[:2] for line in hashes.read_text(encoding="utf-8").splitlines() if line)
        bad += [f"{tl.stem} {line}" for line in story_pass.open_findings(report.read_text(encoding="utf-8"), seen, now, ruled)]
    return bad


def story():
    story_pass.refresh()  # the chapter files as the script is now: a line edited after its verdict makes the verdict old
    chapters = sorted(story_pass.CHAPTERS.glob("*.txt"))
    bad = [f"{c.stem} {line}" for c in chapters for line in story_pass.chapter_open(c)]
    return bad + run(Path(SKILL) / "scripts/qa_gate.py", "check", story_pass.MANIFEST, story_pass.VERDICTS)


def handled():
    """{image} that a group draws, or that is a copy of one; the staff roll's pages; the menu sheets."""
    copies, done = gfx.copies(), set(MENU_SHEETS)
    for group in gfx.groups():
        for row in gfx.rows(gfx.GFX / f"{group}.tsv"):
            for name in row["image"].split():
                done |= {name, *copies.get(name, [])}
    return done | {f"GRAPH/0934.{int(row['page']):03d}" for row in gfx.rows(gfx.GFX / "staff.tsv")}


def graphics():
    kept = {row["image"]: row["reason"] for row in gfx.rows(gfx.GFX / "keep.tsv")}
    done, bad = handled(), []
    for line in (ROOT / "docs/re/graphics.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        name = line.split("\t")[0]
        if name not in done and not kept.get(name):
            bad.append(f"{name}: neither redrawn nor in gfx/keep.tsv")
    return bad


def main():
    jobs = {"script lint": lambda: run("tools/batches.py", "lint"), "batch reviews": reviews, "story pass": story, "graphics survey": graphics,
            "graphics tests": lambda: run("-m", "pytest", "-q", "tests/test_gfx.py")}
    with ThreadPoolExecutor(3) as pool:
        results = dict(zip(jobs, pool.map(lambda job: job(), jobs.values())))
    for name, bad in results.items():
        print(f"{'FAIL' if bad else 'ok'}: {name}", *bad[:20], sep="\n  ")
    sys.exit(any(results.values()))


if __name__ == "__main__":
    main()

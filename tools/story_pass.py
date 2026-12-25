"""Story pass: the review agent reads whole chapters in story order (docs/story-reviewer-brief.md), several at a time.

    python -X utf8 tools/story_pass.py run [01 02 ...] [--agent antigravity:gemini-4-neon-high] [--jobs 4] [--redo]
    python -X utf8 tools/story_pass.py list               Critical and Important lines of every report
    python -X utf8 tools/story_pass.py fixed 01 02 ...    after their findings are fixed or ruled: refresh the chapter
                                                          files and the manifest, then record the verdict "fixed"

run: writes the chapter files and work/qa/story/manifest.tsv, sends brief + synopsis + style reference + glossary +
chapter, saves work/qa/story/reports/<chapter>.md and records its verdict in work/qa/story/verdicts/. A chapter whose
report was made from the same text is skipped. Findings we don't follow need a line in docs/review-rulings.tsv:
`fixed` refuses a chapter with an open one.
"""
import argparse
import hashlib
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))

import batches  # noqa: E402
import compose  # noqa: E402
from batches import digest  # noqa: E402
from review_batches import findings  # noqa: E402
from skill import SKILL  # noqa: E402

STORY = ROOT / "work/qa/story"
CHAPTERS, REPORTS, VERDICTS, MANIFEST = STORY / "chapters", STORY / "reports", STORY / "verdicts", STORY / "manifest.tsv"
RULINGS = ROOT / "docs/review-rulings.tsv"
DOCS = ["docs/story-reviewer-brief.md", "docs/synopsis.md", "docs/style-reference.md", "glossary.md"]
ID = re.compile(r"\b(?:scn|graph|exe|mg):[0-9A-Fa-f]+(?::[0-9A-Fa-f]+)?\b")


def run(*cmd, **kw):
    if "input" not in kw:
        kw["stdin"] = subprocess.DEVNULL
    return subprocess.run([sys.executable, "-X", "utf8", *map(str, cmd)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", **kw)


def refresh():
    for cmd in (["tools/batches.py", "chapters"],
                [Path(SKILL) / "scripts/qa_gate.py", "init", MANIFEST, CHAPTERS, "--glob", "*.txt"]):
        r = run(*cmd)
        if r.returncode:
            sys.exit(r.stdout + r.stderr)


def rulings():
    """{id: reason} of findings we decided not to follow."""
    if not RULINGS.exists():
        return {}
    return dict(line.split("\t", 1) for line in RULINGS.read_text(encoding="utf-8").splitlines()[1:] if "\t" in line)


def english():
    return {key: digest(compose.words(e)) for key, e in batches.index().items()}


def chapter_english(text):
    """{id: digest of the English} as the reviewer saw it."""
    return {i: digest(en) for i, en in re.findall(r"^>> (\S+) \|.*\n   (.*)$", text, re.M)}


def open_findings(report, seen, now, ruled):
    """Critical/Important lines of a report: none of the strings they name first changed since the review, none is ruled."""
    out = []
    for kind in ("Critical", "Important"):
        for line in findings(report)[kind]:
            ids = ID.findall(line.split(" | ")[0]) or ID.findall(line)[:1]
            if not any(i in ruled or (i in seen and seen[i] != now.get(i)) for i in ids):
                out.append(f"{kind}: {line}")
    return out


def chapter_open(stem, now, ruled):
    report, chapter = REPORTS / f"{stem}.md", REPORTS / f"{stem}.chapter"
    if not report.exists():
        return ["no report: run it"]
    return open_findings(report.read_text(encoding="utf-8"), chapter_english(chapter.read_text(encoding="utf-8")), now, ruled)


def review(chapter, args):
    text = chapter.read_text(encoding="utf-8")
    stamp = f"<!-- chapter {hashlib.sha1(text.encode()).hexdigest()[:12]} {args.agent} -->"
    report = REPORTS / f"{chapter.stem}.md"
    if report.exists() and not args.redo and stamp in report.read_text(encoding="utf-8"):
        return f"{chapter.stem}: up to date"
    parts = ["Review the chapter at the end of this message, following the brief. Everything you need is in this message: do not open "
             "files, do not run commands. Answer with the report only, in the brief's format, ending with the Assessment."]
    parts += [f"===== {name} =====\n" + (ROOT / name).read_text(encoding="utf-8") for name in DOCS]
    parts.append("===== CHAPTER FILE =====\n" + text)
    raw = REPORTS / f"{chapter.stem}.raw.md"
    for _ in range(2):
        r = run(Path(SKILL) / "scripts/review_agent.py", args.agent, "--out", raw, input="\n\n".join(parts))
        got = raw.read_text(encoding="utf-8") if raw.exists() else ""
        if r.returncode == 0 and re.search(r"#+\s*Assessment\s*\W*(ok|issue)", got):
            report.write_text(f"{stamp}\n{got}", encoding="utf-8", newline="\n")
            (REPORTS / f"{chapter.stem}.chapter").write_text(text, encoding="utf-8", newline="\n")
            v = run(Path(SKILL) / "scripts/qa_gate.py", "verdict", report, VERDICTS / f"{chapter.stem}.tsv")
            return f"{chapter.stem}: " + ", ".join(f"{k} {len(f)}" for k, f in findings(got).items()) + (v.stderr if v.returncode else "")
    return f"{chapter.stem}: FAILED, exit {r.returncode}: {(r.stderr or got)[-300:]}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["run", "list", "fixed"])
    ap.add_argument("chapters", nargs="*")
    ap.add_argument("--agent", default="antigravity:gemini-4-neon-high")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--redo", action="store_true")
    args = ap.parse_args()
    for d in (REPORTS, VERDICTS):
        d.mkdir(parents=True, exist_ok=True)
    if args.command == "list":
        now, ruled = english(), rulings()
        for p in sorted(REPORTS.glob("*.chapter")):
            for line in chapter_open(p.stem, now, ruled):
                print(p.name[:2], line)
        return
    refresh()
    picked = [c for c in sorted(CHAPTERS.glob("*.txt")) if not args.chapters or c.name[:2] in args.chapters]
    if args.command == "run":
        failed = False
        with ThreadPoolExecutor(args.jobs) as pool:
            for line in pool.map(lambda c: review(c, args), picked):
                print(line, flush=True)
                failed |= "FAILED" in line
        sys.exit(failed)
    now, ruled, bad = english(), rulings(), False
    for c in picked:
        left = chapter_open(c.stem, now, ruled)
        if left:
            print(f"{c.stem}: {len(left)} open", *left, sep="\n  ")
            bad = True
        else:
            (VERDICTS / f"{c.stem}.tsv").write_text(f"{c.stem}\tfixed\tfindings fixed or ruled in docs/review-rulings.tsv\n",
                                                    encoding="utf-8", newline="\n")
    sys.exit(bad)


if __name__ == "__main__":
    main()

"""Story pass: the review agent reads whole chapters in story order (docs/story-reviewer-brief.md), several at a time.

    python -X utf8 tools/story_pass.py run [01 02 ...] [--agent antigravity:gemini-4-neon-high] [--jobs 4] [--redo]
    python -X utf8 tools/story_pass.py list               chapters without a current "ok", and what their reviewer said

run: writes the chapter files and work/qa/story/manifest.tsv, sends brief + synopsis + style reference + glossary + the
rulings on this chapter's lines + chapter, saves work/qa/story/reports/<chapter>.md, and lets qa_gate.py turn the report
into work/qa/story/verdicts/<chapter>.tsv. That is the only way to a verdict: after a line is edited the chapter's report
is of an old text, and `run` has the chapter read again. A chapter whose report was made from the same text is skipped
(--redo: read it anyway). A finding we don't follow gets a line in docs/review-rulings.tsv, which the reviewer is shown;
then run the chapter with --redo.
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


def open_findings(report, seen, now, ruled):
    """Batch reviews: Critical/Important lines of a report: none of the strings they name first changed since the review,
    none is ruled."""
    out = []
    for kind in ("Critical", "Important"):
        for line in findings(report)[kind]:
            ids = ID.findall(line.split(" | ")[0]) or ID.findall(line)[:1]
            if not any(i in ruled or (i in seen and seen[i] != now.get(i)) for i in ids):
                out.append(f"{kind}: {line}")
    return out


def sha(text):
    return hashlib.sha1(text.encode()).hexdigest()[:12]


def record(report, stem):
    """The verdict qa_gate.py reads out of a report, written to the verdict file; returns its error text."""
    v = run(Path(SKILL) / "scripts/qa_gate.py", "verdict", report, VERDICTS / f"{stem}.tsv")
    return v.stdout + v.stderr if v.returncode else ""


def chapter_open(chapter):
    """Why a chapter does not pass: no report of its present text, or what the reviewer found in it."""
    report = REPORTS / f"{chapter.stem}.md"
    if not report.exists():
        return ["no report: run it"]
    got = report.read_text(encoding="utf-8")
    if not got.startswith(f"<!-- chapter {sha(chapter.read_text(encoding='utf-8'))} "):
        return ["edited since its review: run it again"]
    found = [f"{kind}: {line}" for kind in ("Critical", "Important") for line in findings(got)[kind]]
    if not found and not re.search(r"#+\s*Assessment\s*\W*ok\b", got):
        found = ["the reviewer's assessment is not ok"]
    return found


def review(chapter, args):
    text = chapter.read_text(encoding="utf-8")
    stamp = f"<!-- chapter {sha(text)} {args.agent} -->"
    report = REPORTS / f"{chapter.stem}.md"
    if report.exists() and not args.redo and stamp in report.read_text(encoding="utf-8"):
        return f"{chapter.stem}: up to date" + record(report, chapter.stem)
    parts = ["Review the chapter at the end of this message, following the brief. Everything you need is in this message: do not open "
             "files, do not run commands. Answer with the report only, in the brief's format, ending with the Assessment."]
    parts += [f"===== {name} =====\n" + (ROOT / name).read_text(encoding="utf-8") for name in DOCS]
    if mine := [f"{i} | {why}" for i, why in rulings().items() if f">> {i} |" in text]:
        parts.append("===== RULINGS on lines of this chapter (id | why the line stands) =====\n" + "\n".join(mine))
    parts.append("===== CHAPTER FILE =====\n" + text)
    raw = REPORTS / f"{chapter.stem}.raw.md"
    for _ in range(2):
        r = run(Path(SKILL) / "scripts/review_agent.py", args.agent, "--out", raw, input="\n\n".join(parts))
        got = raw.read_text(encoding="utf-8") if raw.exists() else ""
        if r.returncode == 0 and re.search(r"#+\s*Assessment\s*\W*(ok|issue)", got):
            report.write_text(f"{stamp}\n{got}", encoding="utf-8", newline="\n")
            return f"{chapter.stem}: " + ", ".join(f"{k} {len(f)}" for k, f in findings(got).items()) + record(report, chapter.stem)
    return f"{chapter.stem}: FAILED, exit {r.returncode}: {(r.stderr or got)[-300:]}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["run", "list"])
    ap.add_argument("chapters", nargs="*")
    ap.add_argument("--agent", default="antigravity:gemini-4-neon-high")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--redo", action="store_true")
    args = ap.parse_args()
    for d in (REPORTS, VERDICTS):
        d.mkdir(parents=True, exist_ok=True)
    refresh()
    picked = [c for c in sorted(CHAPTERS.glob("*.txt")) if not args.chapters or c.name[:2] in args.chapters]
    if args.command == "list":
        for c in picked:
            for line in chapter_open(c):
                print(c.name[:2], line)
        return
    failed = False
    with ThreadPoolExecutor(args.jobs) as pool:
        for line in pool.map(lambda c: review(c, args), picked):
            print(line, flush=True)
            failed |= "FAILED" in line
    sys.exit(failed)


if __name__ == "__main__":
    main()

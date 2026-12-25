"""Independent translation review of finished batches through the review agent (docs/decisions.md), several at a time.

    python -X utf8 tools/review_batches.py b005 b006 ... [--agent antigravity:gemini-4-neon-high] [--jobs 4] [--redo]
    python -X utf8 tools/review_batches.py --list          Critical and Important lines of every report

Per batch: writes the pairs file work/review/bNNN.txt, sends brief + glossary + style reference + synopsis + pairs, and
saves the report as work/review/bNNN.report.md. A report that lacks an assessment, or that was made from another version
of the pairs, is run again; the rest are skipped.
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

from skill import SKILL  # noqa: E402

OUT = ROOT / "work" / "review"
DOCS = ["docs/reviewer-brief.md", "glossary.md", "docs/style-reference.md", "docs/synopsis.md"]


def prompt(pairs):
    parts = ["Review the translation batch at the end of this message, following the brief. Everything you need is in this message: "
             "do not open files, do not run commands. Answer with the report only, in the brief's format, ending with the Assessment."]
    for name in DOCS:
        parts.append(f"===== {name} =====\n" + (ROOT / name).read_text(encoding="utf-8"))
    parts.append("===== PAIRS FILE =====\n" + pairs)
    return "\n\n".join(parts)


def review(batch, args):
    pairs_file, report = OUT / f"{batch}.txt", OUT / f"{batch}.report.md"
    r = subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "pairs", batch, "--out", str(pairs_file)], cwd=ROOT,
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        return f"{batch}: pairs failed: {r.stdout}{r.stderr}"
    pairs = pairs_file.read_text(encoding="utf-8")
    stamp = f"<!-- pairs {hashlib.sha1(pairs.encode()).hexdigest()[:12]} {args.agent} -->"
    if report.exists() and not args.redo and stamp in report.read_text(encoding="utf-8"):
        return f"{batch}: up to date"
    raw = OUT / f"{batch}.raw.md"
    for _ in range(2):
        r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "review_agent.py"), args.agent, "--out", str(raw)],
                           cwd=ROOT, input=prompt(pairs), capture_output=True, text=True, encoding="utf-8")
        text = raw.read_text(encoding="utf-8") if raw.exists() else ""
        if r.returncode == 0 and re.search(r"Approved|Needs fixes", text):
            report.write_text(f"{stamp}\n{text}", encoding="utf-8", newline="\n")
            return f"{batch}: " + ", ".join(f"{k} {len(v)}" for k, v in findings(text).items())
    return f"{batch}: FAILED, exit {r.returncode}: {(r.stderr or text)[-300:]}"


def findings(text):
    """{severity: [lines]} from a report; a finding line starts with a string id."""
    out, now = {"Critical": [], "Important": [], "Minor": []}, None
    for line in text.splitlines():
        head = re.match(r"\s*#+\s*(Critical|Important|Minor)", line)
        if head:
            now = head[1]
        elif re.match(r"\s*#+\s*Assessment", line):
            now = None
        elif now and re.search(r"\b(scn|graph|exe|mg):?[0-9A-F]", line):
            out[now].append(line.strip().lstrip("-* "))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("batches", nargs="*")
    ap.add_argument("--agent", default="antigravity:gemini-4-neon-high")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.list:
        for p in sorted(OUT.glob("b*.report.md")):
            for kind, lines in findings(p.read_text(encoding="utf-8")).items():
                if kind != "Minor":
                    for line in lines:
                        print(f"{p.name[:4]} {kind}: {line}")
        return
    failed = False
    with ThreadPoolExecutor(args.jobs) as pool:
        for line in pool.map(lambda b: review(b, args), args.batches):
            print(line, flush=True)
            failed |= "FAILED" in line or "failed" in line
    sys.exit(failed)


if __name__ == "__main__":
    main()

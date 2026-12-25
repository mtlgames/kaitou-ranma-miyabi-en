"""The polish pass over docs/polish.md (the reviewers' Minor findings).

    python -X utf8 tools/polish.py split [N]     open script lines into work/polish/c01.tsv .. cNN.tsv (N per file, 110)
    python -X utf8 tools/polish.py merge         read work/polish/c*.out.tsv, apply through `batches.py fix`, tick the lines

A chunk row: line number in polish.md, id, box, limit, speaker, Japanese, English now, the reviewer's note, suggestion.
A decision row (.out.tsv): line number <TAB> apply|waive <TAB> new English (apply) or the reason (waive).
merge ticks a waived line, and an applied one once its English is in script/; anything batches.py refuses stays open.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))

import batches  # noqa: E402
import compose  # noqa: E402

POLISH = ROOT / "docs/polish.md"
OUT = ROOT / "work/polish"
ITEM = re.compile(r"- \[ \] ((?:scn|graph|exe|mg):\S+) - (.*)")


def split(size):
    entries = batches.index()
    rows = []
    for number, line in enumerate(POLISH.read_text(encoding="utf-8").splitlines(), 1):
        if not (m := ITEM.match(line)):
            continue
        e = entries[m[1]]
        note, _, suggestion = m[2].partition(" | ")
        rows.append("\t".join([str(number), m[1], batches.boxgroups.group(e), str(batches.limit_label(e)),
                               "".join(re.findall(r"＜([^＞]*)＞", compose.parts(e)[0])), compose.jp_text(e),compose.words(e), note, suggestion]))
    OUT.mkdir(parents=True, exist_ok=True)
    for n in range(0, len(rows), size):
        (OUT / f"c{n // size + 1:02d}.tsv").write_text("\n".join(rows[n:n + size]) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(rows)} open lines in {-(-len(rows) // size)} files")


def merge():
    text = POLISH.read_text(encoding="utf-8").split("\n")
    decisions = {}
    for path in sorted(OUT.glob("c[0-9][0-9].out.tsv")):
        for row in batches.read_tsv(path):
            if len(row) != 3 or row[1] not in ("apply", "waive") or not row[2].strip():
                sys.exit(f"{path.name}: bad row {row}")
            decisions[int(row[0])] = row[1], row[2]  # not stripped: a trailing pad of the Japanese stays
    entries = batches.index()
    for n, (what, new) in decisions.items():  # file tools drop a trailing blank the Japanese has: put it back
        m = ITEM.match(text[n - 1])
        if m and what == "apply" and compose.jp_text(entries[m[1]]).endswith((" ", "　")):
            decisions[n] = what, new.rstrip() + " "
    fixes = {ITEM.match(text[n - 1])[1]: new for n, (what, new) in decisions.items() if what == "apply" and ITEM.match(text[n - 1])}
    fix = OUT / "polish_fix.tsv"
    fix.write_text("".join(f"{i}\t{en}\n" for i, en in fixes.items()), encoding="utf-8", newline="\n")
    r = subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "fix", str(fix), "--since", "none"], cwd=ROOT,
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8")
    print(r.stdout[-6000:], r.stderr[-2000:])
    entries = batches.index()
    ticked = 0
    for n, (what, new) in decisions.items():
        m = ITEM.match(text[n - 1])
        if not m or (what == "apply" and entries[m[1]].get("en") != new):
            continue
        tail = f"waived: {new}" if what == "waive" else "fixed"
        text[n - 1] = f"{text[n - 1].replace('- [ ]', '- [x]', 1)} ({tail})"
        ticked += 1
    POLISH.write_text("\n".join(text), encoding="utf-8", newline="\n")
    print(f"ticked {ticked}; {sum(line.startswith('- [ ]') for line in text)} open")


if __name__ == "__main__":
    if sys.argv[1:2] == ["split"]:
        split(int(sys.argv[2]) if len(sys.argv) > 2 else 110)
    elif sys.argv[1:] == ["merge"]:
        merge()
    else:
        sys.exit(__doc__)

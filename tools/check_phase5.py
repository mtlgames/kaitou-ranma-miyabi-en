"""Phase 5 done-when: the marker build shows every kind of text box, each measured, from a cold boot.

usage: python -X utf8 tools/check_phase5.py

1. builds the marker disc (every string = its id and filler as wide as its box);
2. width gate: the skill's boxes.py over all strings and docs/boxes.tsv; no marker line is wider than its box;
3. scans the built files for Japanese that no pointer change reached;
4. boots 25 scenes and finds each box's marker, and a line with every glyph, pixel for pixel (tools/box_shots.py);
5. boots the plain build path (skill emu.py --smoke) and runs the inserter tests.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]

import boxgroups  # noqa: E402
import build as builder  # noqa: E402
import entext  # noqa: E402
import extract  # noqa: E402
import insert  # noqa: E402
import marker  # noqa: E402
from skill import SKILL  # noqa: E402

SCRIPTS = Path(SKILL) / "scripts"
PY = [sys.executable, "-X", "utf8"]
KANA_RUN = re.compile(rb"(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){3,}\0")
KEPT = {"save_title"}  # the memory-card title: the console reads it as Shift-JIS


def clean(line):
    return re.sub(entext.CONTROL, "", line).replace("%s", "")


def text_table(path):
    """TEXT.tsv for boxes.py; returns the lines wider than their box."""
    wide, rows = [], []
    for doc in insert.load_docs():
        for e in doc["entries"]:
            if e["status"] == "data":
                continue
            text, group = marker.marker(e), boxgroups.group(e)
            drawn = [entext.lines(t) for t in (e["jp"], text)]
            rows.append("\t".join([e["id"], group] + ["\\n".join(map(clean, x)) for x in drawn]))
            full = boxgroups.limit(e)[0]
            ident = entext.width("[" + marker.short_id(e["id"]) + "]")
            if e["id"] != marker.TORTURE_ID and text and group not in KEPT and e["jp"] not in marker.NAMES:
                wide += [e["id"] for x in drawn[1] if entext.width(x.replace("%s", "")) > max(full, ident)]
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return wide


def japanese_left(tree):
    """Strings of three or more characters with kana, unchanged from the original, in the files that hold text."""
    left = []
    for name in (insert.EXE, "MG.FAR", "SCENARIO.FAR"):
        old, new = (extract.TREE / name).read_bytes(), (tree / name).read_bytes()
        for m in KANA_RUN.finditer(new):
            try:
                text = m.group()[:-1].decode("cp932")
            except UnicodeDecodeError:
                continue
            kana = sum("ぁ" <= c <= "ー" for c in text)
            if kana * 4 >= len(text) and m.group() in old:
                left.append(f"{name} {m.start():#x} {text}")
    return left


def main():
    cue, _ = builder.build(out_bin=ROOT / "build/marker.bin", out_cue=ROOT / "build/marker.cue", text=marker.marker)
    table = ROOT / "work" / "marker_text.tsv"
    problems = [f"line wider than its box: {x}" for x in text_table(table)]
    problems += [f"Japanese left: {x}" for x in japanese_left(ROOT / "build/marker/tree")]
    print(*problems, sep="\n")
    steps = {
        "boxes": [str(ROOT / "tools/box_shots.py"), "--jobs", "6"],
        "smoke": [str(SCRIPTS / "emu.py"), str(cue), "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke"],
        "tests": ["-m", "pytest", "-q", "tests/test_insert.py"],
    }
    # stdin=DEVNULL: the harness starts this check with no valid stdin handle; the children inherit this one
    running = {k: subprocess.Popen(PY + v, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
               for k, v in steps.items()}
    for name, p in running.items():
        out = p.communicate()[0]
        print(f"== {name}: exit {p.returncode}\n{out.strip()[-3500:]}")
        if p.returncode:
            problems.append(name)
    # last: it checks that the shots just made exist
    if subprocess.run(PY + [str(SCRIPTS / "boxes.py"), str(table), "docs/boxes.tsv"], cwd=ROOT).returncode:
        problems.append("boxes.py")
    print("phase 5: " + (f"{len(problems)} problems" if problems else "ok"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

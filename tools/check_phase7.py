"""Phase 7 done-when, and the one-command check of the finished build.

usage: python -X utf8 tools/check_phase7.py

1. builds the English disc from the dump (the redrawn pictures go in with it);
2. writes: only the files the patch is meant to touch differ from the dump's. In the program and the minigames only
   the ranges of docs/write-ranges.tsv and the strings and pointers the extractor knows; in the archives only the
   members that hold a string or a redrawn picture; in a script only message texts and jump distances;
3. control codes: every built English string keeps the codes of its Japanese;
4. leftover Japanese: the skill's jp_left.py over the built files (docs/jp-known.txt lists data that only looks it);
5. tools/check.py (dump hash, tests, translation batches), check_phase6.py (lint, reviews, story pass, pictures);
6. every line of docs/polish.md is ticked.
"""
import re
import struct
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]

import build as builder  # noqa: E402
import check_phase6  # noqa: E402
import compose  # noqa: E402
import far  # noqa: E402
import gfx  # noqa: E402
import insert  # noqa: E402
import tbl  # noqa: E402
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
OLD = ROOT / "work/disc/tree"
NEW = ROOT / "build" / builder.OUT_NAME / "tree"
EXE_LOAD, MG_LOAD = 0x8000F800, 0x80120000
TEXT_FILES = [insert.EXE, "MG.FAR", "SCENARIO.FAR", "GRAPH.FAR"]
CODES = re.compile(r"&\d{3}|%[sd]|/P")  # <n (letter size) is the build's to choose: D20


def string_spans(docs):
    """Where the inserter may write for the strings of the program or of one minigame member."""
    codec = tbl.Table.load(ROOT / "tbl" / "jp.tbl")
    for doc in docs:
        for e in doc["entries"]:
            off = int(e["off"], 16)
            yield off, off + len(codec.encode(e["jp"])) + 1
            yield from ((int(x, 16), int(x, 16) + 4) for x in e["u32_ptrs"])
            yield from ((int(x, 16), int(x, 16) + 2) for lui, low, _ in e["code_refs"] for x in (lui, low))


def outside(old, new, spans, label):
    if len(old) != len(new):
        return [f"{label}: size {len(old)} -> {len(new)}"]
    allowed = bytearray(len(old))
    for lo, hi in spans:
        allowed[lo:hi] = b"\1" * len(allowed[lo:hi])
    bad = [i for i, (a, b) in enumerate(zip(old, new)) if a != b and not allowed[i]]
    return [f"{label}: {len(bad)} bytes written outside the allowed ranges, first at {bad[0]:#x}"] if bad else []


def ranges():
    out = {}
    for line in (ROOT / "docs/write-ranges.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        name, lo, hi, _ = line.split("\t")
        base = EXE_LOAD if name == insert.EXE else MG_LOAD
        out.setdefault(name, []).append((int(lo, 16) - base, int(hi, 16) - base))
    return out


def script_shape(data):
    """A script without its message texts: every other instruction, jumps as the number of the instruction they reach."""
    at, pos, found = {}, 0, []
    while pos < len(data):
        at[pos] = len(found)
        found.append(pos)
        pos += data[pos + 1]
    at[pos] = len(found)
    shape = []
    for pos in found:
        op, length = data[pos], data[pos + 1]
        body = bytearray(data[pos:pos + length])
        targets = []
        for field in insert.jump_fields(data, pos):
            targets.append(at.get(pos + struct.unpack_from("<h", data, pos + field)[0]))
            body[field:field + 2] = b"\0\0"
        shape.append((op,) if op == 0xFF else (bytes(body), tuple(targets)))
    return shape


def writes():
    docs = {}
    for doc in insert.load_docs():
        docs.setdefault(doc["source"], []).append(doc)
    names = sorted(p.relative_to(OLD).as_posix() for p in OLD.rglob("*") if p.is_file())
    if names != sorted(p.relative_to(NEW).as_posix() for p in NEW.rglob("*") if p.is_file()):
        return ["the built disc does not hold the same files as the dump"]
    pictures = {}
    for image in check_phase6.handled():
        archive, _, member = image.partition("/")
        pictures.setdefault(f"{archive}.FAR", set()).add(int(re.match(r"\d+", member)[0]))
    members = {
        "SCENARIO.FAR": {d["entry"] for d in docs["SCENARIO.FAR"]},
        "GRAPH.FAR": {4, 5} | {d["entry"] for d in docs["GRAPH.FAR"]} | pictures.pop("GRAPH.FAR", set()),
        "MG.FAR": {0, 1, 2, 3},
    }
    for name, found in pictures.items():
        members[name] = members.get(name, set()) | found
    members["MG2.FAR"] = members.get("MG2.FAR", set()) | {0}  # gfx.mastery_card: the Full Mastery rank card
    allowed = ranges()
    bad = []
    for name in names:
        old, new = (OLD / name).read_bytes(), (NEW / name).read_bytes()
        if old == new:
            continue
        if name == insert.EXE:
            bad += outside(old, new, [*allowed[name], *string_spans(docs[name])], name)
        elif name in members:
            was, now = far.read(OLD / name), far.read(NEW / name)
            if len(was) != len(now):
                bad.append(f"{name}: {len(was)} members -> {len(now)}")
                continue
            changed = [i for i, (a, b) in enumerate(zip(was, now)) if a != b]
            bad += [f"{name}:{i}: changed, but holds no text or redrawn picture" for i in changed if i not in members[name]]
            if name == "MG.FAR":
                for i in changed:
                    spans = [*allowed.get(f"{name}:{i}", []), *string_spans(d for d in docs[name] if d["entry"] == i)]
                    bad += outside(was[i], now[i], spans, f"{name}:{i}")
            if name == "SCENARIO.FAR":
                bad += [f"{name}:{i}: an instruction or jump other than a message changed" for i in changed
                        if script_shape(was[i]) != script_shape(now[i])]
        else:
            bad.append(f"{name}: the patch should not touch this file")
    return bad


def codes():
    bad = []
    for doc in insert.load_docs():
        for e in doc["entries"]:
            if e["status"] == "data" or not (built := compose.compose(e)):
                continue
            was, now = Counter(CODES.findall(e["jp"])), Counter(CODES.findall(built))
            if re.search(r"[^/]P$", e["jp"]):  # two messages in the original lost the slash of their /P
                was["/P"] += 1
            if was != now:
                bad.append(f"{e['id']}: codes {dict(was)} -> {dict(now)}")
    return bad


def japanese():
    bad = []
    for name in TEXT_FILES:
        r = subprocess.run(PY + [str(Path(SKILL) / "scripts/jp_left.py"), str(NEW / name), "--orig", str(OLD / name), "--sjis",
                                 *(["--known", "docs/jp-known.txt"] if name == insert.EXE else [])],
                           cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            bad.append(f"{name}: " + (r.stdout + r.stderr)[-800:])
    return bad


def script(path):
    r = subprocess.run(PY + [path], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return [] if r.returncode == 0 else [f"exit {r.returncode}: " + (r.stdout + r.stderr)[-2000:]]


def polish():
    lines = (ROOT / "docs/polish.md").read_text(encoding="utf-8-sig").splitlines()
    return [line for line in lines if line.lstrip().startswith("- [ ]")]


def main():
    builder.build(text=False)  # False: the English of script/ (None would be the unpatched disc)
    failed = (OLD / "SCENARIO.FAR").read_bytes() == (NEW / "SCENARIO.FAR").read_bytes()
    if failed:
        print("FAIL: build\n  the built scripts are the Japanese ones")
    steps = {"writes": writes, "control codes": codes, "Japanese left": japanese,
             "tests and batches": lambda: script("tools/check.py"),
             "lint, reviews, story pass, pictures": lambda: script("tools/check_phase6.py"), "polish": polish}
    for name, step in steps.items():
        bad = step()
        print(f"{'FAIL' if bad else 'ok'}: {name}", *bad[:20], sep="\n  ", flush=True)
        failed |= bool(bad)
    print("phase 7: " + ("FAILED" if failed else "ok"))
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())

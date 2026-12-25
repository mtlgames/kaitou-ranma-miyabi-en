"""Script text as plain reading copy, one line per message, repeats of an earlier message left out.

    python -X utf8 tools/story_dump.py 0-52 --out work/tl/story/a.txt        # scenario scripts 0 to 52
    python -X utf8 tools/story_dump.py graph:27-35 --out work/tl/story/g.txt # GRAPH.FAR tables
    ... --en                                                                # the English under each line
"""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def files(spec):
    kind, _, span = spec.rpartition(":")
    first, _, last = span.partition("-")
    kind, stem = (kind, kind) if kind else ("scenario", "scn")
    for n in range(int(first), int(last or first) + 1):
        path = ROOT / "script" / kind / f"{stem}_{n:03d}.json"
        if path.exists():
            yield path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--en", action="store_true")
    args = ap.parse_args()
    seen, out = set(), []
    for spec in args.spec:
        for path in files(spec):
            out.append(f"## {path.stem}")
            skipped = 0
            for e in json.loads(path.read_text(encoding="utf-8"))["entries"]:
                if e["jp"] in seen and len(e["jp"]) > 12:
                    skipped += 1
                    continue
                seen.add(e["jp"])
                text = re.sub(r"＜[^＞]*＞|#\d|/P|&\d{3}|<\d", "", e["jp"])
                sep = " | " if e.get("box", "").startswith("choice") else ""
                text = sep.join(x for x in text.split("/N") if x)
                out.append(f"{e['id'].split(':')[-1]} {e.get('speaker', '')}: {text}")
                if args.en and e["en"]:
                    out.append(f"    {e['en']}")
            if skipped:
                out.append(f"({skipped} messages repeated from earlier left out)")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(out)} lines, {args.out.stat().st_size} bytes to {args.out}")


if __name__ == "__main__":
    main()

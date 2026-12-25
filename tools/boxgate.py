"""Box gate on the English: the skill's boxes.py over every string as drawn and docs/boxes.tsv.

usage: python -X utf8 tools/boxgate.py

Every box is VWF ("px"), so boxes.py checks that each text group has a measured box with its shot; the pixel widths
are batches.py lint's. Needs the shots in work/qa/shots (tools/box_shots.py).
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))

import boxgroups  # noqa: E402
import compose  # noqa: E402
import entext  # noqa: E402
import insert  # noqa: E402
from skill import SKILL  # noqa: E402


def drawn(text):
    """The lines of a string as the box shows them, as boxes.py reads them."""
    return "\\n".join(re.sub(entext.CONTROL, "", line).replace("%s", "Shinjuro Tateoka") for line in entext.lines(text))


def main():
    rows = []
    for doc in insert.load_docs():
        for e in doc["entries"]:
            if e["status"] == "data":
                continue
            rows.append("\t".join([e["id"], boxgroups.group(e), drawn(e["jp"]), drawn(compose.compose(e) or "")]))
    path = ROOT / "work" / "boxes_en.tsv"
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    cmd = [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/boxes.py"), str(path), "docs/boxes.tsv"]
    return subprocess.run(cmd, cwd=ROOT, stdin=subprocess.DEVNULL).returncode


if __name__ == "__main__":
    sys.exit(main())

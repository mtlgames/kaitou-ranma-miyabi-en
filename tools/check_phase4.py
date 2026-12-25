"""Phase 4 done-when: tbl/jp.tbl + script/ JSON extracted, byte-exact roundtrip and coverage verified.

usage: python -X utf8 tools/check_phase4.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.append(str(ROOT / "tools"))

import build as builder  # noqa: E402
import check_rom  # noqa: E402
import extract  # noqa: E402


def main():
    check_rom.check()
    assert (ROOT / "tbl" / "jp.tbl").is_file(), "missing tbl/jp.tbl"
    assert (ROOT / "script" / "exe" / "exe.json").is_file(), "missing script/exe/exe.json"
    tree = ROOT / "work" / "disc" / "tree"
    if not (tree / "SCENARIO.FAR").is_file():
        builder.unpack_disc(builder.orig_cue(), ROOT / "work" / "disc")
    s = extract.verify(tree)
    r = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "tests/test_extract.py"], cwd=ROOT)
    if r.returncode:
        return r.returncode
    total = s["scenario_messages"] + s["graph_strings"] + s["mg_strings"] + s["exe_strings"]
    print(f"phase 4 ok: {total} strings roundtripped and covered")
    return 0


if __name__ == "__main__":
    sys.exit(main())

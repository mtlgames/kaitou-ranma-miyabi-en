"""Phase 8 done-when: QA in the emulator (smoke, visual QA gate, text coverage, box gate, inkbox alignment).

usage: python -X utf8 tools/check_phase8.py

1. boots build/kaitou_ranma_miyabi_en.cue with emu.py --smoke;
2. qa_gate.py check work/qa/manifest.tsv work/qa/verdicts (every tour sheet has a current ok/fixed verdict);
3. textcover.py work/qa/cover build/strings.tsv --waive docs/text_unshown.tsv (0 unshown non-waived strings);
4. tools/boxgate.py (every text group has a measured box with a shot);
5. inkbox.py on centred menu boxes (title_menu, dojo_menu).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))

from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
SCRIPTS = Path(SKILL) / "scripts"


def run(name, cmd):
    r = subprocess.run(PY + [str(c) for c in cmd], cwd=ROOT, stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    ok = r.returncode == 0
    detail = "" if ok else "\n  " + "\n  ".join((r.stdout + r.stderr).strip().splitlines()[-15:])
    print(f"{'ok' if ok else 'FAIL'}: {name}{detail}", flush=True)
    return ok


def main():
    checks = [
        ("smoke", [SCRIPTS / "emu.py", "build/kaitou_ranma_miyabi_en.cue", "--out", "work/qa/smoke_p8",
                   "--route", "tools/routes/boot.txt", "--smoke"]),
        ("visual QA gate", [SCRIPTS / "qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts"]),
        ("text coverage", [SCRIPTS / "textcover.py", "work/qa/cover", "build/strings.tsv",
                           "--waive", "docs/text_unshown.tsv"]),
        ("box gate", ["tools/boxgate.py"]),
        ("inkbox title_menu", [SCRIPTS / "inkbox.py", "work/qa/tour/title_menu.png",
                               "68,125,64,16", "68,141,64,16", "--tol", "2"]),
        ("inkbox title_menu New Game", [SCRIPTS / "inkbox.py", "work/qa/tour/title_menu.png",
                                        "68,108,64,16", "--ink", "0,0,0", "--diff", "60", "--tol", "2"]),
        ("inkbox dojo_menu", [SCRIPTS / "inkbox.py", "work/qa/tour/dojo_menu.png",
                              "125,73,70,16", "125,89,70,16", "81,139,46,13", "--tol", "2"]),
    ]
    failed = sum(not run(name, cmd) for name, cmd in checks)
    print("phase 8: " + (f"FAILED ({failed})" if failed else "ok"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

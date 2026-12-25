"""One-command check: every test plus the translation lint. The pre-commit hook runs this.

    python -X utf8 tools/check.py

Exits non-zero on the first failing step. Steps whose inputs don't exist yet (no tests/, no
script/, no box shots) are skipped with a note, so the check stays green through the early phases.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(label, cmd):
    print(f"== {label}: {' '.join(cmd)}", flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode:
        sys.exit(f"check failed: {label} (exit {r.returncode})")


def main():
    py = [sys.executable, "-X", "utf8"]
    run("rom", py + ["tools/check_rom.py"])
    if os.path.isdir(os.path.join(ROOT, "tests")):
        run("tests", py + ["-m", "pytest", "-q", "tests"])
    else:
        print("== tests: none yet (tests/ missing)")
    if os.path.isdir(os.path.join(ROOT, "script")):
        run("lint", py + ["tools/batches.py", "lint"])
        if os.path.isdir(os.path.join(ROOT, "work", "qa", "shots")):
            run("boxes", py + ["tools/boxgate.py"])
        else:
            print("== boxes: no shots yet (tools/box_shots.py)")
    else:
        print("== lint: no script yet (script/ missing)")
    print("check: ok")


if __name__ == "__main__":
    main()

"""Phase 0 check: the skill's doctor with the guard canary and a boot smoke of the original disc.

    python -X utf8 tools/check_phase0.py

The harness runs checks without a POSIX shell, so "$(python tools/skill.py)" can't appear in
docs/status.json. The smoke string still can: doctor.py runs it with git's sh.
"""
import os
import subprocess
import sys

from skill import SCRIPTS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SMOKE = ('python -X utf8 "$(python tools/skill.py)/scripts/emu.py" "rom/Kaitou Ranma Miyabi (Japan).cue" '
         '--out work/qa/smoke --route tools/routes/boot.txt --smoke')

sys.exit(subprocess.run([sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "doctor.py"), ".",
                         "--guard", "--smoke", SMOKE], cwd=ROOT).returncode)

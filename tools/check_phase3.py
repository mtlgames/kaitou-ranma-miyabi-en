"""Phase 3 done-when: identity build unpacks and repacks the disc byte-identically to both tracks.

usage: python -X utf8 tools/check_phase3.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.append(str(ROOT / "tools"))

import build as builder  # noqa: E402
import check_rom  # noqa: E402


def main():
    check_rom.check()
    cue, bin_path = builder.build(verify=True)
    assert cue.is_file() and bin_path.is_file(), "build outputs missing"
    # Fresh unpack -> repack test in an isolated temp dir.
    r = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "tests/test_identity.py"], cwd=ROOT)
    if r.returncode:
        return r.returncode
    print(f"phase 3 ok: {cue.name} byte-identical ({bin_path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

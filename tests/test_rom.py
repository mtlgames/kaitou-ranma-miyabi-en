"""The dump in rom/ matches rom.sha1 (every disc file)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_rom_hashes():
    r = subprocess.run([sys.executable, "-X", "utf8", "tools/check_rom.py"], cwd=ROOT, stdin=subprocess.DEVNULL,
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr

"""Split the one-file English build back into the dump's two tracks, then smoke-boot that set.

    python -X utf8 tools/split_tracks.py

The release patches Track 1 only: the player keeps their own Track 2 (CD audio) and .cue. This writes
build/split/ with the patched Track 1, the original Track 2 and .cue (what a player ends up with), fails unless the
build's audio part is byte-identical to Track 2, and boots the set.
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

from skill import SKILL  # noqa: E402

BUILT = ROOT / "build/kaitou_ranma_miyabi_en.bin"
NAME = "Kaitou Ranma Miyabi (Japan)"
OUT = ROOT / "build/split"


def main():
    audio = ROOT / "rom" / f"{NAME} (Track 2).bin"
    data_size = BUILT.stat().st_size - audio.stat().st_size
    OUT.mkdir(parents=True, exist_ok=True)
    with open(BUILT, "rb") as src, open(OUT / f"{NAME} (Track 1).bin", "wb") as out:
        left = data_size
        while left:
            chunk = src.read(min(left, 1 << 24))
            out.write(chunk)
            left -= len(chunk)
        if src.read() != audio.read_bytes():
            sys.exit("the build's audio track differs from the dump's Track 2: patching Track 1 alone is not enough")
    for name in (f"{NAME} (Track 2).bin", f"{NAME}.cue"):
        shutil.copy(ROOT / "rom" / name, OUT / name)
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), str(OUT / f"{NAME}.cue"),
                        "--out", "work/qa/release-smoke", "--route", "tools/routes/boot.txt", "--smoke"],
                       cwd=ROOT, stdin=subprocess.DEVNULL)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())

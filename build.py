"""Build the Kaitou Ranma Miyabi (PS1) disc image.

    python -X utf8 build.py              # -> build/kaitou_ranma_miyabi_en.{bin,cue}
    python -X utf8 build.py --fresh      # re-extract clean dump before building
    python -X utf8 build.py --verify     # verify output matches original Track 1 + Track 2 SHA-1

Checks the dump in rom/ against rom.sha1 first. Currently an identity build (no patches yet);
later phases patch staged files in build/disc/tree/ before repacking with mkpsxiso.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))

import check_rom  # noqa: E402

OUT_NAME = "kaitou_ranma_miyabi_en"
CLEAN_DIR = ROOT / "work" / "disc"
STAGE_DIR = ROOT / "build" / "disc"
BUILD_DIR = ROOT / "build"


def find_tool(pattern):
    hits = sorted(p for p in (ROOT / "tools" / "mkpsxiso").rglob(pattern) if p.is_file())
    if not hits:
        sys.exit(f"missing {pattern} under tools/mkpsxiso/")
    return hits[0]


def orig_cue():
    cues = sorted((ROOT / "rom").glob("*.cue"))
    if not cues:
        sys.exit("missing .cue file in rom/")
    return cues[0]


def expected_tracks(listing=ROOT / "rom.sha1"):
    """Return list of (path, sha1, size) for each .bin listed in rom.sha1, in track order."""
    tracks = []
    for line in listing.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        sha1, name = line.split(None, 1)
        rel = name.strip().lstrip("*")
        if rel.lower().endswith(".bin"):
            p = ROOT / rel
            tracks.append((p, sha1.lower(), p.stat().st_size))
    if not tracks:
        sys.exit("no .bin entries found in rom.sha1")
    return tracks


def unpack_disc(cue, dest_dir):
    """Extract cue into dest_dir/tree with manifest dest_dir/layout.xml.

    Runs dumpsxiso with cwd=dest_dir and relative -x tree so layout.xml never embeds an
    absolute path (which would silently repack the wrong tree later).
    """
    dumpsxiso = find_tool("dumpsxiso*")
    if dest_dir.exists():
        shutil.rmtree(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    cmd = [str(dumpsxiso), "-x", "tree", "-s", "layout.xml", str(Path(cue).resolve())]
    r = subprocess.run(cmd, cwd=dest_dir, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"dumpsxiso failed (exit {r.returncode}):\n{r.stdout}{r.stderr}")
    return dest_dir / "layout.xml"


def stage_tree(clean_dir, stage_dir):
    """Hardlink (or copy) clean_dir/tree into stage_dir/tree so patching never edits the dump."""
    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    (stage_dir / "tree").mkdir(parents=True, exist_ok=True)
    src_tree = clean_dir / "tree"
    dst_tree = stage_dir / "tree"
    for src in src_tree.rglob("*"):
        rel = src.relative_to(src_tree)
        dst = dst_tree / rel
        if src.is_dir():
            dst.mkdir(parents=True, exist_ok=True)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(src, dst)
            except OSError:
                shutil.copy2(src, dst)
    layout = stage_dir / "layout.xml"
    shutil.copy2(clean_dir / "layout.xml", layout)
    return layout


def pack_disc(layout_xml, out_bin, out_cue):
    """Build out_bin + out_cue from layout_xml using mkpsxiso."""
    mkpsxiso = find_tool("mkpsxiso*")
    out_bin = Path(out_bin).resolve()
    out_cue = Path(out_cue).resolve()
    out_bin.parent.mkdir(parents=True, exist_ok=True)
    cmd = [str(mkpsxiso), "-y", "-o", str(out_bin), "-c", str(out_cue), str(Path(layout_xml).resolve())]
    r = subprocess.run(cmd, cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"mkpsxiso failed (exit {r.returncode}):\n{r.stdout}{r.stderr}")


def hash_slice(f, size):
    h = hashlib.sha1()
    rem = size
    while rem > 0:
        chunk = f.read(min(rem, 1 << 20))
        if not chunk:
            raise ValueError(f"unexpected EOF, {rem} bytes short")
        h.update(chunk)
        rem -= len(chunk)
    return h.hexdigest()


def verify_identity(bin_path, tracks=None):
    """Verify a combined single-.bin image is byte-identical to all original tracks in order."""
    if tracks is None:
        tracks = expected_tracks()
    bin_path = Path(bin_path)
    want_total = sum(size for _, _, size in tracks)
    got_total = bin_path.stat().st_size
    if got_total != want_total:
        raise AssertionError(f"size mismatch: got {got_total}, expected {want_total}")
    with open(bin_path, "rb") as f:
        for i, (orig, want_sha1, size) in enumerate(tracks, 1):
            got_sha1 = hash_slice(f, size)
            if got_sha1 != want_sha1:
                raise AssertionError(
                    f"track {i} ({orig.name}) SHA-1 mismatch: got {got_sha1}, expected {want_sha1}"
                )
    return want_total


def build(out_bin=None, out_cue=None, fresh=False, verify=False):
    check_rom.check()
    if out_bin is None:
        out_bin = BUILD_DIR / f"{OUT_NAME}.bin"
    if out_cue is None:
        out_cue = BUILD_DIR / f"{OUT_NAME}.cue"

    if fresh or not (CLEAN_DIR / "layout.xml").is_file() or not (CLEAN_DIR / "tree").is_dir():
        unpack_disc(orig_cue(), CLEAN_DIR)

    layout = stage_tree(CLEAN_DIR, STAGE_DIR)
    # Future phases patch files in STAGE_DIR / "tree" here (unlink before writing to break hardlinks).
    pack_disc(layout, out_bin, out_cue)

    if verify:
        verify_identity(out_bin)
    return Path(out_cue), Path(out_bin)


def main():
    ap = argparse.ArgumentParser(description="Build Kaitou Ranma Miyabi (PS1) disc image")
    ap.add_argument("--fresh", action="store_true", help="re-extract clean disc into work/disc")
    ap.add_argument("--verify", action="store_true", help="verify rebuilt image matches original tracks")
    ap.add_argument("--out-bin", type=Path, default=None)
    ap.add_argument("--out-cue", type=Path, default=None)
    args = ap.parse_args()
    cue, bin_path = build(out_bin=args.out_bin, out_cue=args.out_cue, fresh=args.fresh, verify=args.verify)
    print(f"built {cue} ({bin_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()

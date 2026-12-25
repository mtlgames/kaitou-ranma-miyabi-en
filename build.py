"""Build the Kaitou Ranma Miyabi (PS1) disc image.

    python -X utf8 build.py              # -> build/kaitou_ranma_miyabi_en.{bin,cue}
    python -X utf8 build.py --fresh      # re-extract clean dump before building
    python -X utf8 build.py --verify     # no patches: output must match original Track 1 + Track 2 SHA-1
    python -X utf8 build.py --marker     # -> build/marker.cue, every string shows its id at full box width

Checks the dump in rom/ against rom.sha1 first, patches the staged files in build/<name>/tree/ (tools/insert.py),
then repacks with mkpsxiso.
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
import compose  # noqa: E402
import gfx  # noqa: E402
import insert  # noqa: E402
import marker  # noqa: E402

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


def build(out_bin=None, out_cue=None, fresh=False, verify=False, text=None):
    """text: None = no patches (identity), False = the English in script/, or a function entry -> text."""
    check_rom.check()
    if out_bin is None:
        out_bin = BUILD_DIR / f"{OUT_NAME}.bin"
    if out_cue is None:
        out_cue = BUILD_DIR / f"{OUT_NAME}.cue"

    if fresh or not (CLEAN_DIR / "layout.xml").is_file() or not (CLEAN_DIR / "tree").is_dir():
        unpack_disc(orig_cue(), CLEAN_DIR)

    stage = STAGE_DIR.with_name(Path(out_bin).stem)  # one per output, so two builds don't share a tree
    layout = stage_tree(CLEAN_DIR, stage)
    if text is not None:
        info = insert.patch_tree(stage / "tree", stage / "asm", text or None)
        print(f"text: {info['strings']} strings, font and string pool {info['pool']} of {0x8000} bytes")
        print(f"graphics: {gfx.patch_tree(stage / 'tree')} images redrawn")
    pack_disc(layout, out_bin, out_cue)

    if verify:
        verify_identity(out_bin)
    return Path(out_cue), Path(out_bin)


def override_text(spec):
    """--set ID=TEXT (repeatable): show single strings with other text, codes included; the rest keeps its English."""
    pairs = dict(s.split("=", 1) for s in spec)
    return lambda entry: pairs.get(entry["id"]) or compose.compose(entry)


def main():
    ap = argparse.ArgumentParser(description="Build Kaitou Ranma Miyabi (PS1) disc image")
    ap.add_argument("--fresh", action="store_true", help="re-extract clean disc into work/disc")
    ap.add_argument("--verify", action="store_true", help="identity build: no patches, output must match the dump")
    ap.add_argument("--marker", action="store_true", help="every string shows its id at full box width (build/marker.cue)")
    ap.add_argument("--set", action="append", default=[], metavar="ID=TEXT", help="override single strings (QA)")
    ap.add_argument("--out-bin", type=Path, default=None)
    ap.add_argument("--out-cue", type=Path, default=None)
    args = ap.parse_args()
    if args.verify and (args.marker or args.set):
        ap.error("--verify is the build without patches")
    text = None if args.verify else override_text(args.set) if args.set else False
    if args.marker:
        text = marker.marker
        args.out_bin = args.out_bin or BUILD_DIR / "marker.bin"
        args.out_cue = args.out_cue or args.out_bin.with_suffix(".cue")
    cue, bin_path = build(out_bin=args.out_bin, out_cue=args.out_cue, fresh=args.fresh, verify=args.verify, text=text)
    print(f"built {cue} ({bin_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()

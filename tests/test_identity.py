"""Phase 3 identity build test: unpack the original disc fresh, repack with no edits, and verify
every track slice in the rebuilt image is byte-identical to rom.sha1."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import build as builder  # noqa: E402


def test_identity_build(tmp_path):
    layout = builder.unpack_disc(builder.orig_cue(), tmp_path / "disc")
    out_bin = tmp_path / "out.bin"
    out_cue = tmp_path / "out.cue"
    builder.pack_disc(layout, out_bin, out_cue)

    tracks = builder.expected_tracks()
    total = builder.verify_identity(out_bin, tracks)
    assert total == sum(size for _, _, size in tracks)

    cue_text = out_cue.read_text(encoding="utf-8")
    assert 'FILE "out.bin" BINARY' in cue_text
    assert "TRACK 01 MODE2/2352" in cue_text
    assert "TRACK 02 AUDIO" in cue_text

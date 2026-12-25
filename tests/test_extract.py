"""Phase 4 extraction tests: roundtrip encoding, pointer integrity, coverage, and no-clobber."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.append(str(ROOT / "tools"))

import build as builder  # noqa: E402
import extract  # noqa: E402
import far  # noqa: E402
import tbl  # noqa: E402


@pytest.fixture(scope="module")
def disc_tree():
    tree = ROOT / "work" / "disc" / "tree"
    if not (tree / "SCENARIO.FAR").is_file():
        builder.unpack_disc(builder.orig_cue(), ROOT / "work" / "disc")
    return tree


def test_tbl_loads_and_has_no_duplicates():
    codec = tbl.Table.load(ROOT / "tbl" / "jp.tbl")
    assert len(codec.dec) == len(codec.enc) >= 1900
    assert codec.encode(codec.decode(b"Hello /N#0", length=10)[0]) == b"Hello /N#0"
    sample = "快刀乱麻　雅".encode("cp932")
    decoded, used = codec.decode(sample, length=len(sample))
    assert used == len(sample) and decoded == "快刀乱麻　雅"
    assert codec.encode(decoded) == sample


def test_full_extract_roundtrip_and_coverage(disc_tree):
    s = extract.verify(disc_tree)
    assert s["scenario_scripts"] == 317
    assert s["scenario_messages"] == 11257
    assert s["scenario_empty_ff"] == 352
    assert s["scenario_bytes"] == 1062170
    assert s["graph_entries"] == 11
    assert s["graph_strings"] == 1301
    assert s["mg_strings"] == 171
    assert s["exe_strings"] == 267
    assert s["mg2_nonzero_entries"] == 19


def test_mg2_far_mid_zero_slots(disc_tree):
    raw = (disc_tree / "MG2.FAR").read_bytes()
    slots = far.slot_entries(raw)
    indices = [i for i, _, _ in slots]
    assert indices[:3] == [0, 1, 2]
    assert indices[3:] == list(range(14, 30))
    assert len(far.read(disc_tree / "MG2.FAR")) == 19


def test_dump_refuses_to_clobber_english(tmp_path, monkeypatch):
    target = tmp_path / "sample.json"
    doc = {"entries": [{"id": "a", "jp": "てすと", "en": "Test"}]}
    target.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(SystemExit):
        extract._write_json(target, {"entries": [{"id": "a", "jp": "てすと", "en": ""}]}, force=False)
    extract._write_json(target, {"entries": [{"id": "a", "jp": "てすと", "en": ""}]}, force=True)
    assert json.loads(target.read_text(encoding="utf-8"))["entries"][0]["en"] == ""


def test_script_files_all_have_valid_schema():
    files = list((ROOT / "script").rglob("*.json"))
    assert len(files) == 317 + 11 + 4 + 1
    seen = set()
    for p in files:
        doc = json.loads(p.read_text(encoding="utf-8"))
        for e in doc["entries"]:
            assert e["id"] not in seen, f"duplicate id {e['id']}"
            seen.add(e["id"])
            assert "jp" in e and "en" in e and e["status"] in ("todo", "data", "done")
    assert len(seen) == 11257 + 1301 + 171 + 267

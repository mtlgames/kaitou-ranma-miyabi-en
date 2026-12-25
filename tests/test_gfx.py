"""The picture redraws: codecs, tables and the menu sprite table."""
import random
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import far  # noqa: E402
import gfx  # noqa: E402
import gfxdump  # noqa: E402
import lz  # noqa: E402

TREE = ROOT / "work" / "disc" / "tree"


def sample(n, seed):
    rng = random.Random(seed)
    out = bytearray()
    while len(out) < n:
        out += out[-rng.randrange(1, 200):][:rng.randrange(1, 60)] if out and rng.random() < 0.6 else rng.randbytes(rng.randrange(1, 20))
    return bytes(out[:n])


@pytest.mark.parametrize("n", [2, 40, 6000])
def test_word_stream_roundtrip(n):
    raw = sample(n, n)
    assert lz.decompress_words(lz.compress_words(raw)) == raw


@pytest.mark.parametrize("archive", ["MG0", "MG9"])
def test_minigame_streams_recompress(archive):
    raw = next(raw for raw, how in map(gfxdump.unpack, far.read(TREE / f"{archive}.FAR")) if how == "lz2")
    assert lz.decompress_words(lz.compress_words(raw)) == raw


def test_every_row_draws_and_nothing_else_changes():
    """Every group fits its boxes, and each image changes only inside the rectangles its rows name."""
    before = gfx.Disc(TREE)
    for group in gfx.groups():
        disc = gfx.Disc(TREE)
        gfx.apply(disc, group)
        areas = {}
        for r in gfx.rows(gfx.GFX / f"{group}.tsv"):
            for name in r["image"].split():
                areas.setdefault(name, []).extend(gfx.rects(r["clear"]) + gfx.rects(r["box"]))
        for name, rects in areas.items():
            a, b = before.tim(name), disc.tim(name)
            stray = [(x, y) for y in range(a.h) for x in range(a.w)
                     if a.get(x, y) != b.get(x, y) and not any(u <= x < u + w and v <= y < v + h for u, v, w, h in rects)]
            assert not stray, (group, name, stray[:5])


def test_menu_sprites_do_not_overlap():
    disc = gfx.Disc(TREE)
    for group in gfx.groups():
        gfx.apply(disc, group)
    gfx.pack_sprites(disc)
    table = disc.node("GRAPH", gfx.SPRITE_TABLE).blob
    assert len(table) <= gfx.TABLE_ROOM
    taken = {}
    for r in gfx.rows(gfx.GFX / "sprites.tsv"):
        w, h, _, page, u, v, _, _ = struct.unpack_from("<8H", table, 16 * int(r["id"]))
        for sheet in r["sheets"].split():
            assert page == gfx.PAGE[sheet]
            for y in range(v, v + h):
                for x in range(u, u + w):
                    assert taken.setdefault((sheet, x, y), r["id"]) == r["id"]

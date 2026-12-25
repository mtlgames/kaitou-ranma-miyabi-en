"""English text codec and font for the patched text engine (asm/text.asm, docs/re/engine.md).

One byte per letter. Printable ASCII is itself, except / # & < (the engine's control characters): those and the
symbols in EXTRA use the codes 0x01-0x1F. Control codes are written in the script exactly as in the Japanese:
/N line, /P end of message, #0..#9 colour, <1..<8 size, &060 pause. A / # < & that does not start one of those is a
plain character. The full-width ＜ ＞ of a speaker tag stay Shift-JIS (code tests for them) but draw narrow.
"""
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "fonts" / "ark12.txt"
CELL_W, CELL_H, TOP = 16, 15, 2  # the 12-row font sits 2 rows down in the engine's 16x15 cell

CONTROL = re.compile(r"/[NP]|#[0-9]|<[1-8]|&[0-9]{3}")
EXTRA = "/#&<“”‘’…–—é·×○△□→←↑↓♥★♪"  # codes 0x01, 0x02, ...
TAGS = {"＜": b"\x81\x83", "＞": b"\x81\x84"}
TAG_ADVANCE = 6  # asm/text.asm draws 0x8180-0x8187 this wide
WIDE_ADVANCE = 16

CODES = {chr(c): c for c in range(0x20, 0x7F) if chr(c) not in "/#&<"}
CODES.update({c: i for i, c in enumerate(EXTRA, 1)})


class EncodeError(ValueError):
    pass


def tokens(text):
    """Split into ("ctl", code) and ("chr", character)."""
    pos = 0
    while pos < len(text):
        m = CONTROL.match(text, pos)
        if m:
            yield "ctl", m.group()
            pos = m.end()
        else:
            yield "chr", text[pos]
            pos += 1


def encode(text, japanese=False):
    """Bytes of an English string. japanese=True also lets Shift-JIS characters through (mixed test strings)."""
    out = bytearray()
    for kind, tok in tokens(text):
        if kind == "ctl":
            out += tok.encode("ascii")
        elif tok in CODES:
            out.append(CODES[tok])
        elif tok in TAGS:
            out += TAGS[tok]
        elif japanese:
            out += tok.encode("cp932")
        else:
            raise EncodeError(f"no glyph for {tok!r} (U+{ord(tok):04X}) in {text!r}")
    return bytes(out)


@lru_cache(None)
def glyphs():
    """{char: (advance, [row strings])} from the baked sheet."""
    out, cur = {}, None
    for line in FONT.read_text(encoding="utf-8").splitlines():
        if line.startswith("= "):
            char, adv = line[2], int(line[4:])
            cur = []
            out[char] = (adv, cur)
        else:
            cur.append(line)
    return out


def advance(char):
    if char in TAGS:
        return TAG_ADVANCE
    if char in CODES:
        return glyphs()[char][0]
    return WIDE_ADVANCE


def width(line):
    """Pixels one line takes (control codes are free; <n scales what follows)."""
    total, scale = 0, 1
    for kind, tok in tokens(line):
        if kind == "chr":
            total += advance(tok) * scale
        elif tok[0] == "<":
            scale = int(tok[1])
    return total


def lines(text):
    """The drawn lines of a string: split at /N, end code and trailing break dropped."""
    body = re.sub(r"/P$", "", text)
    out = body.split("/N")
    if len(out) > 1 and not re.sub(CONTROL, "", out[-1]):
        out.pop()
    return out


def bitmap(char):
    """The 30 bytes of one glyph: 15 rows of 16 pixels, leftmost pixel in the first byte's top bit."""
    out = bytearray(CELL_H * 2)
    for y, row in enumerate(glyphs()[char][1]):
        bits = 0
        for x, dot in enumerate(row):
            if dot == "#":
                bits |= 0x8000 >> x
        out[2 * (TOP + y):2 * (TOP + y) + 2] = bits.to_bytes(2, "big")
    return bytes(out)


def width_table():
    """128 bytes: advance of every one-byte code."""
    out = bytearray([6]) * 128
    for char, code in CODES.items():
        out[code] = glyphs()[char][0]
    return bytes(out)

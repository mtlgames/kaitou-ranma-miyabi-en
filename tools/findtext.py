"""Find English text in a screenshot by its glyph pixels: proof that a line was drawn, whole and with this font."""
import numpy as np
from PIL import Image

import entext


def load(path):
    """A frame as one integer per pixel, at the game's 320 pixels per line."""
    img = Image.open(path).convert("RGB")
    if img.width == 640:
        img = img.resize((320, 240), Image.NEAREST)
    a = np.asarray(img).astype(np.int32)
    return a[..., 0] << 16 | a[..., 1] << 8 | a[..., 2]


def mask(text):
    """The drawn line as a boolean array of 15 rows."""
    out = np.zeros((entext.CELL_H, entext.width(text) + entext.CELL_W), bool)
    x = 0
    for kind, tok in entext.tokens(text):
        if kind != "chr":
            continue
        if tok != " ":
            char = {"＜": "<", "＞": ">"}.get(tok, tok)
            rows = np.frombuffer(entext.bitmap(char), np.uint8).reshape(entext.CELL_H, 2)
            out[:, x:x + 16] |= np.unpackbits(rows, axis=1).astype(bool)
        x += entext.advance(tok)
    return out[:, :entext.width(text)]


def find(frame, text):
    """[(x, y)] of every place where all ink pixels of the line share one colour and the pixels between them don't.
    y is the top of the 15-row cell."""
    m = mask(text)
    ys, xs = np.nonzero(m)
    h, w = frame.shape[0] - m.shape[0] + 1, frame.shape[1] - m.shape[1] + 1
    if h <= 0 or w <= 0 or not len(ys):
        return []
    first = frame[ys[0]:ys[0] + h, xs[0]:xs[0] + w]
    ok = np.ones((h, w), bool)
    # blank areas pass any test on ink alone, so begin with gaps: a clear pixel right of an ink one differs from it
    gaps = np.argwhere(m[:, :-1] & ~m[:, 1:])
    for y, x in gaps[::max(1, len(gaps) // 12)]:
        ok &= frame[y:y + h, x + 1:x + 1 + w] != first
    top, left = np.nonzero(ok)
    for y, x in zip(ys[1:], xs[1:]):
        keep = frame[top + y, left + x] == first[top, left]
        top, left = top[keep], left[keep]
        if not len(top):
            return []
    out = []
    for y, x in zip(top, left):
        window = frame[y:y + m.shape[0], x:x + m.shape[1]]
        if (window[~m] == first[y, x]).mean() < 0.02:
            out.append((int(x), int(y)))
    return out

"""Redraw the game's lettering in English: reads gfx/*.tsv, changes the images inside the disc tree's archives.

No image is stored in the repo: every picture is made from the player's own disc, by clearing rectangles and drawing text.

    python -X utf8 tools/gfx.py preview GROUP ... [--out work/gfx/en]   PNGs (GROUP.tsv), the original beside each
    python -X utf8 tools/gfx.py list                                    images redrawn, per group
build.py calls patch_tree().

gfx/<group>.tsv, one row per piece of text (tab-separated, # starts a comment line):
  image   name as in docs/re/graphics.tsv, several with spaces when the pictures are the same
  clear   rectangles to empty first, x,y,w,h separated by spaces; "-" for none
  box     x,y,w,h the text is set in (default: the first clear rectangle)
  style   a row of gfx/styles.tsv
  text    the English; " / " starts a new line; empty: only clear; "px:.12.|..": pixels, one palette index each
gfx/styles.tsv:
  style   name
  font    file in fonts/ and size, "PTSansNarrow-Bold.ttf 12"
  ink     palette indices from the faintest edge to full ink "15,14,..,1", or RGB "#ffffff"; in 8-, 16-bit images RGB only
  edge    "-", or an outline: width and colour, "1 #000000" or "1 9"
  paper   what clear leaves: a palette index, "#rrggbb", or "around" (each row takes the colour left of the rectangle);
          or heal the picture under the letters: "rows:1,2,3" (these palette indices take the nearest other pixel of
          their row: wood grain), "dark:90:3" (pixels darker than 90 and 3 px around them: painted backgrounds)
  align   left|center|right and top|middle|bottom, "center middle"; "turn" added: the text runs down the box, turned
          a quarter clockwise
  squeeze narrowest horizontal scale in percent (100: never condensed)
  leading pixels from line to line
gfx/same.tsv: pictures that are on the disc several times; a row for the first draws all of them.
gfx/keep.tsv: surveyed pictures left as they are, with the reason.
gfx/cover.tsv: clear rectangles whose strokes touch other art, compared by eye (tests/test_gfx.py runs rectcover.py on all).
gfx/sprites.tsv: the menu words (docs/re/graphics.md, "Menu sprites"): id, width, sheets, style, text. A centred word
  wider than the Japanese keeps its middle; a left-aligned one starts where the Japanese did, or, in
  style stat, 1 px before (up to 17 px wide: the inside of the badge) or 2 px (wider: over its frame).
"""
import struct
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))

import far  # noqa: E402
import gfxdump  # noqa: E402
import lz  # noqa: E402

GFX = ROOT / "gfx"
SPRITE_TABLE = 4  # GRAPH.FAR entry, loaded to 0x800E0000: 460 records of 8 halfwords: w, h, 1, page, u, v, clut row, 0
FIRST_PAGED = 324  # records before it are on sheet 0000 and hold a palette row where the others hold the page
TABLE_ROOM = 8192  # the four sectors the original file takes; the game loads whole sectors
OUTLINE = 170  # brightness under which a pixel beside a healed area counts as an outline
PAGE = {"0000": 15, "0001": 26, "0002": 14, "0003": 14}  # texture page each sheet is loaded to


class Tim:
    """Pixels of one TIM inside a bytearray, as palette indices or 15-bit colours."""

    def __init__(self, blob, pos):
        self.blob, flags, off = blob, struct.unpack_from("<I", blob, pos + 4)[0], pos + 8
        self.bpp, self.clut = (4, 8, 16, 24)[flags & 7], None
        if flags & 8:
            size, _, _, cw, ch = struct.unpack_from("<IHHHH", blob, off)
            self.clut = struct.unpack_from(f"<{cw * ch}H", blob, off + 12)[:16 if self.bpp == 4 else 256]
            off += size
        _, _, _, w, self.h = struct.unpack_from("<IHHHH", blob, off)
        self.off, self.stride, self.w = off + 12, w * 2, w * 16 // self.bpp

    def get(self, x, y):
        at = self.off + y * self.stride
        if self.bpp == 4:
            return self.blob[at + x // 2] >> 4 * (x & 1) & 15
        if self.bpp == 8:
            return self.blob[at + x]
        return struct.unpack_from("<H", self.blob, at + 2 * x)[0]

    def put(self, x, y, value):
        at = self.off + y * self.stride
        if self.bpp == 4:
            shift = 4 * (x & 1)
            self.blob[at + x // 2] = self.blob[at + x // 2] & ~(15 << shift) & 255 | value << shift
        elif self.bpp == 8:
            self.blob[at + x] = value
        else:
            struct.pack_into("<H", self.blob, at + 2 * x, value)

    def rgb(self, value):
        return gfxdump.colour(value if self.clut is None else self.clut[value])

    def nearest(self, rgb):
        """The pixel value closest to an RGB colour; 0 (see-through) is never chosen."""
        if self.clut is None:
            r, g, b = (min(31, round(c * 31 / 255)) for c in rgb)
            return r | g << 5 | b << 10 or 0x8000
        return _nearest(self.clut, tuple(rgb))

    def image(self):
        out = Image.new("RGB", (self.w, self.h))
        out.putdata([self.rgb(self.get(x, y)) for y in range(self.h) for x in range(self.w)])
        return out


@lru_cache(None)
def _nearest(clut, rgb):
    def off(i):
        return sum((a - b) ** 2 for a, b in zip(gfxdump.colour(clut[i]), rgb))
    return min((i for i in range(len(clut)) if clut[i]), key=off)


class Node:
    """A blob on the way from an archive entry to a TIM: unpacked, changed, packed again."""

    def __init__(self, data):
        self.data, self.how = gfxdump.unpack(data)
        self.blob, self.subs = bytearray(self.data), {}

    def sub(self, i):
        if i not in self.subs:
            self.subs[i] = Node(gfxdump.table(self.data)[i])
        return self.subs[i]

    def pack(self):
        """The changed bytes, or the original stream's when nothing changed."""
        for i, node in self.subs.items():
            new = node.pack()
            if new is None:
                continue
            off, size = struct.unpack_from("<II", self.blob, 8 * i)
            table = gfxdump.table(self.data)
            nxt = struct.unpack_from("<I", self.blob, 8 * i + 8)[0] if i + 1 < len(table) else len(self.blob)
            if off + len(new) > nxt:  # move what follows, sector-aligned as the original
                grow = -(-(off + len(new) - nxt) // far.SECTOR) * far.SECTOR
                self.blob[nxt:nxt] = bytes(grow)
                for k in range(i + 1, len(table)):
                    at, n = struct.unpack_from("<II", self.blob, 8 * k)
                    struct.pack_into("<II", self.blob, 8 * k, at + grow, n)
            self.blob[off:off + len(new)] = new
            struct.pack_into("<I", self.blob, 8 * i + 4, len(new))
        if self.blob == self.data:
            return None
        raw = bytes(self.blob)
        return {"lz": lz.compress, "lz2": lz.compress_words, "": bytes}[self.how](raw)


class Disc:
    """The archives of a tree, opened as needed."""

    def __init__(self, tree):
        self.tree, self.entries = Path(tree), {}

    def node(self, archive, slot):
        key = archive, slot
        if key not in self.entries:
            data = (self.tree / f"{archive}.FAR").read_bytes()
            index = [i for i, _, _ in far.slot_entries(data)]
            self.entries[key] = index[slot], Node(far.read(self.tree / f"{archive}.FAR")[slot])
        return self.entries[key][1]

    def tim(self, name):
        archive, rest = name.split("/")
        rest, _, at = rest.partition("@")
        slot, *subs = map(int, rest.split("."))
        node = self.node(archive, slot)
        for i in subs:
            node = node.sub(i)
        return Tim(node.blob, int(at or "0", 16))

    def changed(self):
        """{archive: {slot index: new bytes}}"""
        out = {}
        for (archive, _), (index, node) in self.entries.items():
            if (new := node.pack()) is not None:
                out.setdefault(archive, {})[index] = new
        return out


def rows(path):
    lines = [r.split("\t") for r in path.read_text(encoding="utf-8").splitlines() if r.strip() and r[0] != "#"]
    head = lines[0]
    for r in lines[1:]:
        if len(r) > len(head):
            sys.exit(f"{path.name}: {len(r)} columns, the head has {len(head)}: {r}")
        yield dict(zip(head, r + [""] * (len(head) - len(r))))


@lru_cache(None)
def styles():
    return {r["style"]: r for r in rows(GFX / "styles.tsv")}


@lru_cache(None)
def font(spec):
    name, size = spec.rsplit(" ", 1)
    return ImageFont.truetype(str(ROOT / "fonts" / name), float(size))


def rects(text):
    return [tuple(map(int, r.split(","))) for r in text.split()] if text not in ("", "-") else []


def mask(text, style, w, h, where=""):
    """Coverage of the text in a w x h box, 0-255."""
    st, f = styles()[style], font(styles()[style]["font"])
    lines, leading = text.split(" / "), float(st["leading"] or 0)
    up, down = f.getmetrics()
    cap = f.getbbox("H", anchor="ls")
    leading = leading or up + down
    edge = 0 if st["edge"] in ("", "-") else int(st["edge"].split()[0])
    ha, va = st["align"].split()[:2]
    out = Image.new("L", (w, h))
    ink = -cap[1] + leading * (len(lines) - 1)  # from the first capitals' top to the last baseline
    deep = max(f.getbbox(lines[-1] or "x", anchor="ls")[3], 0)
    top = {"top": edge, "middle": (h - ink) / 2, "bottom": h - ink - deep - edge}[va]
    if va == "middle" and top + ink + deep + edge > h:
        top = max(edge, h - ink - deep - edge)
    if top + ink + edge > h + 0.5 or top < 0:
        sys.exit(f"{where}: {len(lines)} lines of {text!r} are {ink + 2 * edge:.0f} px high, the box {h}")
    for n, line in enumerate(lines):
        if not line:
            continue
        face, crisp = f, False
        if style == "stat":  # two inks: a word that fits one size up is drawn hinted and one-bit, so its letters stay apart
            name, size = st["font"].split()
            big = font(f"{name} {int(size) + 1}")
            if big.getlength(line) <= w:
                face, crisp = big, True
        x0, _, x1, _ = face.getbbox(line, anchor="ls")
        im = Image.new("L", (x1 - x0 + 2, up + down + 2))
        draw = ImageDraw.Draw(im)
        if crisp:
            draw.fontmode = "1"
        draw.text((1 - x0, up + 1), line, font=face, fill=255, anchor="ls")
        room = w - 2 * edge
        got = im.getbbox()
        im = im.crop((got[0], 0, got[2], im.height))
        if im.width > room:
            if room / im.width * 100 < float(st["squeeze"] or 100) - 0.01:
                sys.exit(f"{where}: {line!r} is {im.width} px wide, the box {room} (style {style} condenses to {st['squeeze']}%)")
            im = im.resize((room, im.height), Image.LANCZOS)
        x = {"left": edge, "center": (w - im.width) // 2, "right": w - im.width - edge}[ha]
        y = round(top - cap[1] + n * leading) - up - 1
        spot = Image.new("L", (w, h))
        spot.paste(im, (x, y))
        out = Image.composite(Image.new("L", (w, h), 255), out, spot) if out.getbbox() else spot
    return out


def rgb(text):
    return tuple(int(text[i:i + 2], 16) for i in (1, 3, 5))


def heal_rows(tim, rect, ink):
    """Wood grain and the like: an ink pixel takes the nearest other pixel of its row."""
    x0, y0, w, h = rect
    for y in range(y0, y0 + h):
        row = [tim.get(x, y) for x in range(x0, x0 + w)]
        good = [i for i, v in enumerate(row) if v not in ink and v]
        for i, v in enumerate(row):
            if v in ink and good:
                tim.put(x0 + i, y, row[min(good, key=lambda g: (abs(g - i), g))])


def heal_photo(tim, areas, dark, grow):
    """Painted backgrounds: in the rectangles, taken as one shape, pixels darker than `dark` and `grow` around them are
    filled from their surroundings; a dark pixel just outside (an outline) is no source to fill from."""
    shape = {(x, y) for x0, y0, w, h in areas for x in range(x0, x0 + w) for y in range(y0, y0 + h)}
    near = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
    window = shape | {(x + i, y + j) for x, y in shape for i, j in near if 0 <= x + i < tim.w and 0 <= y + j < tim.h}
    pic = {(x, y): tim.rgb(tim.get(x, y)) for x, y in window}
    ink = {p for p in shape if sum(pic[p]) < 3 * dark}
    reach = range(-grow, grow + 1)
    hole = {(x + i, y + j) for x, y in ink for i in reach for j in reach} & shape
    pic = {p: c for p, c in pic.items() if p in hole or sum(c) >= 3 * min(dark, OUTLINE)}
    todo = set(hole)
    while todo:  # from the rim inwards
        rim = {}
        for x, y in todo:
            around = [pic[x + i, y + j] for i, j in near if (x + i, y + j) in pic and (x + i, y + j) not in todo]
            if around:
                rim[x, y] = tuple(sum(c) / len(around) for c in zip(*around))
        if not rim:
            sys.exit(f"heal: nothing around {areas} to fill it from")
        pic.update(rim)
        todo -= set(rim)
    for _ in range(40):  # then even it out
        for x, y in hole:
            around = [pic[p] for p in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)) if p in pic]
            pic[x, y] = tuple(sum(c) / len(around) for c in zip(*around))
    for x, y in hole:
        tim.put(x, y, tim.nearest(tuple(round(c) for c in pic[x, y])))


def clear_all(tim, areas, paper):
    if paper.startswith("dark:"):
        if areas:
            heal_photo(tim, areas, *map(int, paper[5:].split(":")))
        return
    for rect in areas:
        clear(tim, rect, paper)


def clear(tim, rect, paper):
    x0, y0, w, h = rect
    if paper.startswith("rows:"):
        return heal_rows(tim, rect, set(map(int, paper[5:].split(","))))
    for y in range(y0, y0 + h):
        if paper == "around":
            value = tim.get(max(0, x0 - 1), y)
        else:
            value = tim.nearest(rgb(paper)) if paper[0] == "#" else int(paper)
        for x in range(x0, x0 + w):
            tim.put(x, y, value)


def draw(tim, box, style, text, where=""):
    x0, y0, w, h = box
    if x0 + w > tim.w or y0 + h > tim.h:
        sys.exit(f"{where}: box {box} leaves the {tim.w}x{tim.h} image")
    if text.startswith("px:"):
        for y, line in enumerate(text[3:].split("|")):
            for x, c in enumerate(line):
                if c != ".":
                    tim.put(x0 + x, y0 + y, int(c, 16))
        return
    turned = "turn" in styles()[style]["align"]
    cover = mask(text, style, *((h, w) if turned else (w, h)), where)
    paint(tim, x0, y0, cover.transpose(Image.ROTATE_270) if turned else cover, style)


def paint(tim, x0, y0, cover, style):
    """Put a coverage mask into the image: the style's outline first, then its ink."""
    st, w = styles()[style], cover.width
    if st["edge"] not in ("", "-"):
        width, colour = st["edge"].split()
        fat = cover.point(lambda v: 255 if v > 90 else 0).filter(ImageFilter.MaxFilter(2 * int(width) + 1))
        value = tim.nearest(rgb(colour)) if colour[0] == "#" else int(colour)
        for i, v in enumerate(fat.tobytes()):
            if v:
                tim.put(x0 + i % w, y0 + i // w, value)
    data = cover.tobytes()
    if st["ink"][0] == "#":
        full = rgb(st["ink"])
        for i, v in enumerate(data):
            if v > 12:
                x, y = x0 + i % w, y0 + i // w
                under = tim.rgb(tim.get(x, y))
                tim.put(x, y, tim.nearest(tuple(round(b + (a - b) * v / 255) for a, b in zip(full, under))))
        return
    if st["ink"].startswith("rows:"):  # one palette index per row of the box, then ":" and the soft edge's
        fill, soft = st["ink"][5:].split(":")
        if len(fill) != cover.height:
            sys.exit(f"style {style}: {len(fill)} rows of ink, the box has {cover.height}")
        for i, v in enumerate(data):
            if v > 64:
                tim.put(x0 + i % w, y0 + i // w, int(fill[i // w] if v > 128 else soft, 16))
        return
    ramp = [int(n) for n in st["ink"].split(",")]
    for i, v in enumerate(data):
        if v > 128 / len(ramp):
            tim.put(x0 + i % w, y0 + i // w, ramp[min(len(ramp) - 1, v * len(ramp) // 256)])


def groups():
    return sorted(p.stem for p in GFX.glob("*.tsv") if p.stem not in ("styles", "sprites", "same", "keep", "staff", "cover"))


@lru_cache(None)
def copies():
    return {r["image"]: r["copies"].split() for r in rows(GFX / "same.tsv")}


def apply(disc, group):
    """Draw a group's rows, also into the image's copies elsewhere on the disc; returns the image names."""
    names, todo = [], list(rows(GFX / f"{group}.tsv"))
    for r in todo:
        r["image"] = " ".join(n for name in r["image"].split() for n in [name, *copies().get(name, [])])
    for r in todo:
        for name in r["image"].split():
            tim = disc.tim(name)
            clear_all(tim, rects(r["clear"]), styles()[r["style"]]["paper"])
            names += [name] if name not in names else []
    for r in todo:
        if r["text"]:
            for name in r["image"].split():
                draw(disc.tim(name), (rects(r["box"]) or rects(r["clear"]))[0], r["style"], r["text"], f"{group}: {name}")
    return names


# ---- the menu words: small sprites cut from shared sheets by the table in GRAPH.FAR entry 4

def record(table, i):
    return struct.unpack_from("<8H", table, 16 * i)


# Words moved sideways (pixels) off the Japanese word's place. 422 "Training": the dojo menu's left button shows 34 px
# between two frames, and the neighbouring frame covers whatever starts where the narrower Japanese did.
NUDGE = {422: -1, 423: 1}


def pack_sprites(disc):
    """Draw every row of sprites.tsv into the room the Japanese words leave, and point the sprite table at it."""
    table, todo = disc.node("GRAPH", SPRITE_TABLE).blob, list(rows(GFX / "sprites.tsv"))
    for r in todo:
        if int(r["id"]) >= len(table) // 16:  # a new word: nothing to clear, so 0 x 0 for now
            if int(r["id"]) != len(table) // 16:
                sys.exit(f"sprites.tsv: new id {r['id']}, expected {len(table) // 16}")
            table += struct.pack("<8H", 0, 0, 1, PAGE[r["sheets"].split()[0]], 0, 0, 0, 0)
    if len(table) > TABLE_ROOM:
        sys.exit(f"sprites.tsv: the table holds {TABLE_ROOM // 16} records")
    old = bytes(table)
    sheets = sorted({s for r in todo for s in r["sheets"].split()})
    used = {s: [bytearray(256) for _ in range(256)] for s in sheets}
    for s in sheets:
        tim = disc.tim(f"GRAPH/{s}")
        for r in todo:
            if s in r["sheets"].split():
                w, h, _, _, u, v, _, _ = record(old, int(r["id"]))
                clear(tim, (u, v, min(w, 256 - u), min(h, 256 - v)), styles()[r["style"]]["paper"])
        for y in range(256):
            for x in range(256):
                used[s][y][x] = tim.get(x, y) != 0
    drawn = {int(r["id"]) for r in todo}
    for i in range(len(old) // 16):  # the other sprites' rectangles, hollow frames included
        w, h, _, page, u, v, _, _ = record(old, i)
        if i not in drawn:
            for s in sheets:
                if s == "0000" if i < FIRST_PAGED else PAGE[s] == page:
                    for y in range(v, min(256, v + h)):
                        used[s][y][u:min(256, u + w)] = b"\1" * (min(256, u + w) - u)
    words = []
    for r in todo:
        cover = mask(r["text"], r["style"], int(r["width"]), record(old, int(r["id"]))[1] or 16, f"sprite {r['id']}")
        cover = cover.point(lambda v: v if v > 12 else 0)
        box = cover.getbbox()
        wider = int(r["width"]) - (record(old, int(r["id"]))[0] or int(r["width"]))
        shift = (-1 if int(r["width"]) <= 17 else -2) if r["style"] == "stat" else-(wider // 2) if wider > 0 and "center" in styles()[r["style"]]["align"] else 0
        shift += NUDGE.get(int(r["id"]), 0)
        words.append((r, cover.crop(box), box[0] + shift, box[1]))
    for r, cover, dx, dy in sorted(words, key=lambda t: (-len(t[0]["sheets"].split()), -t[1].height, -t[1].width)):
        i, mine, (w, h) = int(r["id"]), r["sheets"].split(), cover.size
        spot = place(used, mine, w, h)
        if spot is None:
            sys.exit(f"sprites.tsv: no room for {r['text']!r} ({w}x{h}) in {mine}")
        u, v = spot
        for s in mine:
            for y in range(v, v + h):
                used[s][y][u:u + w] = b"\1" * w
            paint(disc.tim(f"GRAPH/{s}"), u, v, cover, r["style"])
        struct.pack_into("<3H", table, 16 * i, w, h, 1 | dy << 4 | (dx & 255) << 8)  # the margins: asm/menu.asm
        struct.pack_into("<2H", table, 16 * i + 8, u, v)
    return [f"GRAPH/{s}" for s in sheets]


def place(used, sheets, w, h):
    """The first free w x h spot in all the sheets; u + w and v + h stay under 256 (the engine cuts a column or row off
    a sprite that touches the edge)."""
    for v in range(0, 256 - h):
        u = 0
        while u + w < 256:
            hit = max((x for s in sheets for y in range(v, v + h) for x in (used[s][y].rfind(1, u, u + w),)), default=-1)
            if hit < 0:
                return u, v
            u = hit + 1
    return None


ROLLS = 934, 935, 936, 937  # GRAPH entries: 0 = the roll's script, 1-9 = its text pages, the rest pictures
RIGHT = 288  # names end here


def staff_roll(disc):
    """Lay the text pages of the four staff rolls out again in English and correct the pieces their scripts cut out."""
    pieces = {}
    for r in rows(GFX / "staff.tsv"):
        cover = mask(r["text"], r["style"], 256, 16, f"staff {r['page']} {r['piece']}")
        cover = cover.crop((0, 0, cover.getbbox()[2] + 1, 16))
        pieces.setdefault(int(r["page"]), []).append((tuple(map(int, r["piece"].split(","))), r["style"], cover))
    names, new = [], {}
    for page, todo in pieces.items():
        shelves = [0] * 16
        spots = []
        for old, style, cover in sorted(todo, key=lambda t: -t[2].width):
            row = next((i for i, x in enumerate(shelves) if x + cover.width <= 256), None)
            if row is None:
                sys.exit(f"staff.tsv: page {page} is full")
            spots.append((shelves[row], 16 * row, style, cover))
            new[page, old] = shelves[row], 16 * row, cover.width
            shelves[row] += cover.width
        for roll in ROLLS:
            tim = disc.tim(f"GRAPH/{roll:04d}.{page:03d}")
            clear(tim, (0, 0, 256, 256), "0")
            for u, v, style, cover in spots:
                paint(tim, u, v, cover, style)
            names.append(f"GRAPH/{roll:04d}.{page:03d}")
    for roll in ROLLS:
        script, p, page, seen = disc.node("GRAPH", roll).sub(0).blob, 0, {}, set()
        while script[p + 1] >= 2:
            if script[p] == 2:  # load picture <n> as <k>
                n, k = struct.unpack_from("<HH", script, p + 4)
                page[k] = n
            elif script[p] == 3 and script[p + 1] == 20:  # show u,v,w,h of picture <k>, moving from x0,y0 to x1,y1
                n, old = page[struct.unpack_from("<H", script, p + 4)[0]], tuple(script[p + 8:p + 12])
                if n in pieces:
                    u, v, w = new[n, old]
                    x0, y0, x1, y1 = struct.unpack_from("<4h", script, p + 12)
                    if x0 < 0:  # a job title, sliding in from the left
                        x0 = -w
                    elif x1 >= 128 and n != 9:  # page 9 and the song's lines are flush left
                        x0 = x1 = RIGHT - w
                    struct.pack_into("<3B", script, p + 8, u, v, w)
                    struct.pack_into("<4h", script, p + 12, x0, y0, x1, y1)
                    seen.add((n, old))
            p += script[p + 1]
        if seen != set(new):
            sys.exit(f"staff.tsv and the script of GRAPH/{roll:04d} differ: {sorted(seen ^ set(new))[:5]}")
    return names


MASTERY = 21  # MG2.FAR entry 0, sub 6 + rank: how the Sword Lesson lays a rank card out; 15 is Full Mastery
FLUSH = {(0, 0): (-4, -56), (0, 96): (92, -56), (96, 0): (-4, 40), (96, 96): (92, 40)}  # v, u of a quarter: its x, y


def mastery_card(disc):
    """The last rank card shows four 96x96 quarters one by one, set for the kanji in two columns, far apart. Put them edge
    to edge, so that "Full / Mastery" reads across them. A quarter: halfword kind, halfword y / 4 (bits 0-6) and x (bits
    7-15), bytes h, w, v, u, then its scale."""
    blob, moved = disc.node("MG2", 0).sub(MASTERY).blob, 0
    for at in range(0, len(blob) - 15, 4):
        if blob[at + 1] == 0 and blob[at + 4:at + 6] == b"\x60\x60" and tuple(blob[at + 6:at + 8]) in FLUSH:
            x, y = FLUSH[tuple(blob[at + 6:at + 8])]
            struct.pack_into("<H", blob, at + 2, (x & 511) << 7 | y // 4 & 127)
            moved += 1
    if moved != 30:
        sys.exit(f"MG2/0000.{MASTERY:03d}: {moved} quarters of the Full Mastery card found, expected 30")


def your_rank_layout(disc):
    """In the Sword Lesson's 'Your rank' speech balloon (MG2/0000 sub 1), the two 24x24 cells sit 36 px apart for the
    original kanji (判 定). Put them edge to edge (24 px apart, same midpoint) so 'Your rank' reads with a natural space."""
    blob = disc.node("MG2", 0).sub(1).blob
    want = [(0x8C4, bytes.fromhex("200003201818c890"), 0x1D), (0x8D4, bytes.fromhex("2000030e1818c878"), 0x11)]
    for off, expect, new_hi in want:
        if blob[off:off + 8] != expect:
            sys.exit(f"MG2/0000.001+{off:#x}: unexpected bytes {blob[off:off + 8].hex()}, expected {expect.hex()}")
        blob[off + 3] = new_hi


def patch_tree(tree):
    """Redraw everything in gfx/ inside the tree; returns the number of images."""
    disc = Disc(tree)
    names = []
    for group in groups():
        names += apply(disc, group)
    names += staff_roll(disc)
    mastery_card(disc)
    your_rank_layout(disc)
    names += pack_sprites(disc)  # last: it fills the room the other rows leave on the sheets
    for archive, new in disc.changed().items():
        path = Path(tree) / f"{archive}.FAR"
        data = far.rebuild(path.read_bytes(), new)
        path.unlink()  # the stage is hardlinked to the clean dump
        path.write_bytes(data)
    return len(set(names))


def preview(names, out, tree):
    out.mkdir(parents=True, exist_ok=True)
    before, disc = Disc(tree), Disc(tree)
    for group in names:
        if group == "sprites":
            apply(disc, "digits")
        images = {"sprites": pack_sprites, "staff": staff_roll}.get(group, lambda d: apply(d, group))(disc)
        for name in images:
            a, b = before.tim(name).image(), disc.tim(name).image()
            both = Image.new("RGB", (a.width + b.width + 4, a.height), (200, 0, 200))
            both.paste(a, (0, 0))
            both.paste(b, (a.width + 4, 0))
            stem = name.replace("/", "_")
            b.save(out / f"{stem}.png")
            both.save(out / f"{stem}_cmp.png")
            print(f"{group}: {name} -> {out.as_posix()}/{stem}_cmp.png")


def main():
    args = sys.argv[1:]
    if not args or args[0] not in ("preview", "list"):
        sys.exit(__doc__)
    if args[0] == "list":
        for g in groups():
            print(g, " ".join(sorted({n for r in rows(GFX / f"{g}.tsv") for n in r["image"].split()})))
        return
    out = ROOT / "work/gfx/en"
    if "--out" in args:
        i = args.index("--out")
        out = Path(args[i + 1])
        del args[i:i + 2]
    preview(args[1:] or groups(), out, ROOT / "work/disc/tree")


if __name__ == "__main__":
    main()

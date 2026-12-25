# Text drawn as graphics

The row-by-row list is `graphics.tsv` (180 images: name, Japanese text, kind, note). Names are
`ARCHIVE/entry[.sub][@offset]` as written by:

    python -X utf8 tools/gfxdump.py work/disc/tree work/gfx/dump    # 1,190 TIMs as PNG + index.tsv
    python -X utf8 tools/gfxsheets.py work/gfx/dump                 # labelled sheets, duplicates dropped

`work/gfx/dump/sheets.tsv` lists identical images; the ones we redraw are in `gfx/same.tsv`.

## The redraws

No picture is stored in the repo. `tools/gfx.py` (its head explains every column) clears rectangles in the player's own
images and draws the English of `gfx/<group>.tsv` with the fonts in `fonts/` (`docs/fonts.md`); `build.py` calls it.
Look at a group without a build: `python -X utf8 tools/gfx.py preview GROUP`, then `work/gfx/en/<image>_cmp.png` (only that
group's edits: a sheet in two groups still shows the other's Japanese). `tests/test_gfx.py` fails when a cleared rectangle cuts
through Japanese ink; rectangles that touch the drawing were compared by eye and are listed in `gfx/cover.tsv`.
`python -X utf8 tools/review_gfx.py`: the review agent on every word in the pictures.

| Group | Images |
|---|---|
| `sprites`, `digits`, `menu` | GRAPH/0000-0003: menu words, dates, labels painted on the panels |
| `nameplates`, `quotes`, `battle` | GRAPH/0688-0745, 0542: duel name plates, quotes, command cards, banners |
| `staff` | GRAPH/0934-0937: the staff roll |
| `screens` | title menu, loading, game over, the end, the father's letter, album text cards |
| `minigames`, `ranks` | MG0, MG1, MG2, MG9 |
| `keep` | not redrawn, with the reason: logos (D5), painted signs (D15), placeholders, crests |

## Menu sprites (verified in the emulator)

GRAPH.FAR entry 4 is a table at 0x800E0000: 460 records of 8 halfwords `w, h, 1, page, u, v, palette row, 0`, drawn by
0x80023F5C (id, palette row, x, y). Records below 324 are on sheet 0000 and hold a palette row where the others hold the
page. The third halfword was never read: `asm/menu.asm` uses it as an offset (bits 8-15 x, bits 4-7 y), so a word is
cropped to its ink and still lands where the Japanese one did. Records from 460 are ours (the months and weeks of the
date). The file may grow to 8,192 bytes, the four sectors it already takes. Ink ramp on these sheets: 1 darkest, 14
lightest.

## Duel pictures (verified)

- Quote sheets 0717-0745: the game cuts six cells, left `0,y,152x42` (opening line, showing mercy, losing) and right
  `152,y,104x42` (winning, giving up, name of the secret art), y = 0, 42, 84.
- 0542: command cards 16x64, their text turned a quarter; VS 64x32 at 8,112; banners 128x32 at 24,176 and 24,208;
  the seconds clock's digits 16x16 at 152,56 and 152,72.

## Staff roll (verified)

GRAPH/0934-0937 are the same roll with other pictures. Sub 0 is a script, 1-9 are text pages, the rest pictures.
`02 08 t:2 sub:2 k:2` loads picture `sub` as `k`; `03 14 t:2 k:2 kind slot u v w h x0 y0 x1 y1` shows a piece of it moving
from x0,y0 to x1,y1. Names end at x = 288, job titles slide in from the left. `gfx.py` lays the pages out again and
rewrites the pieces' u, v, w and x. Page 10 (a copyright card) is on the disc but no script loads it.

## Minigames (verified)

- MG1 (Yabusame Shoot) and MG2 (Sword Lesson) print numbers one cell per digit, so Western digits fit the kanji cells.
- MG2/0001.002 holds the instructor's calls as 24 px cells; the game shows a call by joining cells.
- MG2/0003-0018 are the rank cards (8th to 1st Kyu, 1st to 7th Dan, Full Mastery), each shown as two halves, 112x112,
  one after the other. The last one (0018) is four 96x96 quarters; the layouts are MG2/0000 subs 6-21, one per rank. A piece there:
  halfword kind, halfword `x << 7 | y / 4 & 127` (signed), bytes h, w, v, u, scale. The original sets 0018 in two columns far apart;
  `gfx.py` mastery_card puts the quarters edge to edge. Any rank on the screen: `tools/debug/rank.lua`.

## Not covered

- Images that are not TIMs (raw VRAM tiles or sprite data without a header), if any: none noticed; phase 8
  checks every screen in the emulator.
- 4bpp atlases are dumped with their first CLUT only, so text visible only under another palette could be missed.

# Text drawn as graphics

The row-by-row list is `graphics.tsv` (164 images: name, Japanese text, kind, note). Names are
`ARCHIVE/entry[.sub][@offset]` as written by:

    python -X utf8 tools/gfxdump.py work/disc/tree work/gfx/dump    # 1,174 TIMs as PNG + index.tsv
    python -X utf8 tools/gfxsheets.py work/gfx/dump                 # 37 labelled sheets, duplicates dropped

The survey was read by eye from thumbnails and small pixel fonts: **verify each row's Japanese on the
full image or in-game before translating it.** A sheet cell shows one of each set of identical images;
`work/gfx/dump/sheets.tsv` lists the duplicates, which must be redrawn together.

## Main groups

| Images | What |
|---|---|
| GRAPH/0000-0003, 0542 | menu atlases: places, names, stats, battle commands (highest priority) |
| GRAPH/0933 | title screen and its menu (始めから / 続きから / 設定) |
| GRAPH/0688-0716 | name plates |
| GRAPH/0717-0745 | victory/defeat quote sheets (the largest block of drawn text) |
| GRAPH/0934.001-010 | staff roll and copyright pages (English per D3) |
| GRAPH/0374, 0375 | game over |
| GRAPH/0388-0396, GRAPH title screen, movies | series logo: keep the Japanese original (no official English logo, D5) |
| GRAPH/0538-0540, 0948 | text cards, loading screen |
| MG0, MG1, MG2, MG9 | minigame labels, buttons, call-outs, kanji digits, title screens |
| signs and plaques | 43 background images; mostly small and decorative. D5 says translate all; decide per sign in phase 6 whether it is legible at all |

## Not covered

- Images that are not TIMs (raw VRAM tiles or sprite data without a header), if any: none noticed; phase 8
  checks every screen in the emulator.
- 4bpp atlases are rendered with their first CLUT only, so text visible only under another palette could
  be missed.

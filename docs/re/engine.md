# Text engine and the English patch

Addresses are RAM addresses in `SLPS_018.25`; `gp` = 0x8009BED8. "Verified" here means seen on the marker build:
`tools/check_phase5.py` finds each box's text pixel for pixel on the running game.

## How the game draws text (verified)

One routine, 0x80018E6C, draws everything except the album titles. It returns -1 at the end, -2 when the letter count
is reached, -3 at `/P`, and N at `&nnn` (a pause of N frames; a choice list ends with `&060`).

| Caller | Draws |
|---|---|
| 0x8001991C | labels: menus, items, places, notices. a2 = most characters to draw (36 call sites, all constants) |
| 0x80019980 | numbers |
| 0x80019B68 / 0x80019D94 | dialogue / dojo and town talk |
| 0x80019248 | backlog: 64 lines of 0x40 bytes at 0x800EE000 |
| 0x80023BA0 | news ticker in the dojo; text buffer 0x8009DBB0 (256 bytes: a name + a message), start 0x80025EB8, step 0x80025F90, 160 px window |

- Glyph cache: 255 cells of 16x15 in VRAM, table 0x8009F5E0; preload 0x8001885C, lookup 0x80018A0C, upload
  0x80018BAC, clear 0x800196B0(bank). A label draws only glyphs that are already cached, so each screen first preloads
  a "charset" string (`status: "data"` in `script/`).
- Glyph source: a code found in the table at 0x80083C20 comes from GRAPH.FAR entry 5 at 0x800F0000 (30 bytes each),
  any other from the BIOS kanji font.
- `gp+0xC14` is 1 in the 640-pixel mode. `<n` scales the following letters by n.
- Speaker tag: 0x80024E14 compares `＜name＞` with the nine names at 0x80090748; a match puts that person's face in
  the wait icon. **The English tag must start with the English of that name string** (`exe:` person entries), and
  strings must be 2-byte aligned.
- Album titles (MG.FAR entry 3) have their own renderer: 0x80124608, glyphs 0x80124470, 16 px rows in VRAM at x=576.

## What the patch changes

`asm/*.asm`, applied by `tools/insert.py`. Encoding: one byte per letter, `tools/entext.py`.

| File | Change |
|---|---|
| `asm/text.asm` | proportional one-byte letters; upload routine rewritten smaller, hooks live in the space; cache banks 128 + 127 cells (were 192 + 63); letter counts and pauses in bytes; two letters per step so text speed matches; label cap lifted; ticker moves by real width |
| `asm/mg1.asm` | yabusame help: copy slots at 0x801C0000 are 0x40 bytes (were 0x24). Lines go through sprintf: no `%` in `mg:001`/`mg:002` text |
| `asm/mg2.asm` | kenjutsu help: its 13 x 36-byte preload table at 0x80126154 holds the English letters |
| `asm/mg3.asm` | album title renderer replaced by a proportional one, 176 px at most |

Memory: 0x800F0000-0x800F7FFF holds the font and every EXE/MG string (32,768 bytes; the marker needs 18,950).
`tools/debug/guard.lua` watches it in every box run: nothing writes there. Each moved string leaves "!" in its old
place, so a reference that was missed would show as "!".

## Limits for the script

- One message: 251 bytes + NUL (the instruction length is one byte).
- One script: 32,768 bytes, 0x800F8000-0x80100000. The largest are 080 (27,116 in Japanese), 103, 077, 078 and 090.
  English runs near the Japanese byte count, so these five are the ones to watch. The build stops if one is too long.
- Jumps are recomputed (see text.md), so messages can change length freely.
- Box widths: `docs/boxes.tsv`. A width there is what fits; "last line" leaves room for the wait icon.

## Strings that are never shown (verified by reading every reference)

- `debug_label`: battle and motion names at 0x80085D9C, drawn only by the developers' motion viewer (0x8004D744).
- `school`: name field at 0x800908F8, no code reads it.
- `exe:800123E4` (save_title): the memory-card block title. The console's card screen reads it as full-width
  Shift-JIS, so it needs full-width letters, not this font.

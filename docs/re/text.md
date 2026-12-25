# Text, scripts, renderer

Addresses are RAM addresses in `SLPS_018.25` (file offset = address - 0x8000F800).

## Encoding (verified: all scripts decode; in-game dialogue matches)

Shift-JIS (cp932). Control codes inside strings:

| Code | Meaning | State |
|---|---|---|
| `/N` | line break | verified (renderer 0x8001864C) |
| `/P` | end of message (wait, clear) | verified |
| `#0`..`#5` | colour | verified in renderer; which colour is which: guess |
| `&nnn` | follows a choice list; digits (`&060`) | guess: timeout in seconds or frames |
| `<` + 1 byte | treated like `/` (two bytes) by the glyph-cache pass | guess |
| single ASCII byte | drawn as its full-width form: code + 0x821F (0x80018A0C) | verified by reading the code, not yet on screen |

`#` followed by 0x32-0x39 is rewritten when a colour flag is set (0x800188F8).

A choice is one message: prompt, then `/N`-separated options, ended by `&060`.

## Scenario scripts: `SCENARIO.FAR` (verified)

317 entries, 1,062,170 bytes. Each is a stream of instructions `u8 opcode, u8 length, args...` where
`length` counts the whole instruction and is always even. Every entry parses exactly.

- Opcodes 0x00-0x23: dispatch table at 0x80084408. 0xFF: message text (handler 0x8002CB80),
  NUL-terminated, NUL-padded to even. 11,257 non-empty messages, 685 KB, about 283,000 full-width characters.
- Instruction pointer at `gp+0xE24`, opcode `gp+0xE2C`, length `gp+0xE2D` (fetch 0x8002EC8C).
- Only opcode **0x12** jumps: `ip += s16 at +2`, relative to the start of the 0x12 instruction. Every other
  handler advances by `length`. All 2,672 jumps (221 backwards) land on instruction boundaries
  (`tools/check_phase1.py`). So text can change length if those offsets are recomputed.
- An instruction is at most 255 bytes, so one message is at most 252 bytes of text (guess: longer messages
  need an engine change or splitting into two messages).
- Scripts load at 0x800F8000 (ip reset, 0x8002A540); largest today 27,116 bytes. What lies above is not
  yet checked: **the size limit is unknown** (phase 5).

## Other text

| Where | What | State |
|---|---|---|
| `SLPS_018.25` 0x800123E4-0x8009C404 | 414 Shift-JIS runs: memory-card messages, item/place names, menus | found by scan; pointer references not yet mapped |
| `MG.FAR` entries 0-3 | minigame and album menu text, with absolute pointers into an overlay | found by scan |
| `GRAPH.FAR` entries 25-35 | dojo-management dialogue: u32 offset tables + NUL-terminated strings with `/N` | found by scan; table layout to be mapped in phase 4 |
| `GRAPH`, `MG0/1/2/9`, `SOUND` other entries | no Shift-JIS text, unpacked entries included | scanned (strings with 2+ kana) |

## Glyphs and layout

- No font on disc for message text: glyphs come from the **BIOS kanji font**. `Krom2RawAdd` stub at
  0x8006739C; the game's wrapper 0x80065F9C maps a Shift-JIS code to a 16x15 1bpp glyph (30 bytes)
  (verified by disassembly).
- A custom glyph table (codes at 0x80083C20, bitmaps at 0x800F0000, 30 bytes each) overrides the BIOS
  font (0x80018A0C). This is a way to add glyphs.
- Glyphs are cached in VRAM one per character (0x80018BAC); string splitter 0x8001864C, glyph pass 0x8001885C.
- Screen 320x240. Dialogue box (verified, `work/qa/recon7/f012000.png`): 16 px cells, speaker line plus
  3 text lines. The script's longest line is 25 characters (which box that is: unknown).
- English at 16 px per letter gives about 16 letters per line, so the engine needs a half-width or
  variable-width renderer (phase 5).

## Free space

- Disc: rebuilt with mkpsxiso, so archives can grow; each `.FAR` table holds sector and byte size.
- EXE zero runs: 4,203 bytes at 0x80094051, 1,441 at 0x8009CA5F, 1,056 at 0x8009B3CC (**guess**: that
  they are unused at run time is not checked).

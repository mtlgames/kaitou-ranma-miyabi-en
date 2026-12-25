# Text, scripts, renderer

Addresses are RAM addresses in `SLPS_018.25` (file offset = address - 0x8000F800).

## Encoding (verified: all scripts decode; in-game dialogue matches)

Shift-JIS (cp932). Control codes inside strings:

| Code | Meaning | State |
|---|---|---|
| `/N` | line break | verified (renderer 0x8001864C) |
| `/P` | end of message (wait, clear) | verified |
| `#0`..`#5` | colour | verified in renderer; which colour is which: guess |
| `&nnn` | pause of nnn frames | verified (0x80018E6C, 0x80019A80) |
| `<` + digit | letter size: times 1-8 | verified (0x80018E6C) |
| single ASCII byte | drawn as its full-width form: code + 0x821F (0x80018A0C) | verified by reading the code; the English build replaces it (engine.md) |

`#` followed by 0x32-0x39 is rewritten when a colour flag is set (0x800188F8).

A choice is one message: prompt, then `/N`-separated options, ended by `&060`.

## Scenario scripts: `SCENARIO.FAR` (verified)

317 entries, 1,062,170 bytes. Each is a stream of instructions `u8 opcode, u8 length, args...` where
`length` counts the whole instruction and is always even. Every entry parses exactly.

- Opcodes 0x00-0x23: dispatch table at 0x80084408. 0xFF: message text (handler 0x8002CB80),
  NUL-terminated, NUL-padded to even. 11,257 non-empty messages, 685 KB, about 283,000 full-width characters.
- Instruction pointer at `gp+0xE24`, opcode `gp+0xE2C`, length `gp+0xE2D` (fetch 0x8002EC8C).
- Four opcodes jump, each by an s16 relative to the start of its instruction: **0x12** always (at +2; 2,672 jumps),
  **0x18** (at +4; 133), **0x1A** (at +4; 2,086, taken when the flag named at +2 is set) and **0x1C** (at +6; 1,907).
  A 0x1C with 0x10 at +3 is a switch of (value, jump) pairs from +4. All 6,798 targets are instruction boundaries;
  `tools/insert.py` recomputes them when text changes length (`tests/test_insert.py` checks every one). Every other
  handler advances by `length`. Found from the handlers: each store to `gp+0xE24` that adds something other than
  `length`. 0x1A was missed until the release playtest (a freeze), and the checks shared the list, so none saw it.
- 0x14 opens a window, 0x15 empties the backlog, 0x16 after a message makes it a choice, 0x1B sets a variable
  (0x8009D970 + 2n), 0x23 calls the item, money and place menus (sub-operations at 0x800129E4).
- An instruction is at most 255 bytes, so one message is at most 251 bytes of text and a NUL.
- Scripts load at 0x800F8000 (ip reset, 0x8002A540) and may fill the RAM up to 0x80100000: 32,768 bytes. The largest is
  080 with 27,116.

## Other text (verified: `tools/extract.py verify`)

Extracted with `tbl/jp.tbl` (1,970 entries, printable ASCII + every cp932 character used across all 4 sources;
zero duplicate Unicode mappings, byte-exact roundtrip verified by `tests/test_extract.py`).

| Where | What | Extracted |
|---|---|---|
| `SLPS_018.25` (12 pools) | save header (`0x800123E4`), memcard (`0x800124DC-0x80012944`), dojo UI (`0x80012BF4-0x80013069`), battle moves (`0x80013974-0x800139A1`), items/events (`0x80013CDC-0x800145DE`), nav/dojo/battle labels, actors, places/items (`0x8009BF6C-0x8009C413`), plus 2 glyph-preload strings (`0x80012944`, `0x80013910`) | 267 strings (`script/exe/exe.json`), all `u32` and MIPS `lui+addiu`/`lui+ori` refs recorded and verified |
| `MG.FAR` entries 0-3 (base `0x80120000`) | `MG[0]`: menu/album UI (18 incl. 2 preload charset strings at `0x10C`, `0x170`); `MG[1]`: yabusame help (10); `MG[2]`: swordsmanship help (11, uses `#2`/`#4`/`#6`/`#7`); `MG[3]`: album CG titles (132 `u32` ptrs) | 171 strings (`script/mg/mg_000..003.json`), all refs verified |
| `GRAPH.FAR` entries 25-35 | dojo-management dialogue: 2-level `u32` offset table (`top_offsets` -> subtables -> NUL-terminated cp932 strings with `/N`, `/P`, `#0/#1/#3`); 0 unpointed strings | 1,301 strings (`script/graph/graph_025..035.json`), byte-exact rebuild verified |
| `GRAPH`, `MG0/1/2/9`, `SOUND` other entries | no Shift-JIS text, unpacked entries and `MG2.FAR` 14-29 included | scanned |

## Original script quirks (preserved verbatim for roundtrip)

- `scn:131` (4 messages at `0x1a16`, `0x1ad6`, `0x1b40`, `0x204c`): literal `/NFACE` placeholder.
- `scn:299@0x336`: typo `/お気持ちだけいただきますわ。P` (extra `/` before お, missing `/` before `P`).
- `graph:027` (`0x3124`, 3-byte NUL pad): typo `はい。わかりました。P` (missing `/` before `P`).
- `exe:80012944`, `exe:80013910`, `mg:000:010c`, `mg:000:0170`: glyph-preload charset strings (marked `status: "data"`).
- `exe:800145E0+`: leftover ASCII debug menu strings (`STAFF ROLL`, `DAY EDIT`, ...); `0x8009C9F0+`: ASCII calendar/UI labels (`DAY`, `WEEK`, `MONTH`, `YEAR`, `SUN`-`MON`).
- Control codes across all sources: `/N`, `/P`, `#0`-`#7`, `&060`/`&030`/`&020`, `<1`/`<2`. Zero control bytes `0x01`-`0x1F`, zero leading/trailing spaces in `SCENARIO.FAR`.

## Glyphs and layout

- No font on disc for message text: glyphs come from the **BIOS kanji font**. `Krom2RawAdd` stub at
  0x8006739C; the game's wrapper 0x80065F9C maps a Shift-JIS code to a 16x15 1bpp glyph (30 bytes)
  (verified by disassembly).
- A custom glyph table (codes at 0x80083C20, bitmaps at 0x800F0000, 30 bytes each) overrides the BIOS
  font (0x80018A0C). This is a way to add glyphs.
- Glyphs are cached in VRAM one per character (0x80018BAC); string splitter 0x8001864C, glyph pass 0x8001885C.
- Screen 320x240. Dialogue box (verified, `work/qa/recon7/f012000.png`): 16 px cells, speaker line plus
  3 text lines. The script's longest line is 25 characters (which box that is: unknown).
- The English build draws one-byte, variable-width letters instead: [engine.md](engine.md).

## Free space

- Disc: rebuilt with mkpsxiso, so archives can grow; each `.FAR` table holds sector and byte size.
- RAM: 0x800F17E8-0x800F7FFF, after the game's own glyphs, is never touched (`tools/debug/freeram.py` over the debug
  scenes); the English font and the EXE/MG strings live there.
- EXE zero runs: 4,203 bytes at 0x80094051, 1,441 at 0x8009CA5F, 1,056 at 0x8009B3CC (**guess**: that
  they are unused at run time is not checked).

# Disc, archives, compression

## Disc (verified with dumpsxiso 2.30)

Track 1: MODE2/2352 data; track 2: CD audio. 19 files: `SLPS_018.25` (579,584 bytes, loads at 0x80010000),
`SYSTEM.CNF`, the `.FAR` archives, `OP_A`-`OP_D.STR` (opening movies, 320x240), `IMADIO4S.STR` (publisher
logo), `RANMAXA.STR` and `RNFXA3.STR` (XA audio only), `ENDING.WAV`.

The movies carry only the Japanese title logo; no subtitles or captions are burned in (checked one frame
in 25 of each OP and IMADIO4S).

## `.FAR` archive (verified: `tools/far.py`)

Table at offset 0: `u32 start_sector, u32 byte_size` per entry, ending at a sentinel `(total_sectors, 0)`
entry (the first entry's sector marks the table's end). Entries are sector-aligned and contiguous.
`MG2.FAR` has 11 empty `(130, 0)` slots (indices 3-13) between entry 2 (sector 123) and 16 further entries
(indices 14-29, sectors 130-160, all byte-LZ compressed graphics), ending with `(163, 0)` — stopping at the
first `size == 0` misses those 16 entries. `tools/far.py` (`slot_entries()` / `entries()`) skips empty
mid-table slots. Entries 3-18, counted without the empty slots, are the Sword Lesson's rank cards.

| Archive | Entries | Content |
|---|---|---|
| SCENARIO | 317 | scripts (`text.md`) |
| GRAPH | 1068 | 1021 LZ entries (979 TIM), dojo text tables 25-35, sprite/animation tables |
| MG | 4 | minigame/album menu text and pointers |
| MG0, MG1, MG2, MG9 | 7, 2, 3, 13 | minigame graphics and data |
| SOUND | 69 | VAB/SEQ sound |

## LZ, byte stream (verified: every LZ entry of GRAPH decodes to its header size)

Decoder at EXE 0x80018000 (copy at 0x80010000). Header `u24 BE raw size, u24 BE packed size`; flag bytes,
LSB first, 1 = match; match = 2 bytes big-endian, high nibble + 3 = length (0xF: next byte + 18),
low 12 bits + 1 = distance. `tools/lz.py` has decompressor and compressor (the compressor is not yet
roundtrip-tested against the game).

## LZ, word stream (verified: decodes to the header's size and consumes exactly its stream)

MG archives. Header `u32 LE raw size, u32 LE stream length incl. header`; u16 flags, LSB first, then 16
u16 items; match: high nibble + 2 = length in words, low 12 bits + 1 = distance in words.
No compressor yet: write one before re-inserting minigame graphics.

## Containers

Inside MG0/1/2/9 entries: `(u32 offset, u32 size)` tables, first offset 0x800, sub-entries may be LZ
again. `tools/gfxdump.py` walks them.

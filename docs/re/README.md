# Reverse-engineering notes

One file per subsystem. Mark every finding with how far it is proven, so a later session doesn't build on a
guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [text.md](text.md) | encoding, control codes, script VM, EXE/MG/GRAPH text pools & pointers, BIOS font, free space | verified (phase 4) |
| [engine.md](engine.md) | how text is drawn, the English patch in `asm/`, limits for the script | verified (phase 5) |
| [archives.md](archives.md) | disc files, FAR archives, both LZ formats | verified |
| [graphics.md](graphics.md), graphics.tsv | text drawn as graphics | surveyed by eye |
| [debug.md](debug.md) | game flow, warp patch points, scene proof bytes, what the debug tool doesn't reach | verified |

Earlier English patches: none found (one web search, 2026-12-25, English and Japanese title); names follow D2.

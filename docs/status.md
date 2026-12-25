# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build (phases 0-2 passed). Last build: none yet.
- **Done:** Phase 1 recon, `docs/re/`: Shift-JIS scripts in `SCENARIO.FAR` (317 entries, 11,257 messages, relative jumps only via opcode 0x12), both LZ formats, `.FAR` layout, BIOS-font renderer, graphics survey (164 images in `graphics.tsv`). Tools: `tools/far.py`, `lz.py`, `gfxdump.py`, `gfxsheets.py`; check `tools/check_phase1.py`.
- **Debug tool (phase 2):** `tools/debug/warp.lua` + `scenes.tsv` (43 scenes, written by `scene_table.py`), string viewer `view.py`/`viewer.lua`, check `tools/check_phase2.py` (about 1 minute); how it works and what it doesn't reach: `docs/re/debug.md`.
- **Next:** Phase 3: identity build. `build.py` (check rom, dumpsxiso tree, mkpsxiso repack) and a test that the rebuilt disc is byte-identical to both tracks; set phase 3's check to a `tools/check_phase3.py`.
- **Boot:** "Push Start" shows about frame 5,800 (`tools/routes/title.txt` presses Start too early; the `title_*` warps wait long enough). The warps skip the title and reach the first dialogue about frame 1,700.
- **Open for later phases:** script size limit above 0x800F8000; pointer layouts of EXE, MG.FAR and GRAPH 25-35 text (phase 4); VWF or half-width renderer (phase 5: 16 px cells give about 16 letters a line); compressor for the word-stream LZ.
- **Checks:** the harness runs `docs/status.json` checks with no POSIX shell: each must be a plain `python -X utf8 tools/<script>.py` call, no `$SKILL`/`$(...)`/single quotes. Later phases' placeholders need that treatment when started.
- **Open bugs:** none.
- **Waiting on the user:** (non-blocking) confirm PCSX-Redux GUI in `tools/pcsx/` takes keyboard input; the unattended run could only prove input through emu.py headless.

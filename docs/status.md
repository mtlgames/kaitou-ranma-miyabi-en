# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (phase 0 and 1 passed). Last build: none yet.
- **Done:** Phase 1 recon, `docs/re/`: Shift-JIS scripts in `SCENARIO.FAR` (317 entries, 11,257 messages, relative jumps only via opcode 0x12), both LZ formats, `.FAR` layout, BIOS-font renderer, graphics survey (164 images in `graphics.tsv`). Tools: `tools/far.py`, `lz.py`, `gfxdump.py`, `gfxsheets.py`; check `tools/check_phase1.py`.
- **Next:** Phase 2: warp by scene id, `tools/debug/warp.lua` + `scenes.tsv`, `scene_states.py regen` behind a `tools/check_phase2.py` wrapper. Leads: script state at gp+0xE24 (ip) / 0xE30 (guess: scene id), scripts load at 0x800F8000 (reset at 0x8002A540), dispatch table 0x80084408.
- **Boot:** `tools/routes/title.txt` reaches the title screen; Start opens 始めから / 続きから / 設定, only once "Push Start" shows (about frame 5,800). `work/qa/recon7/route.txt` + circle every 200 frames reaches the first dialogue (work/ is gitignored).
- **Open for later phases:** script size limit above 0x800F8000; pointer layouts of EXE, MG.FAR and GRAPH 25-35 text (phase 4); VWF or half-width renderer (phase 5: 16 px cells give about 16 letters a line); compressor for the word-stream LZ.
- **Checks:** the harness runs `docs/status.json` checks with no POSIX shell: each must be a plain `python -X utf8 tools/<script>.py` call, no `$SKILL`/`$(...)`/single quotes. Later phases' placeholders need that treatment when started.
- **Open bugs:** none.
- **Waiting on the user:** (non-blocking) confirm PCSX-Redux GUI in `tools/pcsx/` takes keyboard input; the unattended run could only prove input through emu.py headless.

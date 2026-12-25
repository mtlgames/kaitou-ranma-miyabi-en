# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (phase 0 setup done 2026-12-13). Last build: none yet.
- **Done:** Phase 0: template wired (`tools/skill.py`, pre-commit hook running `tools/check.py`, `rom.sha1` for cue + both tracks), PCSX-Redux nightly 1047 + SCPH-5500 BIOS + mkpsxiso 2.30 + armips 0.11.0 + xdelta3 3.1.0 in `tools/`, `emu.py --selfcheck --frames 1200 --mash-key cross` ok on the original, `doctor.py` green, guard hook blocks the sed canary in-session. Owner's standing answers recorded as D1-D8 in `docs/decisions.md`.
- **Next:** Phase 1 recon: disc filesystem listing (dumpsxiso), executable, text encoding, pointer tables, compression, free space, graphics-text survey -> `docs/re/`.
- **Checks:** the harness runs `docs/status.json` checks with no POSIX shell: each must be a plain `python -X utf8 tools/<script>.py` call, no `$SKILL`/`$(...)`/single quotes. Phase 0's is now `tools/check_phase0.py` (same doctor + guard + smoke as before); the later phases' placeholders need the same treatment when started.
- **Open bugs:** none.
- **Waiting on the user:** (non-blocking) confirm PCSX-Redux GUI in `tools/pcsx/` takes keyboard input; the unattended run could only prove input through emu.py headless.

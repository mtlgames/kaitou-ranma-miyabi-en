# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- references/platform-ps1.md: the BIOS loads the EXE over several frames, so a RAM patch made when a low address first matches is overwritten at higher addresses; wait ~60 frames after it appears.
- references/platform-ps1.md: this game prepares a message's glyphs when its handler starts, so a string viewer must inject text before the script reaches that message (later swaps draw as @).
- assets/warp.lua.template / scripts/scene_states.py: regen has no --route, so a warp that needs input must queue it with L.press; MASH and MASH_KEY are reserved as --var names (use WMASH and set them in Lua).
- references/setup.md: `emu.py --selfcheck` presses Start at frame 900 by default; this PS1 game sits on a memory-card message that ignores Start, so selfcheck needs `--frames 1200 --mash-key cross`.
- scripts/doctor.py: any `$SKILL` in AGENTS.md (even in prose explaining what it means) fails the instructions check; the template's own line 3 trips it, so rephrase it when filling the template.
- scripts/setup_repo.py: `--rom` takes one file; a multi-file disc (cue + several .bin) needs rom.sha1 written by hand, one line per file.
- SKILL.md / status.json template: a harness re-runs `check` without a POSIX shell (Windows), so `$SKILL`, `$(...)` and single quotes don't work there; point each check at a `tools/*.py` wrapper that imports `skill.py`.

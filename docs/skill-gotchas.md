# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- references/setup.md: `emu.py --selfcheck` presses Start at frame 900 by default; this PS1 game sits on a memory-card message that ignores Start, so selfcheck needs `--frames 1200 --mash-key cross`.
- scripts/doctor.py: any `$SKILL` in AGENTS.md (even in prose explaining what it means) fails the instructions check; the template's own line 3 trips it, so rephrase it when filling the template.
- scripts/setup_repo.py: `--rom` takes one file; a multi-file disc (cue + several .bin) needs rom.sha1 written by hand, one line per file.
- SKILL.md / status.json template: a harness re-runs `check` without a POSIX shell (Windows), so `$SKILL`, `$(...)` and single quotes don't work there; point each check at a `tools/*.py` wrapper that imports `skill.py`.

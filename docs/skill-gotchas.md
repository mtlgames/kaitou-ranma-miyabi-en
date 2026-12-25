# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- references/platform-ps1.md: the BIOS loads the EXE over several frames, so a RAM patch made when a low address first matches is overwritten at higher addresses; wait ~60 frames after it appears.
- references/platform-ps1.md: this game prepares a message's glyphs when its handler starts, so a string viewer must inject text before the script reaches that message (later swaps draw as @).
- assets/warp.lua.template / scripts/scene_states.py: regen has no --route, so a warp that needs input must queue it with L.press; MASH and MASH_KEY are reserved as --var names (use WMASH and set them in Lua).
- references/setup.md: `emu.py --selfcheck` presses Start at frame 900 by default; this PS1 game sits on a memory-card message that ignores Start, so selfcheck needs `--frames 1200 --mash-key cross`.
- scripts/doctor.py: any `$SKILL` in AGENTS.md (even in prose explaining what it means) fails the instructions check; the template's own line 3 trips it, so rephrase it when filling the template.
- scripts/setup_repo.py: `--rom` takes one file; a multi-file disc (cue + several .bin) needs rom.sha1 written by hand, one line per file.
- scripts/emu.py + assets/warp.lua.template: the library reads MASH before the warp script runs, so a mash set inside warp.lua never presses anything; queue the presses with L.press.
- scripts/emu.py: it runs scripts from another folder, so `dofile` of a repo path fails; pass a second `--script` instead.
- references/platform-ps1.md: armips replaces `equ` names in any letter case, also inside labels (a label `widths` breaks when `WIDTHS` is a -strequ name).
- references/platform-ps1.md §marker: a script VM can hide jumps in several opcodes; recompute them all before the marker build, or some scripts show no text. Test: grow every message by a different size and compare each jump's target instruction.
- references/pipeline.md §Marker: finding the marker text in the frame by the font's own pixels (tools/findtext.py) proves 29 boxes in 20 s without anyone reading shots; shoot only the frames near the known one.
- references/pipeline.md §Marker: overwrite each relocated string's old place with "!": jp_left.py then reports only real leftovers, and a missed pointer shows on screen.
- references/emulator-qa.md §Debug tool: scene proof bytes picked on the original can depend on the text (cursor position); pick them from dumps of the original and the marker build together.
- SKILL.md / status.json template: a harness re-runs `check` without a POSIX shell (Windows), so `$SKILL`, `$(...)` and single quotes don't work there; point each check at a `tools/*.py` wrapper that imports `skill.py`.
- references/pipeline.md §Checks: a harness may start `check` with an invalid stdin handle (Windows): any `subprocess` call that redirects stdout/stderr without `stdin=subprocess.DEVNULL` dies with WinError 6. Set it on every such call; children (emu.py, scene_states.py) then inherit a valid one.
- references/graphics.md §Edit and re-import: after clearing rectangles, list the cells that lost ink and got no English back (we wiped a ○ and a × that share the sheet with words); comparing one frame of the original and the build at the same input found it.
- references/translation.md: lines of nothing but dots have no Japanese letters, so `batches.py` never lists them, yet they carry a speaker tag that stays Japanese; compose them in code and test that every entry with a tag composes to something.
- scripts/qa_gate.py verdict (story pass): a verdict is stale as soon as any line of the chapter changes, so re-run the review agent on every chapter with an edited line. (SKILL.md, Ground rules: the file tools also drop a trailing space, so a tool merging agent-written TSV rows must put back a pad the Japanese ends with.) Never write a verdict yourself: we had a `fixed` command that marked chapters nobody had read again, and the phase review rejected it.
- assets/batches.py fix: a fix is copied to every entry with the same Japanese, whoever speaks it (a line for Koharu overwrote Reirin's third-person one); after a merge, list the changed ids the fix file doesn't name.
- references/pipeline.md §Width gate: text drawn enlarged (a size code) takes that many rows, too; our gate counted a double-size line as one, and a three-line title ran out of its window.
- references/graphics.md §Edit and re-import: before redrawing an image that the game shows in pieces, find how the pieces are placed (the layout table), not only what the sheet looks like: four quarters set apart for four kanji cut "Full Mastery" into "Fu / ll / Mas / tery".
- scripts/rectcover.py: it reports "joins art" for every cleared outline that touches a drawing; keep the list of waived rectangles in the repo and make the test fail on any new one, or real leftovers hide among them.
- references/pipeline.md §Checks: `jp_left.py --orig` compares the same offsets, so on a repacked archive it drops nearly every run and passes; give --orig only to files whose text does not move, scan the moved text unpacked without it, and plant a Japanese string once to see the gate fail.

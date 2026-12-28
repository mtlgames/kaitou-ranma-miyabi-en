# Kaitou Ranma Miyabi (PS1) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `~/.claude/plugins/marketplaces/retro-translation/skills/translate-retro-game/SKILL.md`; the skill directory is what `python tools/skill.py` prints). Read it before ROM, text or QA work. One-time after clone: `git config core.hooksPath tools/hooks`.

## Commands (run from repo root)
- Build:    `python -X utf8 build.py`        -> build/kaitou_ranma_miyabi_en.cue (checks the dump against `rom.sha1` first; `--marker`: every string shows its id, build/marker.cue; `--set ID=TEXT`; `--verify`: identity)
- Boxes:    `python -X utf8 tools/check_phase5.py` (marker build, width gate, every text box proven in the emulator; `tools/box_shots.py GROUP` for one)
- Check:    `python -X utf8 tools/check.py`  (rom hash + tests + lint; the pre-commit hook runs this); the finished build: `python -X utf8 tools/check_phase7.py`
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/kaitou_ranma_miyabi_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke` (before the first build: same on `"rom/Kaitou Ranma Miyabi (Japan).cue"`)
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/kaitou_ranma_miyabi_en.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='<name>'" --frames 4400 --sheet` (scenes: `tools/debug/scenes.tsv` or `script_<n>`; never ask the user to play to a scene)
- Strings:  `python -X utf8 tools/debug/view.py scn:N[:K] | raw:FILE@OFF ...` (shows them in the game's dialogue box; `--rom`/`--tree` for a build)
- All scenes: `python -X utf8 tools/check_phase2.py --rom <cue> --tree <tree>` (states and proof shots in `work/states/`)
- Release:  `python -X utf8 tools/release.py --version X.Y` (patch + verify; never publish without the user; `--force` rebuilds an existing version)
- Freezes:  `python -X utf8 tools/script_sweep.py [--down]` (every script from a warp, mashed through; run after any change to the inserter or asm; about 20 minutes)
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (published projects: lists rebuildable/downloadable files; `--yes` deletes)
- Pictures: `python -X utf8 tools/gfx.py preview GROUP` (redraws in `gfx/<group>.tsv`, `docs/re/graphics.md`); `python -X utf8 tools/scene_shots.py SCENE ... --jobs 6` (debug scenes of the English build -> `work/qa/look/sheet.png`)
- Reviews:  `python -X utf8 tools/review_batches.py bNNN ...` (batches), `python -X utf8 tools/story_pass.py run|list` (chapters; an edited line sends its chapter back to the reviewer), `python -X utf8 tools/review_gfx.py` (words in pictures); findings we don't follow: `docs/review-rulings.tsv`

## Paths
- Original disc: `rom/Kaitou Ranma Miyabi (Japan).cue` + Track 1 (MODE2/2352 data) + Track 2 (audio) .bin (gitignored; SHA-1s in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own copy in `tools/pcsx/` (PCSX-Redux QA fork, latest release, installed one in `tools/pcsx/SOURCE.txt`, https://github.com/mtlgames/pcsx-redux/releases; gitignored), BIOS `tools/bios/scph5500.bin`; disc tools `tools/mkpsxiso/` (v2.30), `tools/armips/` (v0.11.0), `tools/xdelta3/` (v3.1.0). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/` (JSON, English in `en`). Engine patch: `asm/`, `tools/insert.py`, limits in `docs/re/engine.md`. Box widths: `docs/boxes.tsv`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Boot: the game checks the memory card first (~frame 900-1200, "データがありません" box); cross dismisses it. Start does nothing there. `tools/routes/boot.txt` does this.
- Never pipe `emu.py` through tail/head: redirect to a file and read its exit code.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.

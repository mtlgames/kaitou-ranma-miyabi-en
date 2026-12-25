# Playtester brief - Kaitou Ranma Miyabi (PS1)

You play the English build turn by turn and report what a player would trip over. Play only: no edits to the repo,
no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md`, then return the whole report as your final message. Read long files in parts.

## Setup
Run from the repo root `C:/Users/nathan/Documents/translation/kaitou-ranma-miyabi-en`. In Git Bash:
`SKILL=$(python tools/skill.py)`. The build is `build/kaitou_ranma_miyabi_en.cue`. Never rebuild it.

A new session warps straight to a scene (`script_<n>` = scenario script n; named scenes are in
`tools/debug/scenes.tsv` and `tools/debug/warp.lua`: title_menu, dojo, town, map, dojo_menu, dojo_stats,
tournament, extra_menu, album, yabusame, yabusame_play, kenjutsu, kenjutsu_play, gameover, staff_roll):

```
python -X utf8 $SKILL/scripts/play.py work/qa/play/<name> --rom build/kaitou_ranma_miyabi_en.cue --bios tools/bios/scph5500.bin --script tools/debug/warp.lua --var "SCENE='script_13'" --wait 3000
python -X utf8 $SKILL/scripts/play.py work/qa/play/<name> circle                  # one press, wait
python -X utf8 $SKILL/scripts/play.py work/qa/play/<name> circle circle circle circle --gap 240 --every 80   # several pages, sheets
python -X utf8 $SKILL/scripts/play.py work/qa/play/<name> --back 2                # undo
```
Use one session folder per start scene. A warp can land on a black screen or a "Load the clear data?" box: wait
(`--wait 600`) or answer it (circle on "No").

## Controls
Circle confirms and advances text, cross cancels, d-pad moves the cursor, triangle/square open menus in places.
The memory-card box "no data" is dismissed with cross. Start does nothing there.

## The loop
Each call prints one PNG path. Read that PNG, then decide the next press. Never read a PNG in the same batch of
tool calls as the command that makes it. Batch presses only on dialogue you understand, with `--every` small enough
that no page goes unread. Stuck (same screen 3 calls after different inputs): try cross, then `--back`.

## Watch for
- Japanese left on screen (signs painted into background art stay Japanese by ruling; don't report them).
- Garbage or missing glyphs, text clipped or spilling out of its box, a word cut mid-word, a page ending
  mid-sentence with nothing following, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the
  option does, a choice whose answer doesn't fit the question.
- Freezes, black screens that never end, a cursor that doesn't move.
- A scene entered by warp lacks the story state before it: an odd background, missing sprite or default stat that
  only comes from that is not a bug. When unsure whether something is the original game's own behaviour, say so.

## Report
### Route
Each chapter or screen reached: start scene, steps used, roughly how many text pages you read.
### Issues
Most severe first, one line each:
`- [ ] <session> step NNNN - severity - screen - what is wrong - "quoted text as shown"`
Severity: blocker, text (Japanese, overflow, garbage, wrong name), wording. Write "none" if there are none.
### Notes
Anything a later playtester should know.

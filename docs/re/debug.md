# Debug tool: how the warps work

All verified by `tools/check_phase2.py` (43 scenes from a cold boot, proof shots in `work/states/`). Addresses
are RAM addresses in `SLPS_018.25`; `gp` = 0x8009BED8.

## Game flow

| Address | What |
|---|---|
| 0x80016F70 | main: init, title, new game, dojo loop |
| 0x80017108 | `jal 0x80058548` (title screen). The memory-card boxes come before it |
| 0x80017134 / 0x80017148 | new game: `jal 0x8002A48C` with a0 = 0 then 0xA5 (run script a0) |
| 0x8002F16C | dojo loop; mode at gp+0xBF4: 1 dojo, 2 town, 3 map, 11 ending selection (black from a fresh state) |
| 0x8002A48C | run script `a0`: loads SCENARIO entry to 0x800F8000; ip at gp+0xE24 |
| 0x8005A76C | ending scripts, numbers from the table at 0x8008F134 (239-282) |
| 0x8005C57C | staff roll (GRAPH 934-937) |
| 0x8005D2DC | extra (clear-data) menu loop: MG.FAR entry 0 at 0x80120000; sub-screens are entries 1 yabusame, 2 kenjutsu, 3 album, loaded to 0x80140000 then copied over |

Archive ids for the loader 0x80017D80(archive, index, flags, dest): 0 GRAPH, 1 SCENARIO, 2 SOUND, 3 MG,
4 MG0 (order of registration at 0x80016FD4). Loads are asynchronous: step 0x800176F8 until gp+0xBF6 = -1.

## Scripts that show graphics text

157 ends in the game-over card. 308 is a tournament card, then member selection and a fight (VS card,
quote sheets, command strips). The fight needs three members: records of 0x3C bytes at `*0x8009CBBC`, id at +0,
-1 = not recruited (`recruit` in warp.lua fills them).

## Controls found on the way

Dojo: Start opens 記録 / 呼出 / 設定; Square the stat table; R1 the side stat panels.

## Proof bytes

Script scenes use an opcode hash. The other scenes use one byte that differs from every other non-script scene,
picked by `tools/debug/flags.py` from RAM dumps of all of them on the original and on the marker build, so it doesn't
depend on the text. If `check_phase2.py` misses a scene that its picture shows, run flags.py again and put its
suggestions in `scene_table.py`.

## Scenes for the text boxes

`tools/debug/box_shots.tsv` names a scene, a string and a frame for every box in `docs/boxes.tsv`;
`tools/box_shots.py` boots them and finds the string in the picture. Warps that are only used there: `town_bag` (the
bag filled), `dojo_week` (orders given and the turn ended: ticker, week-end balloons), `album_full` and `extra_full`
(everything unlocked). `tools/debug/shot.py SCENE:FRAMES:MASH` shoots any scene of the marker build,
`trace.lua` logs the script position, `freeram.lua` finds unused RAM and `guard.lua` watches the font and strings.

A script warped to directly has no window if it relies on the script before it to open one (080, 300, 314): its text
sits at the top left on the original disc too.

## Not reached

Mode 11's ending flow. Ending scripts and every dialogue
string are reachable by script number and `view.py`. Add a scene when a later phase needs one.

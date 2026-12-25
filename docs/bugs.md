# Playtest reports

Agent playtest of the release candidate (2026-12-25, seven testers, `docs/playtester-brief.md`), all chapters.
Every report line is ticked: fixed, or ruled not a bug with the reason.

## Blocker

- [x] ch08 - script_90, "Leave it alone": game exception (pc 00100040) on the way to script 9. Fixed: opcode 0x1A is
  a jump and the inserter did not recompute it, so 2,086 flag branches were off wherever text had moved them
  (`tools/insert.py`, `docs/re/text.md`). `tools/script_sweep.py` now boots and presses through every script.

## Release candidate, last visual QA (2026-12-26)

- [x] dojo requests, status panels - "Health" crushed in its 17 px badge. Fixed: "Body" (D21).
- [x] status panels - "Wits" smeared into "Wts." in the small badge font. Fixed: words that fit are drawn one-bit,
  one size up (`tools/gfx.py`).
- [x] town - "You have no items." and "Where to?" sat left of where the Japanese is. Fixed: padded with spaces
  (`tools/compose.py` now keeps a line's leading spaces).
- [x] dojo menu - "Training" left of the button's middle. Fixed: moved 1 px left instead of 3.

## Script sweep on the release candidate (2026-12-26)

- [x] script_316, other answer: game exception. Not a bug of ours: it is the developers' picture viewer, run only by
  a debug menu that nothing calls, and it unpacks picture slot 0 (0x80140000) without loading it. The original does
  the same; its leftover bytes there happen to read as a small size, ours as 2.8 MB.

## Text

- [x] ch15, dojo, ch17c - dojo menu: "Training" and "Requests" cut by the neighbouring button's frame. Fixed: both
  narrowed, "Training" moved 3 px left and "Requests" 1 px right (`gfx/sprites.tsv`, `tools/gfx.py` NUDGE).
- [x] ch15, ch04 - order tags: "Teach" and "Train" reach past the cream tag. Fixed: all order words 18 px wide.

## Wording

- [x] sys, ch01 - "Give what?" reads badly. Fixed: "What order?".
- [x] ch01 - "Then this is the last time." Fixed: "That's the last one, then."
- [x] ch08 - "So, that's how it is." Fixed: "Well, that's that, then."
- [x] ch11 - "And this is the reason why..." Fixed: "So that's the reason behind it..."
- [x] ch01, ch10 - "Training" is both a dojo menu button and one order under it. Not changed: both are 稽古 in the
  original.
- [x] ch05 - one masked enemy is "Bandits" on the VS card and "Shadows" in the dialogue. Not changed: the Japanese
  speaker names differ between these scripts.
- [x] ch05 - six dots "......". Not changed: the original has two ellipses (…………), mapped one to one.
- [x] ch12 - space after a leading "...". Not changed: the dots are a line of their own in the original, and every
  such line reads the same way.
- [x] map - "There is nothing here." in an empty shop list. Not changed: it is 何もありません, also used for the bag.

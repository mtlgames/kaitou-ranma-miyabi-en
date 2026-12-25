# Visual-QA reviewer brief - Kaitou Ranma Miyabi

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text.
- When something looks wrong, compare with the JP original beside it (EN left | JP right when paired). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble mentally when checking alignment: a few
  pixels of misalignment are visible on full-scale frames and crops.

## Judge
An `issue` is any of:
- Japanese still visible in UI, menus, dialogue, captions, battle banners, quotes, staff roll, minigame text or cards (EXCEPT the standing non-bugs listed below);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout defects: a cursor or icon covering a letter; two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge; Japanese pixels left beside English;
- a list whose entries open a detail view with no opened entry on the sheet when that screen is supposed to show one;
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet;
- the game logo "快刀乱麻 雅" (series logo with no official English version, D5) and the ALU company logo;
- shop signs, hanging scrolls, plaques, noren curtains, lanterns and clothing crests painted into Edo background art and event CGs (D15: decorative scenery);
- the memory-card block title managed by the PS1 BIOS console screen;
- the dojo date tag format "Month N Week M" (D18);
- minigame single-cell abbreviations "pts", "sec", and "Mid" (D19);
- the monochrome round coin icon after Funds/Reward sums (replacing the kanji 両);
- narrow 2-line request cards (whose second line shares a row with the N/N counter) ending in a single short word;
- on the Sword Lesson rank prompts (rank_0, rank_7, rank_8, rank_14, rank_15), frame 5500 shows "Your rank" in EN while JP already advanced to the rank card; the EN rank card is verified separately in rank_*_2;
- scripts warped to directly without their preceding script opening a window (top-left text without box if the JP original does the same);
- placeholder developer-only images or portraits if any appear.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.

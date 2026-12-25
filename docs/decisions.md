# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

All of D1-D8 came from the owner's standing answers for unattended runs (harness prompt, 2026-12-13).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-13 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). Owner's standing answer. |
| D2 | 2026-12-13 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-13 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-13 | Abbreviations | engine work first (default), abbreviate | Default: full names and terms, engine work first; abbreviate only as a flagged last resort. |
| D5 | 2026-12-13 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. |
| D6 | 2026-12-13 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through checkpoints, report at the end. |
| D7 | 2026-12-13 | Existing saves / memory cards / savestates | user supplies, none | None provided; build the debug tool as usual. |
| D8 | 2026-12-13 | Review agent for independent reviews | this agent, other | Replaced by D9. `claude` (harness setting). Git identity already set; don't change it. |
| D9 | 2026-12-25 | Review agent for independent reviews | - | `antigravity:gemini-4-neon-high` (harness setting; wins over anything else here). |
| D10 | 2026-12-25 | Text font and renderer (the agent's default, owner may change it) | 8 px half-width BIOS letters; proportional font | Proportional, Ark Pixel 12px (OFL 1.1): about 40 letters a line instead of 30, and it matches the 16 px line height. |
| D11 | 2026-12-25 | Item names wider than the bag's 76 px column (the agent's default) | abbreviate; one column; scroll the selected name | Translate in full first. If names don't fit, change the list to one column or scroll the selected name (D4: engine work before abbreviations). Outcome: every item has a full-word name that fits (Sharaku Art, Takeuchi File, Tomesode), so no engine work was needed. |
| D12 | 2026-12-25 | Name readings the script and the web disagree on (the agent's default) | - | The game's own furigana wins: 花房 is Hanafusa (はなふさ), 雪芽 Fuyume, 麗琳 Reirin. 炎羅 and others without furigana: plain Hepburn. |
| D13 | 2026-12-25 | What `en` holds (the agent's default) | the whole engine string; words only | Words only: `tools/compose.py` adds speaker tag, colours and page ends and wraps to the measured box, so a font or box change needs no text edits. Identical Japanese strings share one translation. |
| D14 | 2026-12-25 | Terms with several fair choices (the agent's default) | - | 上様 "Your Highness" (it must be cut off as "Your High--"); 新の字 "Shinny" (must differ from 新さん "Shin-san"); 活人剣 / 殺人剣 "Life-Giving / Death-Dealing Sword"; よろず屋 "Yorozuya", a shop name like Echigoya and Masuya. |
| D15 | 2026-12-25 | Shop signs, plaques and scrolls painted into backgrounds and event pictures, 43 images (the agent's default, owner may change it) | redraw; keep | Keep. They are Edo scenery, most a few pixels high, and the menus and dialogue name each place in English. D5's list (titles, menus, banners, cards) is redrawn in full. The largest signs, if the owner wants them: GRAPH/0052, 0055, 0061, 0747, 0748. |
| D16 | 2026-12-25 | Staff names in the redrawn credits (the agent's default) | - | Kanji names with no known English spelling take the likeliest reading in Hepburn, given name first (D1, D2). They are guesses until someone checks them. |
| D17 | 2026-12-25 | Reviewers' findings we don't follow | - | Listed with the reason in `docs/review-rulings.tsv`; `tools/check_phase6.py` fails on any other open Critical or Important one. Minors go to `docs/polish.md` for phase 7. |
| D18 | 2026-12-25 | The month on the dojo's date tag (the agent's default) | "First Month Week 1"; "1st Month"; "Month 1" | "Month 1 Week 1". The tag is 80 px wide: "Twelfth Month Week 4" needs 105. Same numbering as the script's "First Month" to "Twelfth Month"; Western month names (January) contradict it and are never used. |
| D19 | 2026-12-25 | Abbreviations in single picture cells of the minigames (D4's last resort, flagged) | full word at an unreadable width; redraw the balloon code | `pts` (16 and 24 px cells), `sec` and `Mid` (24 px cells). "Middle" would need 40 px, "points" and "seconds" more, and the games place each cell by itself. The help text says "Mid" too, so it matches the call. |
| D20 | 2026-12-25 | Large title lines that need more rows than their box has (the agent's default) | abbreviate; normal letter size | Normal size (`tools/compose.py`, head_for): "Martial Arts Tournament / Fourth Month" at double size ran out of the window. |
| D21 | 2026-12-26 | The stat 体 (the agent's default, owner may change it) | Health, in the 17 px badge; Body; HP | "Body", badge and status screen. "Health" had to be squeezed until the visual QA could not read it; "Body" is a full word (D4) and as fair a reading of 体 beside Vigor, Wits and Charm. |

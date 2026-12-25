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
| D11 | 2026-12-25 | Item names wider than the bag's 76 px column (the agent's default) | abbreviate; one column; scroll the selected name | Translate in full first. If names don't fit, change the list to one column or scroll the selected name (D4: engine work before abbreviations). |
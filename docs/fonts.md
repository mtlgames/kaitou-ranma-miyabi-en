# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/ark12.txt` | Ark Pixel Font by TakWolf, 12px proportional, Latin, 2026.11.10 (https://github.com/TakWolf/ark-pixel-font) | SIL OFL 1.1 (`fonts/ark-pixel-OFL.txt`) | yes, as rendered glyphs; ship the licence text in the README or zip | all text drawn by the game's text engine | baked to dots by `tools/bake_font.py`; 95 ASCII letters and 23 symbols |

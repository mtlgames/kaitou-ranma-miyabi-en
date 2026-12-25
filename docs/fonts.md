# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/ark12.txt` | Ark Pixel Font by TakWolf, 12px proportional, Latin, 2026.11.10 (https://github.com/TakWolf/ark-pixel-font) | SIL OFL 1.1 (`fonts/ark-pixel-OFL.txt`) | yes, as rendered glyphs; ship the licence text in the README or zip | all text drawn by the game's text engine | baked to dots by `tools/bake_font.py`; 95 ASCII letters and 23 symbols |
| `fonts/PTSansNarrow-Regular.ttf`, `fonts/PTSansNarrow-Bold.ttf` | PT Sans Narrow by ParaType, from Google Fonts (https://github.com/google/fonts, ofl/ptsansnarrow) | SIL OFL 1.1 (`fonts/PTSansNarrow-OFL.txt`) | yes, as pixels; ship the licence text | redrawn menu words, labels, staff roll | none |
| `fonts/KaushanScript-Regular.ttf` | Kaushan Script by Impallari Type, from Google Fonts (ofl/kaushanscript) | SIL OFL 1.1 (`fonts/KaushanScript-OFL.txt`) | yes, as pixels; ship the licence text | brush lettering: name plates, titles, loading, game over | none |
| `fonts/Anton-Regular.ttf` | Anton by Vernon Adams, from Google Fonts (ofl/anton) | SIL OFL 1.1 (`fonts/Anton-OFL.txt`) | yes, as pixels; ship the licence text | banners, buttons and calls in the minigames | none |

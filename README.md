# Kaitou Ranma Miyabi English translation

Unofficial English fan translation of **Kaitou Ranma Miyabi** (快刀乱麻 雅, PlayStation, Imadio, 1999, SLPS-01825): the
source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues): untranslated text, typos, overflow, crashes. Attaching a memory card save
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story | Translated |
| Menus, items, system messages, minigames and their help | Translated |
| Graphics with text (menus, banners, cards, staff roll) | Translated |
| Title logo, shop signs painted into backgrounds | Left in Japanese |
| Songs, voices, opening movies | Left in Japanese (the movies are not subtitled) |

Known issues: none known; see [Issues](../../issues) for reports. The patch was tested in PCSX-Redux, not on a console.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `gfx/` | The redrawn pictures, as drawing instructions. |
| `asm/` | Engine patch (proportional font, menu layout). |
| `tools/` | Python build chain: extract, insert, check, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched disc

Needs Python 3.12+, `pytest`, mkpsxiso and armips under `tools/` (see `AGENTS.md`) and your own dump of the Japanese
game in the Redump layout.

```sh
git clone https://github.com/mtlgames/kaitou-ranma-miyabi-en
cd kaitou-ranma-miyabi-en
# copy your dump to rom/ (the build refuses any other dump, see rom.sha1):
#   Kaitou Ranma Miyabi (Japan) (Track 1).bin  421,480,752 bytes, SHA-1 0ace1e9ff9ee87bed295057f0cfd3dd5c7eafd8a
#   Kaitou Ranma Miyabi (Japan) (Track 2).bin   43,690,752 bytes, SHA-1 b33cf763e31f08a09b8ee62d79854b52547f6a04
#   Kaitou Ranma Miyabi (Japan).cue
python -X utf8 build.py                               # -> build/kaitou_ranma_miyabi_en.cue
python -X utf8 tools/check.py                         # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` belongs to the game's rights holders and is
included only so the translation can be checked against it. Kaitou Ranma Miyabi is (c) its rights holders (published by
Imadio); this project is not affiliated with them. Do not share patched discs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.

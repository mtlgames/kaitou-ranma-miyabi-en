# Translator brief - Kaitou Ranma Miyabi (PS1, 1999)

You translate part of the Japanese script of Kaitou Ranma Miyabi into English for a fan patch: a period comedy with sword duels, in which timid
Shinjuro, 15, must run his absent father's dojo in Edo for a year.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next. Do all
translation yourself, line by line, from the Japanese; no scripts that generate text, no subagents.
Read files over ~4 KB in parts (Read with offset/limit, about 40 batch lines at a time); a whole read, or shell output over ~4 KB, comes back cut.

## Read first
1. `docs/style-reference.md` - who sounds how, with approved pairs. Match these voices.
2. `docs/synopsis.md` - plot, routes, who is who, what is hidden until when. Never give a reveal away earlier than the Japanese does.
3. The story notes your dispatch names (`docs/story/...`): the summary of your scenes, and the puns with English versions that work. Its spellings
   lose to `glossary.md`.
4. `glossary.md` (rulings and style rules at the top), and `build/terms_<batch>.txt`: the binding terms of this batch.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`. `/` separates the lines of one box: translate the box as one utterance. Lines are in story
order: use neighbours for context. An empty speaker means the box shows no name: narration, or the last speaker going on. A Japanese line that
already occurred earlier in the script is not in the batch, so the order can have holes; to see a whole scene, with the English so far, run
`python -X utf8 tools/story_dump.py 54 --en --out work/tl/ctx_<batch>.txt` (scenario 54, `54-56` or `graph:27`) and Read that in parts.
`limit` is about how many characters fit in all lines together (`N/line`: in each line).

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order.
- **Words only.** No speaker name, no colours, no page ends: the build adds those and wraps the lines. Don't break lines yourself.
- ` / ` (space slash space) only where a break must stay: verse, signs, lists.
- **Boxes `choice*`, and strings with はい　いいえ, are one answer per line**: write exactly as many ` / ` parts as the Japanese has, in the same
  order. If the first line is a question or heading, it stays the first line. Indents in front of answers are not needed.
- Codes inside the Japanese text (`#1`, `&060`, `<2`, `/P`, `%s`, `%d`) must be copied, each one, at the matching place.
- Plain ASCII: straight quotes, `...`, `--` for a dash. No `~`, no accents, no tabs.

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported id until it prints OK. One line:
`python -X utf8 tools/batches.py fit --id scn:001:000 "New wording"`. A glossary complaint means: use that term. If the term would be wrong in
that line (an idiom, a different meaning), leave the better English and report the id as UNSURE. Shorten by rewording, never by abbreviating.

## Style
- Natural spoken English that a good game script would have. Keep the information, the order of ideas and the joke; adapt idiom, not meaning; add
  nothing, skip nothing. No translator notes.
- Keep the speaker audible. A line any speaker could have said is a mistake. Grunts, stammers and drawn-out vowels are part of the voice.
- Sentences run on from box to box: when the Japanese splits one sentence over two boxes, the two English boxes must read as one sentence too.
- Honorifics stay (Yoshino-san, Shinjuro-dono), given name first. A name without honorific stays bare.
- `……` alone is `...`. Pauses inside a line: `...` as often as the Japanese has a real pause, not after every word.
- Vary とほほ, ふふっ and はっはっは as the style reference says; no romanised interjections ("Ara", "Ehehe").
- Sound effects: `*Slam!*`.
- Most of the cast is under 18. Crushes and teasing are innocent comedy: choose the innocent wording.
- The same Japanese phrase gets the same English inside your batches; for stock lines see "Lines said twice" in the style reference.

## Consistency
Never edit `glossary.md` or anything but your own output files. For a recurring name or term not in it, pick a form, use it consistently, report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.

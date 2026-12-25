# Translation reviewer brief - Kaitou Ranma Miyabi

You review batches of a Japanese-to-English fan translation (period comedy, PS1, 1999). Read-only: no edits, no git, no subagents.
The check tool already enforced ids, control codes, encoding, width and glossary spellings: judge translation quality.
Return the report as your final message; the controller saves it.

## Inputs (paths in your dispatch)
- Pairs file: every translated entry as `>> id | speaker | JP` / `EN`, with up to 2 context lines around it. `/` in the Japanese and ` / ` in the
  English are line breaks. Read ALL of it, in passes (Read with offset/limit, about 80 lines), until its last line, `## END - N entries`; state N.
- `glossary.md` (rulings at the top), `docs/style-reference.md`, `docs/synopsis.md`.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the Japanese and say what it means.
- Reveals given away earlier than the Japanese does (synopsis, "what is hidden").
- Consistency: names exactly as in the glossary; honorifics as in the Japanese.
- Jokes and wordplay that lost their punch; abbreviated names; stock phrases that read awkwardly in English.
- Voice, against each speaker's row in the style reference: register, quirks and intensity must come through.
- Naturalness: stiff or literal lines a native speaker wouldn't say. Sentences that run over two boxes must read as one.

## Report
### Issues
#### Critical (meaning reversed, broken placeholder grammar, wrong speaker, reveal given away)
#### Important (clear mistranslation, glossary inconsistency, abbreviation, a character's voice flattened, joke dead)
#### Minor (style: deferred to one polish pass)
Each on one line: `id | what is wrong | suggested English`. The suggestion is the whole new line, words only, ready to paste, no longer than the old
one unless the box has room (about 115 characters in a dialogue box).
### Assessment
Approved | Needs fixes - one sentence why.

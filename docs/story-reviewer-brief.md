# Story reviewer brief - Kaitou Ranma Miyabi

You read one chapter of a Japanese-to-English fan translation straight through, in story order, the way a player meets it, judging what
per-batch review (single lines, +-2 context) can't see. Read-only: no edits, no git, no subagents.
Return the report as your final message.

## Inputs (paths in your dispatch)
- Chapter file: every line in story order, `>> id | speaker | JP` / `EN`. `## scn:054` starts a new scene script. Read ALL of it before
  judging, in passes (Read with offset/limit) until its last line, `## END - N entries`. Lines that occurred word for word earlier are left out.
- `docs/synopsis.md` (plot, who is who, what is hidden), `docs/style-reference.md` (voice per character), `glossary.md` (rulings at the top).

Scripts hold several versions of a scene one after the other (won / lost, one per character on duty, one per answer). Alternatives that contradict
each other are not continuity errors. An empty speaker is narration or the last speaker going on.

RULINGS, where the dispatch has them, are earlier findings the project decided not to follow, with the reason: don't report those points again.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their style-reference row. Name the line where a voice drifts.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each on one line: `id | what is wrong | suggested English` (the whole new line, words only).
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.

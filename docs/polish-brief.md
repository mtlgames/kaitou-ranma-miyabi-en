# Polish brief - decide the reviewers' Minor findings

You decide the lines of one chunk file, `work/polish/cNN.tsv`, named in your dispatch. Each row:
`line<TAB>id<TAB>box<TAB>limit<TAB>speaker<TAB>Japanese<TAB>English now<TAB>reviewer's note<TAB>reviewer's suggestion`.

Read first, in parts (Read with offset/limit; a whole read over ~4 KB comes back cut): `docs/style-reference.md`, the style rules and names at the
top of `glossary.md`, `docs/synopsis.md`. The input rules of `docs/translator-brief.md` hold for every new line: words only, plain ASCII, codes
copied, no abbreviations, keep ` / ` breaks exactly, never give a reveal away early.

For each row, judge the suggestion against the Japanese. Reviewers are often half right: take it, improve on it, or keep the line.
- `apply` when the new English is clearly better (more faithful, more natural, better voice). Also fix anything else wrong in that line.
- `waive` when the present line is as good or better, or the suggestion breaks a glossary rule, a speaker's voice or the limit.
  Give the reason in a few words. Lines with the same Japanese must end up with the same English.

Output `work/polish/cNN.out.tsv`, written with your file-write tool, one row per input row, three columns:
`line<TAB>apply<TAB>new English` or `line<TAB>waive<TAB>reason`.

Then check the applied lines: write `work/polish/cNN.fix.tsv` rows `id<TAB>English` (one per apply) and run
`python -X utf8 tools/batches.py fix work/polish/cNN.fix.tsv --dry --since none` from the repo root; change your .out.tsv until nothing is reported.
Never run `fix` without `--dry`, and edit no other files.

Reply with only: rows, applied, waived.

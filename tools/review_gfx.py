"""Review of the words drawn into pictures (gfx/*.tsv) against the survey's Japanese, by the review agent.

    python -X utf8 tools/review_gfx.py [--agent antigravity:gemini-4-neon-high]

Sends the style reference, the glossary, the decisions and, per image, the Japanese of docs/re/graphics.tsv beside the
English of every group; the answer goes to work/review/gfx.report.md. Fix or rule its Critical and Important findings.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))

import gfx  # noqa: E402
from skill import SKILL  # noqa: E402

OUT = ROOT / "work/review/gfx.report.md"
ASK = """You review the English drawn into the pictures of a Japanese-to-English fan translation. Everything you need is in this
message: do not open files, do not run commands. `##` names an image, `JP` its Japanese (parts separated by `;`), then the English rows in
the order they are drawn (" / " is a line break). The cells are small: judge meaning, the speaker's voice (style reference), glossary
terms and naturalness, not length. Duel quotes: 0717 Shinjuro, 0718 Yoshino, 0719 Koharu, 0720 Sana, 0721 Miren, 0722 Reirin, 0723
Makabe, 0724 Takemaru, 0725 Kabutoyama, 0726 onwards other fighters.
Answer in this format only, `(none)` for an empty heading, one line per finding `image | what is wrong | suggested English`:
#### Critical (wrong meaning, wrong speaker)
#### Important (voice, glossary, a joke lost, unnatural English)
#### Minor
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why."""


def pairs():
    survey = {r["name"]: r["japanese_text"] for r in gfx.rows(ROOT / "docs/re/graphics.tsv")}
    out = []
    for group in gfx.groups():
        images = {}
        for r in gfx.rows(gfx.GFX / f"{group}.tsv"):
            if r["text"] and not r["text"].startswith("px:"):
                images.setdefault(r["image"], []).append(r["text"])
        for names, texts in images.items():
            out += [f"## {names} ({group})", "JP " + " | ".join(dict.fromkeys(survey.get(n, "?") for n in names.split())), *texts, ""]
    out += ["## menu words (GRAPH/0000-0003)", *(r["text"] for r in gfx.rows(gfx.GFX / "sprites.tsv"))]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--agent", default="antigravity:gemini-4-neon-high")
    args = ap.parse_args()
    parts = [ASK] + [f"===== {n} =====\n" + (ROOT / n).read_text(encoding="utf-8") for n in ("docs/style-reference.md", "glossary.md", "docs/decisions.md")]
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), args.agent, "--out", str(OUT)], cwd=ROOT,
                       input="\n\n".join([*parts, "===== PICTURES =====\n" + pairs()]), capture_output=True, text=True, encoding="utf-8")
    print(OUT if r.returncode == 0 else r.stderr[-500:])
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()

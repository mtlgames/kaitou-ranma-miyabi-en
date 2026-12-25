"""From the English in script/ to the engine's strings."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import boxgroups  # noqa: E402
import compose  # noqa: E402


def entry(jp, en=""):
    return {"id": "scn:999:000", "jp": jp, "en": en, "status": "todo", "box": "dlg_frame", "speaker": ""}


@pytest.mark.parametrize("jp, en", [
    ("……。", "..."), ("…………。", "......"), ("………………。", "........."), ("……！？", "...!?"), ("……はい。", ""), ("/N", "")])
def test_a_line_of_dots_needs_no_translation(jp, en):
    assert compose.words(entry(f"#1＜真壁重蔵＞#0/N{jp}/P")) == en


def test_a_silent_speaker_gets_an_english_name():
    assert compose.compose(entry("#1＜真壁重蔵＞#0/N…………。/P")) == "#1＜Juzo Makabe＞#0/N....../P"


@pytest.mark.parametrize("en, size", [("Final / vs. Genbukan", 2), ("Martial Arts Tournament / Fourth Month", 1)])
def test_enlarged_letters_shrink_when_they_need_too_many_rows(en, size):
    """dlg_tall holds five rows, so two lines of double size."""
    title = {**entry("#0<2武芸大会　卯月/P", en), "id": "scn:308:000", "box": "dlg_tall"}
    assert compose.compose(title).startswith(f"#0<{size}")
    assert not compose.problems(title, en)
    assert compose.problems(title, en + " / One / More / Line / And / Another")


def test_nothing_japanese_is_left_out_of_the_build():
    """An entry that composes to nothing keeps its original bytes, so it must hold no words, names or dots."""
    left = []
    for path in sorted((ROOT / "script").rglob("*.json")):
        for e in json.loads(path.read_text(encoding="utf-8")).get("entries", []):
            if boxgroups.group(e) != "save_title" and not compose.compose(e) and re.search(r"[＜…ぁ-んァ-ヶ一-龠]", e["jp"]):
                left.append(e["id"])
    assert not left

"""Which box each string is drawn in, and that box's measured width in pixels (docs/boxes.tsv)."""
import bisect
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOXES = ROOT / "docs" / "boxes.tsv"
# Glyph-preload strings: the engine loads these letters once and draws labels made of them without a check of their
# own, so they list every letter a label can use, and the two symbols of an empty save slot.
PRELOAD = "".join(chr(c) for c in range(0x20, 0x7F) if chr(c) not in "/#&<")
SAVE_SLOT = "－＿"

# SLPS_018.25: first address of each run of strings -> the box it is drawn in
EXE_GROUPS = [
    (0x800123E4, "save_title"), (0x800124DC, "memcard"), (0x80012944, "preload"), (0x80012BF4, "dojo_notice"),
    (0x80012C48, "dojo_prompt"), (0x80012C60, "town_talk"), (0x80013910, "preload"), (0x80013974, "debug_label"),
    (0x80013CDC, "person"), (0x80013DE8, "confirm"), (0x80013DF8, "item_notice"), (0x80013E24, "ticker"),
    (0x80014174, "request"), (0x80014514, "item"), (0x8009BF6C, "week_label"), (0x8009BFC4, "dojo_prompt"),
    (0x8009C120, "debug_label"),
    (0x8009C1C8, "person"), (0x8009C20C, "place"), (0x8009C2A8, "school"), (0x8009C2D8, "item"),
]
GRAPH_GROUPS = {25: "dojo_balloon", 26: "town_balloon"}  # the other tables are town_talk


def group(entry):
    kind, _, rest = entry["id"].partition(":")
    if kind == "exe":
        starts = [a for a, _ in EXE_GROUPS]
        return EXE_GROUPS[bisect.bisect_right(starts, int(rest, 16)) - 1][1]
    if kind == "graph":
        return GRAPH_GROUPS.get(int(rest.split(":")[0]), "town_talk")
    if rest == "001:002c":
        return "mg_help_title"  # drawn 48 px further right than the lines under it
    return entry["box"]


def preload_charset(entry):
    return PRELOAD + (SAVE_SLOT if entry["id"] == "exe:80012944" else "")


@lru_cache(None)
def limits():
    """{group: (px per line, px of the last line)} from the note column: "240px, last line 224px, 3 lines ..."."""
    out = {}
    for line in BOXES.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            name, _wrap, _cells, _shot, note = line.split("\t")
            full = int(re.match(r"(\d+)px", note).group(1))
            last = re.search(r"last line (\d+)px", note)
            out[name] = full, int(last.group(1)) if last else full
    return out


def limit(entry):
    return limits()[group(entry)]

"""Marker text: every string replaced by its id and filler at the full width of its box (build.py --marker).

The line and control-code structure of the Japanese stays, so paging, colours, pauses and choices behave as before.
Speaker tags of the nine matched names keep a name the game can match (0x80024E14 compares the tag with the name
strings at 0x80090748); every other speaker is "Speaker".
"""
import re

import boxgroups
import entext

FILLER = "The quick brown fox jumps over the lazy dog and runs back again "
# working spellings for the marker build only; the glossary decides the final ones
NAMES = {
    "楯岡新十郎": "Shinjuro Tateoka", "琴原淑乃": "Yoshino Kotohara", "藤城小春": "Koharu Fujishiro",
    "小石川紗奈": "Sana Koishikawa", "花房美憐": "Miren Hanabusa", "麗琳": "Reirin", "真壁重蔵": "Juzo Makabe",
    "穂村武丸": "Takemaru Homura", "兜山大悟": "Daigo Kabutoyama",
}
SCENE_MENU_LINE = 108  # pixels: 11 lines this long fill the 251 bytes of one message
# every line at full width would overfill the script buffer: only the first line of a message is
LONG_SCRIPTS = {"054", "077", "078", "079", "080", "090", "103", "313"}
# one message shows every glyph of the font, and two and three spaces in a row
TORTURE_ID = "scn:000:001"
TORTURE = ("!\"#$%&'()*+,-./0123456789:;<=>?@[\\]^_`/N"
           "ABCDEFGHIJKLMNOPQRSTUVWXYZ{|}~/N"
           "abcdefghijklmnopqrstuvwxyz  two   three/N"
           "“”‘’…–—é·×○△□→←↑↓♥★♪/P")
TAG = re.compile(r"((?:#\d)*)＜([^＞]*)＞")


def short_id(ident):
    kind, _, rest = ident.partition(":")
    return {"scn": "s", "graph": "g", "mg": "m", "exe": "e"}[kind] + rest.replace("800", "", 1).lstrip("0")


def fill(head, limit):
    """head plus filler, as wide as the limit allows, ending on a visible letter."""
    text, k = head, 0
    while entext.width(text + FILLER[k % len(FILLER)]) <= limit:
        text += FILLER[k % len(FILLER)]
        k += 1
    while text.endswith(" ") and entext.width(text[:-1] + "n") <= limit:
        text = text[:-1] + "n"
    return text


def marker(entry, limit=None):
    """The marker for one entry, or "" to keep the Japanese (data that is not text)."""
    if entry["status"] == "data":
        return boxgroups.preload_charset(entry)
    if boxgroups.group(entry) == "save_title":
        return ""  # the memory card's block title: the console's card screen reads it as Shift-JIS
    if entry["id"] == TORTURE_ID:
        return TORTURE
    if entry["jp"] in NAMES:
        return NAMES[entry["jp"]]
    limit, last = (limit, limit) if limit else boxgroups.limit(entry)
    if boxgroups.group(entry) in ("choice_scene_menu", "dlg_scene_menu"):
        limit = last = min(limit, SCENE_MENU_LINE)
    head, out = "[" + short_id(entry["id"]) + "]", []
    parts = re.split(r"(/N)", entry["jp"])
    while len(parts) > 1 and not entext.width(re.sub(r"[^ -~]", "x", parts[-1])):
        parts[-2:] = [parts[-2] + parts[-1]]  # a closing "/N", "/P" or "&060" on a line of its own
    for k, line in enumerate(parts):
        if k == len(parts) - 1:
            limit = min(limit, last)
        if line == "/N":
            out.append(line)
            continue
        tag = TAG.match(line)
        if tag:
            out.append(f"{tag.group(1)}＜{NAMES.get(tag.group(2), 'Speaker')}＞")
            line = line[tag.end():]
        codes = [t for kind, t in entext.tokens(line) if kind == "ctl"]
        letters = [t for kind, t in entext.tokens(line) if kind == "chr"]
        tail = [c for c in codes if c[0] in "/&"]
        out += [c for c in codes if c not in tail]
        if letters:
            if "%s" in line:
                head = "%s" + head
            size = max([int(c[1]) for c in codes if c[0] == "<"], default=1)
            out.append(fill(head, limit // size))
            head = ""
            if entry["id"].split(":")[1] in LONG_SCRIPTS:
                limit = 60
        out += tail
    return "".join(out)

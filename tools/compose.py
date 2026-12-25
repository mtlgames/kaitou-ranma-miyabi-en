"""From the English in script/ to the string the engine draws, and back to what a translator sees.

`en` holds only the words: no speaker tag, no opening colour, no page end, no line breaks. This module adds the parts
the Japanese has around its text and wraps the words to the box's measured width:

    jp  #3＜楯岡新十郎＞#0/Nあれ、向こうに人だかりが/Nできている。/P
    en  Huh? There's a crowd over there.
    ->  #3＜Shinjuro Tateoka＞#0/NHuh? There's a crowd over there./P

` / ` in `en` is a break that must stay. In a LINEWISE string (answers, menus) every line is one record: the engine
picks answers by line number (opcode 0x16), so `en` has exactly the Japanese lines. `--` becomes a dash.

    python -X utf8 tools/compose.py ID ...      # the composed string and its line widths
"""
import json
import re
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "tools"))

import boxgroups  # noqa: E402
import entext  # noqa: E402

BREAK = " / "
MESSAGE_BYTES = 251
SPEAKERS = ROOT / "tbl" / "speakers.tsv"
HEAD = re.compile(r"((?:#\d|<\d|/N)*)(?:＜([^＞]*)＞((?:#\d|<\d|/N)*))?")
TAIL = re.compile(r"(?:/N|/P|&\d{3}|#\d)*$")
YES_NO = "はい　いいえ"
STUB_COST = 10 ** 7
SILENCE = re.compile(r"[　 ]*([…‥・]+)。?([！？]*)[　 ]*")
MARKS = str.maketrans("！？", "!?")


@lru_cache(None)
def speakers():
    rows = [r.split("\t") for r in SPEAKERS.read_text(encoding="utf-8").splitlines() if r and r[0] != "#"]
    return {jp: en for jp, en in rows}


def linewise(entry):
    return boxgroups.group(entry).startswith("choice") or YES_NO in entry["jp"]


def parts(entry):
    """(codes and tag before the text, [Japanese lines], codes after it)."""
    jp = entry["jp"]
    if re.search(r"[^/]P$", jp):  # two messages in the original lost the slash of their /P
        jp = jp[:-1] + "/P"
    m = HEAD.match(jp)
    head, name, after, start = m.group(1), m.group(2), m.group(3), m.end()
    if name is None or name not in speakers():
        start = m.end(1)
    rest = jp[start:]
    cut = TAIL.search(rest).start()
    if name in speakers():
        if "/N" not in after and rest[:cut]:
            after += "/N"
        head += f"＜{speakers()[name]}＞{after}"
    return head, rest[:cut].split("/N"), rest[cut:]


def jp_text(entry):
    """The Japanese a translator sees: lines joined by "/"."""
    return "/".join(parts(entry)[1])


@lru_cache(None)
def rows_of(group):
    """Lines the box holds, from its note in docs/boxes.tsv."""
    for line in boxgroups.BOXES.read_text(encoding="utf-8").splitlines():
        if line.startswith(group + "\t"):
            note = line.split("\t")[4]
            return max([int(n) for n in re.findall(r"(\d+) (?:lines?|at most)\b", note)], default=1)
    raise KeyError(group)


def measure(line, scale):
    return entext.width(f"<{scale}{line}" if scale > 1 else line)


def wrap(text, full, last, scale=1):
    """The fewest lines that hold the words, then the evenest; no single short word left on the last line."""
    words = text.split()
    if not words:
        return [""]
    words[0] = " " * (len(text) - len(text.lstrip(" "))) + words[0]  # spaces that centre a line stay
    best = {len(words): (0, 0, None)}
    for i in range(len(words) - 1, -1, -1):
        options = []
        for j in range(i + 1, len(words) + 1):
            px = measure(" ".join(words[i:j]), scale)
            end = j == len(words)
            room = last if end else full
            if px > room and j > i + 1:
                break
            n, cost, _ = best[j]
            if end:
                cost += STUB_COST if i and (px < full * 0.15 or j - i == 1) else 0
            else:
                cost += (full - px) ** 2
            options.append((n + 1, cost, j))
        best[i] = min(options)
    out, i = [], 0
    while i < len(words):
        j = best[i][2]
        out.append(" ".join(words[i:j]))
        i = j
    return out


def scale_of(head):
    return max([int(n) for n in re.findall(r"<(\d)", head)], default=1)


def head_for(entry, en):
    """The codes before the text; enlarged letters (<2) go back to normal size where the English needs more rows than
    the box has at that size (the tournament's title page)."""
    head, jp, _ = parts(entry)
    scale = scale_of(head)
    if scale == 1 or linewise(entry):
        return head
    full, last = limits(entry)
    pieces = en.replace("--", "—").split(BREAK)
    n = sum(len(wrap(p, full, last if k == len(pieces) - 1 else full, scale)) for k, p in enumerate(pieces))
    above = head.count("/N")
    room = max(rows_of(boxgroups.group(entry)), above + len(jp) * scale)
    return head if above + n * scale <= room else re.sub(r"<\d", "<1", head)


def limits(entry):
    """(px of a line, px of the last line)."""
    group = boxgroups.group(entry)
    full, last = boxgroups.limits()[group]
    return (full, 80) if group == "request" else (full, last)  # a request's second line shares its row with a count


def words(entry):
    """The entry's English; a line of nothing but dots has none in script/ and is written here, three for each ……."""
    if entry.get("en"):
        return entry["en"]
    silent = SILENCE.fullmatch("".join(parts(entry)[1]))
    return "..." * max(1, len(silent[1]) // 2) + silent[2].translate(MARKS) if silent else ""


def body_lines(entry, en):
    """The lines of text, without tag and end codes."""
    en, group = en.replace("--", "—"), boxgroups.group(entry)
    if group == "ticker":  # the game puts a name right before it
        return [en if en[0] in ":,'" else " " + en]
    if group.startswith("mg_help"):  # one string per line, indented by hand
        return [en]
    pieces = en.split(BREAK)
    if YES_NO in entry["jp"] and pieces[-1] == "Yes No":  # the cursor jumps to where いいえ starts, three cells in
        pieces[-1] = "Yes" + " " * round((48 - entext.width("Yes")) / entext.width(" ")) + "No"
    if linewise(entry):
        return pieces
    scale = scale_of(head_for(entry, en))
    full, last = limits(entry)
    out = []
    for k, piece in enumerate(pieces):
        out += wrap(piece, full, last if k == len(pieces) - 1 else full, scale)
    return out


def compose(entry):
    """The engine's string for an entry, "" without English."""
    en = words(entry)
    if entry["status"] == "data":
        return boxgroups.preload_charset(entry)
    if boxgroups.group(entry) == "save_title":
        return ""  # full-width Shift-JIS for the console's card screen: tools/insert.py writes it
    head, jp, tail = parts(entry)
    if jp == [""] and "＜" in head:
        return head + tail  # a speaker tag and nothing said
    if not en:
        return ""
    return head_for(entry, en) + "/N".join(body_lines(entry, en)) + tail


def problems(entry, en):
    """Why this English can't be drawn in its box: too wide, too many lines, too long, wrong line count."""
    if boxgroups.group(entry) == "save_title":
        return [] if len(en) <= 32 else ["over 32 characters"]
    _, jp, tail = parts(entry)
    head, got = head_for(entry, en), body_lines(entry, en)
    full, last = limits(entry)
    out, scale = [], scale_of(head)
    if linewise(entry) and len(got) != len(jp):
        return [f"has {len(got)} lines, the Japanese {len(jp)} (one per answer or menu row)"]
    for k, line in enumerate(got):
        room = last if k == len(got) - 1 and not linewise(entry) else full
        px = measure(line.replace("%s", "Shinjuro Tateoka"), scale)
        if px > room:
            out.append(f"line {line!r} is {px} px, over {room}")
    above = head.count("/N")
    room = max(rows_of(boxgroups.group(entry)), above + len(jp) * scale)
    if above + len(got) * scale > room:
        out.append(f"{len(got)} lines, the box holds {(room - above) // scale}: shorten by about "
                   f"{sum(len(x) for x in got[(room - above) // scale:])} characters")
    try:
        size = len(entext.encode(head + "/N".join(got) + tail))
        if size > MESSAGE_BYTES and entry["id"].startswith("scn"):
            out.append(f"{size} bytes, a message holds {MESSAGE_BYTES}")
    except entext.EncodeError as err:
        out.append(str(err))
    return out


def budget(entry):
    """About how many characters fit, for the translator's limit column."""
    head, jp, _ = parts(entry)
    full, last = limits(entry)
    per = int(full / 5.9 / scale_of(head))
    if linewise(entry):
        return f"{per}/line"
    rows = max(rows_of(boxgroups.group(entry)), head.count("/N") + len(jp)) - head.count("/N")
    return str(int(per * rows * 0.93)) if rows > 1 else str(int(last / 5.9 / scale_of(head)))


def main(ids):
    sys.stdout.reconfigure(encoding="utf-8")
    for path in sorted((ROOT / "script").glob("*/*.json")):
        for e in json.loads(path.read_text(encoding="utf-8"))["entries"]:
            if e["id"] in ids:
                print(e["id"], boxgroups.group(e), limits(e), repr(compose(e)))
                for line in body_lines(e, e["en"]) if e["en"] else []:
                    print(f"  {entext.width(line):4} {line}")
                print("  " + ("; ".join(problems(e, e["en"])) or "fits") if e["en"] else "  no English")


if __name__ == "__main__":
    main(sys.argv[1:])

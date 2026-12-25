"""Labelled contact sheets of gfxdump.py's images, duplicates dropped, for the graphics-text survey.

usage: gfxsheets.py DUMPDIR     writes DUMPDIR/sheets/NNN.png and sheets.tsv (sheet, cell label, duplicates)
"""
import hashlib
import sys
from pathlib import Path

from PIL import Image, ImageDraw


def main():
    dump = Path(sys.argv[1])
    unique = {}
    for line in (dump / "index.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        arc, name = line.split("\t")[:2]
        img = Image.open(dump / arc / f"{name}.png").convert("RGB")
        key = hashlib.md5(img.tobytes() + str(img.size).encode()).hexdigest()
        unique.setdefault(key, (img.size, []))[1].append(f"{arc}/{name}")
    groups = {"big": [], "small": []}
    for size, names in unique.values():
        groups["small" if max(size) <= 100 else "big"].append(names)
    sheets = dump / "sheets"
    sheets.mkdir(exist_ok=True)
    rows, count = [], 0
    for kind, (cw, ch, cols, per) in (("big", (384, 272, 4, 20)), ("small", (128, 100, 10, 100))):
        items = groups[kind]
        for start in range(0, len(items), per):
            chunk = items[start:start + per]
            sheet = Image.new("RGB", (cols * cw, ((len(chunk) - 1) // cols + 1) * ch), (90, 0, 90))
            draw = ImageDraw.Draw(sheet)
            for i, names in enumerate(chunk):
                x, y = i % cols * cw, i // cols * ch
                arc, name = names[0].split("/")
                img = Image.open(dump / arc / f"{name}.png").convert("RGB")
                img.thumbnail((cw - 4, ch - 14))
                sheet.paste(img, (x + 2, y + 13))
                draw.text((x + 2, y + 1), names[0], fill=(255, 255, 0))
                rows.append(f"{count:03d}\t{names[0]}\t{' '.join(names[1:])}\n")
            sheet.save(sheets / f"{count:03d}.png")
            count += 1
    (dump / "sheets.tsv").write_text("sheet\tname\tduplicates\n" + "".join(rows), encoding="utf-8", newline="\n")
    print(count, "sheets")


if __name__ == "__main__":
    main()

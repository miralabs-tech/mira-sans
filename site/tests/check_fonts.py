"""Reads renamed fonts back with fontTools: python check_fonts.py <built dir> <renamed dir> <family>. Exit 1 when anything but the name moved."""
import os
import sys

from fontTools.ttLib import TTFont

built, renamed, family = sys.argv[1:]
bad = 0
files = sorted(os.listdir(renamed))
for f in files:
    style = f.rsplit(".", 1)[0]
    a, b = TTFont(os.path.join(built, f), checkChecksums=2), TTFont(os.path.join(renamed, f), checkChecksums=2)
    get = b["name"].getDebugName
    ribbi = style in ("Regular", "Bold")
    want = {1: family if ribbi else f"{family} {style}", 4: f"{family} {style}", 16: family, 17: style, 0: a["name"].getDebugName(0), 13: a["name"].getDebugName(13), 3: f"0.100;{family} {style}"}
    for i, text in want.items():
        if get(i) != text:
            bad += 1
            print(f, "name", i, repr(get(i)), "instead of", repr(text))
    for t in a.keys():
        if t in ("name", "GlyphOrder"):
            continue
        same = all(a["glyf"][g] == b["glyf"][g] for g in a.getGlyphOrder()) if t in ("glyf", "loca") else a[t] == b[t] if t != "head" else all(getattr(a[t], k) == getattr(b[t], k) for k in vars(a[t]) if k != "checkSumAdjustment")
        if not same and a.getTableData(t) != b.getTableData(t):
            bad += 1
            print(f, t, "differs")
print(len(files), "files read back,", bad, "faults")
sys.exit(bool(bad) or not files)

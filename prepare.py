"""Writes what the site reads from the font into site/.generated: python site/prepare.py

variants/<a>-<zero>/<Weight>.ttf and .woff2   every choice of shapes in every weight, ready to take the visitor's name
font.json                                     characters, file sizes, and the outlines shown on the logo's grid
"""
import io
import itertools
import json
import os
import shutil
import subprocess
import sys

import brotli
from fontTools.misc import sstruct
from fontTools.ttLib import TTFont
from fontTools.ttLib.woff2 import WOFF2Reader, woff2DirectoryFormat, woff2DirectorySize

SITE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SITE)
SOURCES = os.path.join(ROOT, "sources")
OUT = os.path.join(SITE, ".generated")
sys.path.insert(0, SOURCES)
from build import CHOICES, FAMILY, WEIGHTS

BOARD = "EHmwndiL1"


def run(script, *args):
    subprocess.run([sys.executable, os.path.join(SOURCES, script), *args], check=True, cwd=ROOT)


def name_last(data):
    """The same WOFF2 with its name table at the end, stored as is: a page can replace it without a Brotli encoder."""
    font = WOFF2Reader(io.BytesIO(data))
    tags = [t for t in font.tables if t != "name"] + ["name"]
    raw = {t: font.transformBuffer.getvalue()[font.tables[t].offset:][:font.tables[t].length] for t in tags}
    packer = brotli.Compressor(mode=brotli.MODE_FONT, quality=11)
    stream = packer.process(b"".join(raw[t] for t in tags[:-1])) + packer.flush()
    stored = (len(raw["name"]) - 1) << 3 | 1 << 19
    stream += stored.to_bytes(3, "little") + raw["name"] + b"\x03"
    directory = b"".join(font.tables[t].toString() for t in tags)
    font.totalCompressedSize = len(stream)
    font.length = (woff2DirectorySize + len(directory) + len(stream) + 3) & ~3
    return (sstruct.pack(woff2DirectoryFormat, font) + directory + stream).ljust(font.length, b"\0")


if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    sizes = {}
    for a, zero in itertools.product(CHOICES["a"], CHOICES["zero"]):
        key = f"{a}-{zero}"
        plain = (a, zero) == (CHOICES["a"][0], CHOICES["zero"][0])
        family = FAMILY if plain else f"{FAMILY} {a} {zero}"
        slug = family.replace(" ", "")
        built = os.path.join(ROOT, "fonts" if plain else os.path.join("variants", slug))
        if not plain:
            run("build.py", "--name", family, "--a", a, "--zero", zero)
        os.makedirs(os.path.join(OUT, "variants", key))
        sizes[key] = {}
        for style in WEIGHTS:
            base = os.path.join(built, f"{slug}-{style}")
            to = os.path.join(OUT, "variants", key, style)
            shutil.copyfile(base + ".ttf", to + ".ttf")
            with open(base + ".woff2", "rb") as f, open(to + ".woff2", "wb") as g:
                g.write(name_last(f.read()))
            sizes[key][style] = {x: os.path.getsize(f"{to}.{x}") for x in ("woff2", "ttf")}
    grid = os.path.join(OUT, "grid.json")
    run("check_grid.py", grid)
    with open(grid) as f:
        signs = json.load(f)
    os.remove(grid)
    released = {s: {x: os.path.getsize(os.path.join(ROOT, "fonts", f"MiraSans-{s}.{x}")) for x in ("woff2", "ttf")} for s in WEIGHTS}
    chars = "".join(map(chr, sorted(TTFont(os.path.join(ROOT, "fonts", "MiraSans-Regular.ttf")).getBestCmap())))
    with open(os.path.join(OUT, "font.json"), "w", encoding="utf-8") as f:
        json.dump({"chars": chars, "released": released, "variants": sizes, "board": {c: signs[c] for c in BOARD}}, f, ensure_ascii=False)
    print(len(sizes), "choices of shapes,", len(WEIGHTS), "weights,", len(chars), "characters")

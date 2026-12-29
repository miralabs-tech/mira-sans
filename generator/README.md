# Generator

Draws Mira Sans and writes its files, in LurLang, compiled ahead of time. The [finisher](../finisher), in C, hints each file and writes its WOFF2.

```sh
lurc build generator/main.lur -o build/mirasans.exe
cmake -S finisher -B finisher/build && cmake --build finisher/build -j
build/mirasans.exe                                                          # fonts/
build/mirasans.exe --name "Mira Sans Web" --a round --zero slashed          # variants/MiraSansWeb/
bash compare/all.sh <lurc>                                                  # holds it against the Python generator in sources/
```

`lurc` and its runtime come from the `dev` branch of LurLang.

| File | What it holds |
| --- | --- |
| `letters.lur`, `symbols.lur`, `glyphs.lur` | the shape of every sign, and the constructions they share |
| `set.lur` | bearings, accents, choices of shapes |
| `path.lur`, `stroke.lur` | outlines, moves, strokes with true arcs |
| `ops.lur`, `meet.lur` | union, difference, intersection |
| `outline.lur`, `kern.lur`, `tables.lur`, `font.lur`, `data.lur` | TrueType points, kerning, tables, file |
| `draw.lur`, `opscheck.lur`, `pack.lur` | small programs for the comparison |

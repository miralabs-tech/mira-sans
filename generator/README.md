# Generator

Draws Mira Sans and writes its files, in LurLang, compiled ahead of time. The [finisher](../finisher), in C, hints each file and writes its WOFF2.

```sh
lurc build generator/main.lur -o build/mirasans.exe
cmake -S finisher -B finisher/build && cmake --build finisher/build -j
build/mirasans.exe                                                          # fonts/
build/mirasans.exe --name "Mira Sans Web" --a round --zero slashed          # variants/MiraSansWeb/
lurc build generator/check.lur -o build/check.exe && build/check.exe         # the logo's grid, stray corners: exit 1 on a fault
bash compare/all.sh <lurc>                                                  # holds it against the Python generator in sources/
```

`lurc` and its runtime come from the `dev` branch of LurLang.

| File | What it holds |
| --- | --- |
| `logo.lur`, `pen.lur` | the logo's grid and cut, the pen of a weight and the constructions every sign shares |
| `lowercase.lur`, `capitals.lur`, `figures.lur`, `punctuation.lur`, `symbols.lur`, `marks.lur` | the shape of every sign, with its bearings and its characters |
| `signs.lur`, `set.lur` | the weights, the list of signs, the accented letters |
| `path.lur`, `stroke.lur` | outlines, moves, strokes with true arcs |
| `ops.lur`, `meet.lur` | union, difference, intersection |
| `outline.lur`, `kern.lur`, `font.lur` | TrueType points, kerning, glyphs and characters |
| `tables.lur`, `writer.lur`, `data.lur` | the tables of the file and its bytes |
| `helpers.lur` | what the standard library of LurLang does not have yet |
| `check.lur`, `grid.lur`, `corners.lur` | the checks, run by hand after a drawing changes |
| `text.lur`, `draw.lur`, `opscheck.lur` | outlines as text, and the two small programs of `compare/all.sh` |

`check` alone runs both checks. `check grid <board.json>` also writes the outlines the site lays on the logo's grid, `check corners` runs the second check only, `check chars <chars.txt>` writes every character of the font.

A sign goes to the font as it is drawn: a union, a difference or an intersection leaves it clean, and a lone polygon or a mirrored shape calls `simplified`. `check` finds the ones that forgot.

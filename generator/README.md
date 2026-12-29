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

A `Pen` is a weight and the constructions every sign shares. An alphabet is a pen that knows its letters: it joins `Pen` and the contract `Alphabet`, whose one method, `list`, puts its signs in the font with their bearings. A variant is a class that joins an alphabet and changes a letter. `Sign` and `Weight` are found through their class (`Sign.get("a")`, `for w in Weight`), and each table of the file is a class that writes itself.

| File | What it holds |
| --- | --- |
| `logo.lur`, `pen.lur`, `freehand.lur` | the logo's grid and cut, the pen, the curves drawn by hand |
| `lowercase.lur`, `capitals.lur`, `figures.lur`, `punctuation.lur`, `symbols.lur`, `accents.lur` | the shape of every sign, with its bearings and its characters |
| `signs.lur`, `set.lur` | the weights, the signs, the contract of the alphabets and their order |
| `path.lur`, `line.lur`, `side.lur` | outlines, lines through vertices and their strokes, sides |
| `ops.lur`, `meet.lur` | union, difference, intersection |
| `outline.lur`, `kern.lur`, `font.lur` | TrueType points, kerning |
| `tables.lur`, `writer.lur`, `data.lur` | the tables of the file and its bytes |
| `helpers.lur` | what the standard library of LurLang does not have yet |
| `check.lur`, `grid.lur`, `corners.lur` | the checks, run by hand after a drawing changes |
| `text.lur`, `draw.lur`, `opscheck.lur` | outlines as text, and the two small programs of `compare/all.sh` |

`check` alone runs both checks. `check grid <board.json>` also writes the outlines the site lays on the logo's grid, `check corners` runs the second check only, `check chars <chars.txt>` writes every character of the font.

A sign goes to the font as it is drawn: a union, a difference or an intersection leaves it clean, and a lone polygon or a mirrored shape calls `clean`. `check` finds the ones that forgot.

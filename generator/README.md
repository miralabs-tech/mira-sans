# Generator

Draws Mira Sans and writes its files, in LurLang, compiled ahead of time. The [finisher](../finisher), in C, hints each file and writes its WOFF2.

```sh
lurc build generator/main.lur -o build/mirasans.exe
cmake -S finisher -B finisher/build && cmake --build finisher/build -j
build/mirasans.exe                                                          # fonts/
build/mirasans.exe --name "Mira Sans Web" --a round --zero slashed          # variants/MiraSansWeb/
lurc build generator/check.lur -o build/check.exe && build/check.exe         # the logo's grid, stray corners: exit 1 on a fault
```

LurLang is closed until its official v1: `lurc` and its runtime come from the `dev` branch of its private repository.

A `Pen` is a weight and the constructions every sign shares. An alphabet is a pen that knows its letters: it joins `Pen` and the contract `Alphabet`, whose one method, `list`, puts its signs in the font with their bearings. A variant is a class that joins an alphabet and changes a letter. `Sign` and `Weight` are found through their class (`Sign.get("a")`, `for w in Weight`), and each table of the file is a class that writes itself into the `Writer` it is given.

| Folder | What it holds |
| --- | --- |
| `core/` | what the standard library of LurLang does not have yet, for numbers and lists |
| `geometry/` | angles, sides, paths, lines and their strokes, curves drawn by hand, union, difference, intersection, outlines as text |
| `design/` | the logo's grid and cut, the pen, the weights and their bearings |
| `glyphs/` | the signs, the contract of the alphabets and their order, the shape of every sign with its bearings and its characters |
| `kerning/` | the white between two signs, and the pairs by the numbers of the signs |
| `truetype/` | TrueType points, the bytes of a table, what every table is, the tables by family (`shapes`, `metrics`, `characters`, `names`, `layout`), the file written |
| `checks/` | the grid and the corners, run by hand after a drawing changes |

`check` alone runs both checks. `check grid <board.json>` also writes the outlines the site lays on the logo's grid, `check corners` runs the second check only, `check chars <chars.txt>` writes every character of the font.

The two other programs, `draw` and `opscheck`, are run by `compare/all.sh` on the branch `vibe-proto`, which holds the font against its Python prototype.

A sign goes to the font as it is drawn: a union, a difference or an intersection leaves it clean, and a lone polygon or a mirrored shape calls `clean`. `check` finds the ones that forgot.

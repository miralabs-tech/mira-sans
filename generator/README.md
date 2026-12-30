# Generator

Draws Mira Sans and Mira Mono and writes their files, in LurLang, compiled ahead of time. The [finisher](../finisher), in C, hints each file and writes its WOFF2.

[BENCH.md](./BENCH.md) sets it against the prototype it replaced.

```sh
lurc build generator/main.lur -o build/mirasans.exe
cmake -S finisher -B finisher/build && cmake --build finisher/build -j
build/mirasans.exe                                                          # fonts/sans/
build/mirasans.exe --name "Mira Sans Web" --a round --zero slashed          # variants/MiraSansWeb/
build/mirasans.exe --width fixed                                            # fonts/mono/
build/mirasans.exe --style italic                                           # the italics, in fonts/sans/
build/mirasans.exe --width fixed --style italic                             # the italics, in fonts/mono/
lurc build generator/icons.lur -o build/icons.exe && build/icons.exe         # icons/signs.json
lurc build generator/check.lur -o build/check.exe && build/check.exe         # the logo's grid, stray corners, the icons: exit 1 on a fault
```

LurLang is closed until its official v1: `lurc` and its runtime come from the `dev` branch of its private repository.

A `Pen` is a weight and the constructions every sign shares. An alphabet is a pen that knows its letters: it joins `Pen` and the contract `Alphabet`, whose one method, `list`, puts its signs in the font with their bearings. A variant is a class that joins an alphabet and changes a letter. `Sign` and `Weight` are found through their class (`Sign.get("a")`, `for w in Weight`), and each table of the file is a class that writes itself into the `Writer` it is given.

`--width fixed` draws the family for code: the same signs, each in a cell of 600. The letters take narrower counters, `Mono` redraws those the cell asks for, and `fitted` finds the measure that makes a drawing as wide as wanted. Over the Regular the stems grow more slowly, or the m would have no white left.

`--style italic` draws the same signs upright, with a round a and an f that goes under the line, then leans each of them by 10°. `design/slant.lur` moves every edge so that its stroke keeps its thickness, and lets a cut keep its direction: a plain slant would take the stroke of the SemiBold o from 112 to between 103 and 122, and turn the logo's cut from 32.6° to 29.9° or 35.8°. The advances and the kerning are measured upright.

`icons` writes [`icons/signs.json`](../icons/signs.json), the 24 letters and signs that [miralabs-icones](https://github.com/miralabs-tech/miralabs-icones) takes from the font. The same functions draw them, with another rule: in the font the ink keeps its height, in an icon the centre lines keep their place, so that a sign holds at any thickness of stroke. `Pen.growth` is that rule, and nil in the font. Each number of a path is written `[a k]`, a + k times the stroke, in squares of the logo's grid: with a stroke of one square, a sign is the one of the SemiBold. The slanted bars of the 2 and the Z are the only strokes that do not follow such a line; they keep their thickness within 3% up to a stroke of 2 squares. `file.lur` says what each field is.

| Folder | What it holds |
| --- | --- |
| `core/` | what the standard library of LurLang does not have yet, for numbers and lists |
| `geometry/` | angles, sides, paths, lines and their strokes, curves drawn by hand, union, difference, intersection, outlines as text |
| `design/` | the logo's grid and cut, the pen, the weights and their bearings, the cell of the family for code, the slant of the italics |
| `glyphs/` | the signs, the contract of the alphabets and their order, the shape of every sign with its bearings and its characters, the signs redrawn for the cell |
| `icons/` | the signs of the icons, the numbers that follow the stroke, their paths, the file |
| `kerning/` | the white between two signs, and the pairs by the numbers of the signs |
| `truetype/` | TrueType points, the bytes of a table, what every table is, the tables by family (`shapes`, `metrics`, `characters`, `names`, `layout`), the file written |
| `checks/` | the grid, the corners, the cell and the pieces of the icon signs, run by hand after a drawing changes |

`check` alone runs the four checks. `check grid <board.json>` also writes the outlines the site lays on the logo's grid, `check corners` runs the second check only, `check cell` runs the third one only (the corners of the family for code, and every sign inside its cell), both on the upright signs, then on the italics put upright again, `check icons` runs the fourth one only (`icons/signs.json` is what the font draws now, and no sign of it comes apart at any stroke), and `check chars <chars.txt>` writes every character of the font.

The two other programs, `draw` and `opscheck`, are run by `compare/all.sh` on the branch `vibe-proto`, which holds the font against its Python prototype.

A sign goes to the font as it is drawn: a union, a difference or an intersection leaves it clean, and a lone polygon or a mirrored shape calls `clean`. `check` finds the ones that forgot.

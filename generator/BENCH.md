# The generator against its prototype

Mira Sans was first drawn by a prototype, vibe-coded in Python. The generator in LurLang draws the same design. This page says what the change brought, and what it did not.

Measured on 29 December 2026 on an Intel Core i7-14700KF under Windows 11, five weights, 344 characters each.

## On the screen

<p align="center"><img src="../docs/operators.png" alt="The arrow made of an equal sign and a greater sign, enlarged pixel by pixel at 12 and 16 px. In the prototype the bars stand above the tip; in LurLang they face it." width="100%"></p>

The hinter that sharpens small sizes rounds each bar by itself. The prototype keeps its result. Here the [finisher](../finisher) reads it again and moves each operator back to where it is drawn.

| `=` against the tip of `>`, in pixels | Prototype | LurLang and C |
| --- | --- | --- |
| Regular, 12 px | 0.78 | **0.22** |
| Regular, 16 px | 0.98 | **0.02** |
| Mean of the five weights, 9 to 32 px | 0.31 | **0.13** |
| Worst | 0.98 | **0.43** |

## Drawing

The curves are no better: they are the same. Skia joins and cuts the shapes of the prototype; LurLang does it with 681 lines of its own, and `compare/all.sh` finds the same drawings, spacing and kerning.

| | Prototype | LurLang and C |
| --- | --- | --- |
| Mean distance from the drawn curve, 1000 units to the em | 0.218 | 0.217 |
| 99 % of the points are within | 0.735 | 0.735 |
| WOFF2, five weights | 124.6 kB | **120.7 kB** |
| TTF, five weights | **392 kB** | 399 kB |
| Mira Mono | no | **yes** |

## Time

Median of seven runs, hinting and WOFF2 included. The prototype shares the weights between five processes, LurLang draws them one after the other in a single one.

| | Prototype | LurLang and C |
| --- | --- | --- |
| Five weights | 1.23 s | **1.12 s** |
| One weight | 0.79 s | **0.28 s** |

## Code

Without the tables of OpenType constants, and without the finisher.

| | Prototype | LurLang |
| --- | --- | --- |
| Libraries | Skia, fontTools | **none** |
| Files | 3 | 43 |
| Lines | **1,802** | 6,133 |
| Longest function | 160 lines | **30 lines** |
| Lines over 120 columns | 63 | **0** |

LurLang takes three times as many lines: the prototype leaves the outlines and the font file to its libraries, and packs its drawings into long lines.

## Measure it again

On the branch [`vibe-proto`](https://github.com/miralabs-tech/miralabs-font/tree/vibe-proto), which keeps the prototype:

```sh
python compare/bench.py <checkout of main, built>      # time, drawing, code
```

`compare/operators.html`, opened in Chromium, measures the operators.

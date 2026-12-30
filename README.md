# Miralabs Font

[![license](https://img.shields.io/badge/license-OFL--1.1-blue)](./OFL.txt)
[![families](https://img.shields.io/badge/families-2-purple)](./fonts)
[![weights](https://img.shields.io/badge/weights-5-purple)](./fonts)
[![characters](https://img.shields.io/badge/characters-344-purple)](./fonts)
[![drawn in](https://img.shields.io/badge/drawn%20in-LurLang-blue)](./generator)

> Two families drawn on the construction grid of the miralabs m: Mira Sans to read, Mira Mono to code.

📖 English · [Français](./README.fr.md) · [Site](https://miralabs-tech.github.io/miralabs-font/)

## Mira Sans

<p align="center"><img src="docs/preview.png" alt="Mira Sans: its name in large type, its five weights and its two forms of a and zero" width="100%"></p>

One stroke measures everything. The n, u, m and w share the same two circles, the join of arch and stem keeps one sharp corner, and a bar ends on a single slanted cut. In SemiBold, the 62 letters and figures land on the grid of the logo.

- **Tabular figures** by default: columns line up with no setting.
- **Two options**: `ss01` for the round a, `zero` for the slashed zero.

## Mira Mono

<p align="center"><img src="docs/preview-mono.png" alt="Mira Mono: its name in large type, lines of code and its five weights" width="100%"></p>

The same letters, each in a cell of one width. The m keeps its three legs; i, l, r, f and t are widened to fill their cell.

- **No confusion** between `I`, `l`, `1` and `|`, nor between `0` and `O`: the zero is slashed.
- **Operators on one axis**: `=>`, `->` and `<=` line up, small sizes included.
- **Two options**: `ss01` for the round a, `zero` for the open zero.

Both families have five weights (Light 300, Regular 400, Medium 500, SemiBold 600, Bold 700), each with its italic, and 344 characters: French in full, Western and Central European accents, currency, arrows, fractions.

## Italics

They lean by 10°. Each stroke keeps its thickness and each cut the angle of the logo, which a plain slant would lose. The a is round, and the f goes under the line. `ss01` changes nothing there: `ss02` brings back the double-storey a.

**Status: [0.200](https://github.com/miralabs-tech/miralabs-font/releases/tag/v0.200).** The number goes up each time a drawing changes. No variable font yet.

## Use it

Download a family as a ZIP from the [releases](https://github.com/miralabs-tech/miralabs-font/releases), or its files from [`fonts/sans`](./fonts/sans) and [`fonts/mono`](./fonts/mono): `.woff2` for the web (about 24 kB each for Sans, 18 kB for Mono), `.ttf` to install. The [site](https://miralabs-tech.github.io/miralabs-font/) shows both families and [composes a variant](https://miralabs-tech.github.io/miralabs-font/composer/) of either, with your shapes and your name, in the browser.

```css
@font-face {
  font-family: "Mira Sans";
  font-weight: 400;
  font-display: swap;
  src: url("MiraSans-Regular.woff2") format("woff2");
}
@font-face {
  font-family: "Mira Sans";
  font-style: italic;
  font-weight: 400;
  font-display: swap;
  src: url("MiraSans-Italic.woff2") format("woff2");
}
@font-face {
  font-family: "Mira Mono";
  font-weight: 400;
  font-display: swap;
  src: url("MiraMono-Regular.woff2") format("woff2");
}

body { font-family: "Mira Sans", sans-serif; }
code { font-family: "Mira Mono", monospace; }
.round { font-feature-settings: "ss01"; }
```

## How it is made

- [`generator/`](./generator), in **LurLang**, compiled ahead of time: draws every sign, joins and cuts the shapes, spaces and kerns them, and writes the TrueType file.
- [`icons/signs.json`](./icons/signs.json), written by the generator: the letters and signs that [miralabs-icones](https://github.com/miralabs-tech/miralabs-icones) takes from the font, for any thickness of stroke.
- [`finisher/`](./finisher), in **C23**: hints each file with ttfautohint, puts the operators back on their axis and writes the WOFF2.

[The bench](./generator/BENCH.md) sets this generator against the first one, a prototype in Python: what is better on the screen, what is only faster, what is the same.

**LurLang is closed until its official v1.** Its compiler is not public: this code can be read, not built yet. It will be the day LurLang opens.

| Branch | What it holds |
| --- | --- |
| `main` | the fonts and what draws them |
| [`site`](https://github.com/miralabs-tech/miralabs-font/tree/site) | the site |
| [`vibe-proto`](https://github.com/miralabs-tech/miralabs-font/tree/vibe-proto) | the first generator, a prototype in Python, and the tools that compare the two |

## License

[SIL Open Font License 1.1](./OFL.txt): use them, change them and share them, but do not sell them on their own. The miralabs logo is not part of the fonts and is not covered by this license.

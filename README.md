# Mira Sans

[![license](https://img.shields.io/badge/license-OFL--1.1-blue)](./OFL.txt)
[![weights](https://img.shields.io/badge/weights-5-purple)](./fonts)
[![characters](https://img.shields.io/badge/characters-344-purple)](./fonts)
[![drawn in](https://img.shields.io/badge/drawn%20in-LurLang-blue)](./generator)

> An everyday sans serif drawn on the construction grid of the miralabs m.

📖 English · [Français](./README.fr.md) · [Site](https://miralabs-tech.github.io/mira-sans/)

<p align="center"><img src="docs/preview.png" alt="Mira Sans: its name in large type, its five weights and its two forms of a and zero" width="100%"></p>

## What it is

One stroke measures everything. The n, u, m and w share the same two circles, the join of arch and stem keeps one sharp corner, and a bar ends on a single slanted cut. In SemiBold, the 62 letters and figures land on the grid of the logo.

- **5 weights**: Light 300, Regular 400, Medium 500, SemiBold 600, Bold 700.
- **344 characters**: French in full, Western and Central European accents, currency, arrows, fractions.
- **Tabular figures** by default: columns line up with no setting.
- **Two options**: `ss01` for the round a, `zero` for the slashed zero.

**Status: 0.100.** No italic, no monospaced cut and no variable font yet.

## Use it

Download the files from [`fonts/`](./fonts): `.woff2` for the web (24 kB each), `.ttf` to install. The [site](https://miralabs-tech.github.io/mira-sans/) shows the font and [composes a variant](https://miralabs-tech.github.io/mira-sans/composer/), with your shapes and your name, in the browser.

```css
@font-face {
  font-family: "Mira Sans";
  font-weight: 400;
  font-display: swap;
  src: url("MiraSans-Regular.woff2") format("woff2");
}

.code { font-feature-settings: "zero"; }
.round { font-feature-settings: "ss01"; }
```

## How it is made

- [`generator/`](./generator), in **LurLang**, compiled ahead of time: draws every sign, joins and cuts the shapes, spaces and kerns them, and writes the TrueType file.
- [`finisher/`](./finisher), in **C23**: hints each file with ttfautohint and writes its WOFF2.

The five weights take about a second.

**LurLang is closed until its official v1.** Its compiler is not public: this code can be read, not built yet. It will be the day LurLang opens.

| Branch | What it holds |
| --- | --- |
| `main` | the font and what draws it |
| [`site`](https://github.com/miralabs-tech/mira-sans/tree/site) | the site |
| [`vibe-proto`](https://github.com/miralabs-tech/mira-sans/tree/vibe-proto) | the first generator, a prototype in Python, and the tools that compare the two |

## License

[SIL Open Font License 1.1](./OFL.txt): use it, change it and share it, but do not sell it on its own. The miralabs logo is not part of the font and is not covered by this license.

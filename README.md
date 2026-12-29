# Mira Sans

[![license](https://img.shields.io/badge/license-OFL--1.1-blue)](./OFL.txt)
[![weights](https://img.shields.io/badge/weights-5-purple)](./fonts)
[![characters](https://img.shields.io/badge/characters-344-purple)](./sources/build.py)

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

Download the files from [`fonts/`](./fonts): `.woff2` for the web (25 kB each), `.ttf` to install.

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

## Build it

Python 3.12 and [uv](https://docs.astral.sh/uv/):

```sh
uv venv --python 3.12
uv pip install -r requirements.txt
uv run --no-project python sources/build.py
```

A variant takes your choices as its default shapes, under a name of its own, in `variants/`:

```sh
uv run --no-project python sources/build.py --name "Mira Sans Web" --a round --zero slashed --weights Regular,Bold
```

Two checks exit 1 when something is off: `sources/check_outlines.py` looks for stray corners in the five weights, `sources/check_grid.py` for a letter or figure that leaves the grid.

## The site

The site is at [miralabs-tech.github.io/mira-sans](https://miralabs-tech.github.io/mira-sans/). [`site/`](./site) holds the page that shows the font and the one that composes a variant without Python: the shapes are built ahead, and the browser writes the chosen name in the files. It is made with [standarui](https://github.com/miralabs-tech/standarui) and [bun](https://bun.sh), and needs the Python setup above.

```sh
cd site
bun install
bun run dev        # http://localhost:4173/mira-sans/, and /mira-sans/games/ in the colours of miralabs.games
bun run build      # writes site/dist
bun run test       # reads the renamed fonts back with fontTools
bun run e2e        # Chromium, Firefox and WebKit; needs bunx playwright install once
```

The `Pages` workflow publishes it, by hand: `gh workflow run pages.yml`.

## License

[SIL Open Font License 1.1](./OFL.txt): use it, change it and share it, but do not sell it on its own. The miralabs logo is not part of the font and is not covered by this license.

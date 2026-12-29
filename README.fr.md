# Mira Sans

[![licence](https://img.shields.io/badge/licence-OFL--1.1-blue)](./OFL.txt)
[![graisses](https://img.shields.io/badge/graisses-5-purple)](./fonts)
[![caractères](https://img.shields.io/badge/caract%C3%A8res-344-purple)](./sources/build.py)

> Une police sans empattement de tous les jours, tracée sur la grille de construction du m de miralabs.

📖 [English](./README.md) · Français · [Site](https://miralabs-tech.github.io/mira-sans/)

<p align="center"><img src="docs/preview.png" alt="Mira Sans : son nom en grand, ses cinq graisses et ses deux formes du a et du zéro" width="100%"></p>

## De quoi s'agit-il ?

Un trait mesure tout le reste. Le n, le u, le m et le w partagent les deux mêmes cercles, la jonction de l'arche et du fût garde un coin franc, et une barre finit par un seul bout tranché. En SemiBold, les 62 lettres et chiffres tombent sur la grille du logo.

- **5 graisses** : Light 300, Regular 400, Medium 500, SemiBold 600, Bold 700.
- **344 caractères** : le français au complet, les accents d'Europe de l'Ouest et du Centre, les monnaies, les flèches, les fractions.
- **Chiffres de même largeur** par défaut : les colonnes s'alignent sans réglage.
- **Deux options** : `ss01` pour le a rond, `zero` pour le zéro barré.

**Statut : 0.100.** Pas encore d'italique, de version à chasse fixe ni de police variable.

## L'utiliser

Téléchargez les fichiers du dossier [`fonts/`](./fonts) : `.woff2` pour le web (25 Ko chacun), `.ttf` pour l'installer.

```css
@font-face {
  font-family: "Mira Sans";
  font-weight: 400;
  font-display: swap;
  src: url("MiraSans-Regular.woff2") format("woff2");
}

.code { font-feature-settings: "zero"; }
.rond { font-feature-settings: "ss01"; }
```

## La construire

Python 3.12 et [uv](https://docs.astral.sh/uv/) :

```sh
uv venv --python 3.12
uv pip install -r requirements.txt
uv run --no-project python sources/build.py
```

Une variante prend vos choix comme formes par défaut, sous son propre nom, dans `variants/` :

```sh
uv run --no-project python sources/build.py --name "Mira Sans Web" --a round --zero slashed --weights Regular,Bold
```

Deux contrôles sortent en erreur quand quelque chose cloche : `sources/check_outlines.py` cherche les coins qui dépassent dans les cinq graisses, `sources/check_grid.py` une lettre ou un chiffre qui quitte la grille.

## Le site

Le site est à l'adresse [miralabs-tech.github.io/mira-sans](https://miralabs-tech.github.io/mira-sans/). [`site/`](./site) contient la page qui présente la police et celle qui compose une variante sans Python : les formes sont construites à l'avance, et le navigateur écrit le nom choisi dans les fichiers. Il est fait avec [standarui](https://github.com/miralabs-tech/standarui) et [bun](https://bun.sh), et demande l'installation Python ci-dessus.

```sh
cd site
bun install
bun run dev        # http://localhost:4173/mira-sans/, et /mira-sans/games/ aux couleurs de miralabs.games
bun run build      # écrit site/dist
bun run test       # relit les polices renommées avec fontTools
bun run e2e        # Chromium, Firefox et WebKit ; demande bunx playwright install une fois
```

Le workflow `Pages` le publie, à la main : `gh workflow run pages.yml`.

## Licence

[SIL Open Font License 1.1](./OFL.txt) : utilisez-la, modifiez-la et partagez-la, mais ne la vendez pas seule. Le logo de miralabs ne fait pas partie de la police et n'est pas couvert par cette licence.

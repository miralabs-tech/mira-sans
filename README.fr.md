# Miralabs Font

[![licence](https://img.shields.io/badge/licence-OFL--1.1-blue)](./OFL.txt)
[![familles](https://img.shields.io/badge/familles-2-purple)](./fonts)
[![graisses](https://img.shields.io/badge/graisses-5-purple)](./fonts)
[![caractères](https://img.shields.io/badge/caract%C3%A8res-344-purple)](./fonts)
[![dessinée en](https://img.shields.io/badge/dessin%C3%A9e%20en-LurLang-blue)](./generator)

> Deux familles tracées sur la grille de construction du m de miralabs : Mira Sans pour lire, Mira Mono pour coder.

📖 [English](./README.md) · Français · [Site](https://miralabs-tech.github.io/miralabs-font/)

## Mira Sans

<p align="center"><img src="docs/preview.png" alt="Mira Sans : son nom en grand, ses cinq graisses et ses deux formes du a et du zéro" width="100%"></p>

Un trait mesure tout le reste. Le n, le u, le m et le w partagent les deux mêmes cercles, la jonction de l'arche et du fût garde un coin franc, et une barre finit par un seul bout tranché. En SemiBold, les 62 lettres et chiffres tombent sur la grille du logo.

- **Chiffres de même largeur** par défaut : les colonnes s'alignent sans réglage.
- **Deux options** : `ss01` pour le a rond, `zero` pour le zéro barré.

## Mira Mono

<p align="center"><img src="docs/preview-mono.png" alt="Mira Mono : son nom en grand, des lignes de code et ses cinq graisses" width="100%"></p>

Les mêmes lettres, chacune dans une case de même largeur. Le m garde ses trois jambes ; i, l, r, f et t s'élargissent pour remplir la leur.

- **Aucune confusion** entre `I`, `l`, `1` et `|`, ni entre `0` et `O` : le zéro est barré.
- **Des opérateurs sur un seul axe** : `=>`, `->` et `<=` s'alignent, même en petit.
- **Deux options** : `ss01` pour le a rond, `zero` pour le zéro ouvert.

Les deux familles ont cinq graisses (Light 300, Regular 400, Medium 500, SemiBold 600, Bold 700), chacune avec son italique, et 344 caractères : le français au complet, les accents d'Europe de l'Ouest et du Centre, les monnaies, les flèches, les fractions.

## Les italiques

Elles penchent de 10°. Chaque trait garde son épaisseur et chaque coupe l'angle du logo, ce qu'une simple inclinaison perdrait. Le a est rond, et le f descend sous la ligne. `ss01` n'y change rien : `ss02` rend le a à deux étages.

**Statut : [0.200](https://github.com/miralabs-tech/miralabs-font/releases/tag/v0.200).** Le numéro monte à chaque changement de dessin. Pas encore de police variable.

## Les utiliser

Téléchargez une famille en ZIP depuis les [releases](https://github.com/miralabs-tech/miralabs-font/releases), ou ses fichiers dans les dossiers [`fonts/sans`](./fonts/sans) et [`fonts/mono`](./fonts/mono) : `.woff2` pour le web (environ 24 Ko chacun pour Sans, 18 Ko pour Mono), `.ttf` pour les installer. Le [site](https://miralabs-tech.github.io/miralabs-font/) montre les deux familles et [compose une variante](https://miralabs-tech.github.io/miralabs-font/composer/) de l'une ou de l'autre, avec vos formes et votre nom, dans le navigateur.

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

## Comment elles sont faites

- [`generator/`](./generator), en **LurLang**, compilé à l'avance : dessine chaque signe, réunit et découpe les formes, règle les espaces et le crénage, et écrit le fichier TrueType.
- [`icons/signs.json`](./icons/signs.json), écrit par le générateur : les lettres et les signes que [miralabs-icones](https://github.com/miralabs-tech/miralabs-icones) reprend de la police, pour n'importe quelle épaisseur de trait.
- [`finisher/`](./finisher), en **C23** : règle la netteté de chaque fichier avec ttfautohint, remet les opérateurs sur leur axe et écrit le WOFF2.

[Le banc](./generator/BENCH.md) (en anglais) compare ce générateur au premier, un prototype en Python : ce qui est mieux à l'écran, ce qui est seulement plus rapide, ce qui est pareil.

**LurLang est fermé jusqu'à sa v1 officielle.** Son compilateur n'est pas public : ce code se lit, il ne se construit pas encore. Ce sera possible le jour où LurLang s'ouvrira.

| Branche | Ce qu'elle porte |
| --- | --- |
| `main` | les polices et ce qui les dessine |
| [`site`](https://github.com/miralabs-tech/miralabs-font/tree/site) | le site |
| [`vibe-proto`](https://github.com/miralabs-tech/miralabs-font/tree/vibe-proto) | le premier générateur, un prototype en Python, et les outils qui comparent les deux |

## Licence

[SIL Open Font License 1.1](./OFL.txt) : utilisez-les, modifiez-les et partagez-les, mais ne les vendez pas seules. Le logo miralabs ne fait pas partie des polices et n'est pas couvert par cette licence.

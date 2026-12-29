# Mira Sans

[![licence](https://img.shields.io/badge/licence-OFL--1.1-blue)](./OFL.txt)
[![graisses](https://img.shields.io/badge/graisses-5-purple)](./fonts)
[![caractères](https://img.shields.io/badge/caract%C3%A8res-344-purple)](./fonts)
[![dessinée en](https://img.shields.io/badge/dessin%C3%A9e%20en-LurLang-blue)](./generator)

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

Téléchargez les fichiers du dossier [`fonts/`](./fonts) : `.woff2` pour le web (24 Ko chacun), `.ttf` pour l'installer. Le [site](https://miralabs-tech.github.io/mira-sans/) présente la police et [compose une variante](https://miralabs-tech.github.io/mira-sans/composer/), avec vos formes et votre nom, dans le navigateur.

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

## Comment elle est faite

- [`generator/`](./generator), en **LurLang**, compilé à l'avance : dessine chaque signe, fusionne et découpe les formes, règle les espaces et le crénage, écrit le fichier TrueType.
- [`finisher/`](./finisher), en **C23** : règle la netteté de chaque fichier avec ttfautohint et écrit son WOFF2.

Les cinq graisses prennent environ une seconde.

**LurLang est fermé jusqu'à sa v1 officielle.** Son compilateur n'est pas public : ce code se lit, il ne se construit pas encore. Il le pourra le jour où LurLang s'ouvre.

| Branche | Ce qu'elle contient |
| --- | --- |
| `main` | la police et ce qui la dessine |
| [`site`](https://github.com/miralabs-tech/mira-sans/tree/site) | le site |
| [`vibe-proto`](https://github.com/miralabs-tech/mira-sans/tree/vibe-proto) | le premier générateur, un prototype en Python, et les outils qui comparent les deux |

## Licence

[SIL Open Font License 1.1](./OFL.txt) : utilisez-la, modifiez-la et partagez-la, mais ne la vendez pas seule. Le logo de miralabs ne fait pas partie de la police et n'est pas couvert par cette licence.

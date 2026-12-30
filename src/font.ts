import data from "../font/font.json";

export type Style = "Light" | "Regular" | "Medium" | "SemiBold" | "Bold";
export type LetterA = "double" | "round";
export type Zero = "open" | "slashed";
export type FontId = "sans" | "mono";
type Files = Readonly<Record<Style, Readonly<Record<"woff2" | "ttf", number>>>>;

export const font = data as unknown as {
  readonly chars: string;
  readonly released: Readonly<Record<FontId, Files>>;
  /** Under the name of the upright weight. */
  readonly italics: Readonly<Record<FontId, Files>>;
  readonly variants: Readonly<Record<FontId, Readonly<Record<`${LetterA}-${Zero}`, Files>>>>;
  readonly board: Readonly<Record<string, { readonly d: string; readonly w: number; readonly c: readonly (readonly [number, number, number])[] }>>;
};

export const WEIGHTS: readonly { readonly style: Style; readonly weight: number }[] = [
  { style: "Light", weight: 300 },
  { style: "Regular", weight: 400 },
  { style: "Medium", weight: 500 },
  { style: "SemiBold", weight: 600 },
  { style: "Bold", weight: 700 },
];

/** The italic of the Regular is called Italic alone. */
export const italicOf = (style: Style): string => (style === "Regular" ? "Italic" : `${style} Italic`);

export const fileOf = (file: string, style: string): string => `${file}-${style.replaceAll(" ", "")}`;

export const FONTS: readonly { readonly id: FontId; readonly name: string; readonly file: string; readonly zero: Zero; readonly uses: Readonly<Record<Style, string>> }[] = [
  {
    id: "sans",
    name: "Mira Sans",
    file: "MiraSans",
    zero: "open",
    uses: {
      Light: "Les grands titres calmes",
      Regular: "Le texte courant",
      Medium: "Les boutons et les libellés",
      SemiBold: "Les titres, sur la grille exacte du logo",
      Bold: "Un mot à faire ressortir dans un texte",
    },
  },
  {
    id: "mono",
    name: "Mira Mono",
    file: "MiraMono",
    zero: "slashed",
    uses: {
      Light: "Le code en grand, sur une diapositive",
      Regular: "Le code de tous les jours",
      Medium: "Le code en petit corps",
      SemiBold: "Les titres d’une page de documentation",
      Bold: "Un mot-clé à faire ressortir",
    },
  },
];

export const shapes = (a: LetterA, zero: Zero, own: Zero = "open"): string => `"ss01" ${a === "round" ? 1 : 0}, "zero" ${zero !== own ? 1 : 0}`;

export const kilobytes = (bytes: number, digits = 1): string => `${(bytes / 1000).toFixed(digits).replace(".", ",")}\u00a0Ko`;

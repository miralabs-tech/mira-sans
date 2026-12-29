import data from "../.generated/font.json";

export type Style = "Light" | "Regular" | "Medium" | "SemiBold" | "Bold";
export type LetterA = "double" | "round";
export type Zero = "open" | "slashed";
type Files = Readonly<Record<Style, Readonly<Record<"woff2" | "ttf", number>>>>;

export const font = data as unknown as {
  readonly chars: string;
  readonly released: Files;
  readonly variants: Readonly<Record<`${LetterA}-${Zero}`, Files>>;
  readonly board: Readonly<Record<string, { readonly d: string; readonly w: number; readonly c: readonly (readonly [number, number, number])[] }>>;
};

export const WEIGHTS: readonly { readonly style: Style; readonly weight: number; readonly use: string }[] = [
  { style: "Light", weight: 300, use: "Les grands titres calmes" },
  { style: "Regular", weight: 400, use: "Le texte courant" },
  { style: "Medium", weight: 500, use: "Les boutons et les libellés" },
  { style: "SemiBold", weight: 600, use: "Les titres, sur la grille exacte du logo" },
  { style: "Bold", weight: 700, use: "Un mot à faire ressortir dans un texte" },
];

export const shapes = (a: LetterA, zero: Zero): string => `"ss01" ${a === "round" ? 1 : 0}, "zero" ${zero === "slashed" ? 1 : 0}`;

export const kilobytes = (bytes: number, digits = 1): string => `${(bytes / 1000).toFixed(digits).replace(".", ",")}\u00a0Ko`;

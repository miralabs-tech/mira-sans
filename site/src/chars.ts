/** The characters of the font, sorted in families and searched by sign, by name or by code. */

export interface Family {
  readonly label: string;
  readonly chars: readonly string[];
}

const INVISIBLE = /[\p{Z}\p{Cf}]/u;
const FIGURE = /[\p{N}%€$£¥¢+−×÷=±≈≠≤≥°]/u;
const LOWER = /(?=\p{Script=Latin})\p{Ll}/u;
const UPPER = /(?=\p{Script=Latin})\p{Lu}/u;

const plain = (c: string) => [...c.normalize("NFD")].length === 1;
const base = (c: string) => ([...c.normalize("NFD")][0] as string).toLowerCase();

const RULES: readonly (readonly [label: string, holds: (c: string) => boolean])[] = [
  ["Minuscules", (c) => LOWER.test(c) && plain(c)],
  ["Capitales", (c) => UPPER.test(c) && plain(c)],
  ["Accents", (c) => LOWER.test(c) || UPPER.test(c)],
  ["Chiffres", (c) => FIGURE.test(c)],
  ["Signes", () => true],
];

export function familiesOf(chars: string): Family[] {
  const visible = [...chars].filter((c) => !INVISIBLE.test(c));
  const placed = visible.map((c) => RULES.findIndex(([, holds]) => holds(c)));
  return RULES.map(([label], i) => ({ label, chars: visible.filter((_, k) => placed[k] === i) }));
}

const NAMES: Readonly<Record<string, string>> = {
  zéro: "0",
  zero: "0",
  euro: "€",
  dollar: "$",
  livre: "£",
  virgule: ",",
  point: ".",
  apostrophe: "’'",
  guillemet: "«»“”„‹›‘‚\"",
  tiret: "-–—",
  arobase: "@",
  flèche: "←↑→↓",
};

/** U+00E9, u+e9, \u00e9, 0xE9, &#xE9; and &#233; all name the same sign. */
function codeIn(query: string): number | null {
  const hex = /^(?:u\+|\\u|0x|&#x)([0-9a-f]+);?$/i.exec(query);
  if (hex) return Number.parseInt(hex[1] as string, 16);
  const decimal = /^&#(\d+);?$/.exec(query);
  return decimal ? Number(decimal[1]) : null;
}

/** One letter finds its accents, a name or a code finds its sign, and a longer text finds the signs it is written with. */
export function search(families: readonly Family[], query: string): string[] {
  const q = query.trim().normalize("NFC");
  const low = q.toLowerCase();
  const all = families.flatMap((f) => f.chars);
  const code = codeIn(q);
  if (code !== null) return all.filter((c) => c.codePointAt(0) === code);
  const named = NAMES[low];
  if (named !== undefined) return all.filter((c) => named.includes(c));
  if ([...q].length > 1) return all.filter((c) => q.includes(c));
  return all.filter((c) => (base(q) === low ? base(c) === low : c.toLowerCase() === low));
}

/** The signs of a text that the font does not have. */
export function absent(families: readonly Family[], query: string): string[] {
  const q = query.trim().normalize("NFC");
  if (codeIn(q) !== null) return [];
  const all = new Set(families.flatMap((f) => f.chars));
  return [...new Set(q)].filter((c) => !INVISIBLE.test(c) && !all.has(c));
}

export const codeOf = (c: string): string => (c.codePointAt(0) as number).toString(16).toUpperCase().padStart(4, "0");

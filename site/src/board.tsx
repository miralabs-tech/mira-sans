/** The four rules of the drawing, shown on the logo's grid. Units are the font's own: one square is one SemiBold stem. */
import type { ReactNode } from "react";
import { font } from "./font";

const U = 112;
const SLOPE = 0.64;
const ACCENT = "var(--sui-color-accent)";

const glyph = (c: string) => {
  const g = font.board[c];
  if (!g) throw new Error(`${c} is missing from .generated/font.json: add it to BOARD in site/prepare.py`);
  return g;
};

const square = (x: number, y: number) => <rect key={`${x} ${y}`} x={x} y={y} width={U} height={U} fill={ACCENT} stroke="none" />;

const cut = (x: number, y: number) => {
  const over = 32;
  return <path key={y} pathLength="1" d={`M${x - over} ${(y + over * SLOPE).toFixed(1)}L${x + U + over} ${(y - (U + over) * SLOPE).toFixed(1)}`} />;
};

const circles = (c: string, x: number) =>
  glyph(c)
    .c.filter((k, i, all) => all.findIndex((q) => q[0] === k[0] && Math.abs(q[2] - k[2]) < 3) === i)
    .map(([cx, cy, r]) => <circle pathLength="1" key={`${cx} ${r}`} cx={(x + cx).toFixed(1)} cy={(-cy).toFixed(1)} r={r} />);

export type RuleId = "trait" | "arche" | "coin" | "coupe";

interface Rule {
  readonly id: RuleId;
  readonly title: string;
  readonly text: string;
  readonly chars: string;
  readonly marks: (c: string, x: number) => ReactNode;
}

export const RULES: readonly Rule[] = [
  {
    id: "trait",
    title: "Un carreau, un trait",
    text: "L’épaisseur du trait mesure tout le reste : les hauteurs, les largeurs, les vides.",
    chars: "EH",
    marks: (c, x) => (c === "E" ? [-728, -434, -112].map((y) => square(x, y)) : [square(x, -U), square(x + glyph(c).w - U, -U)]),
  },
  { id: "arche", title: "Une seule arche", text: "Le n, le u, le m et le w partagent les deux mêmes cercles.", chars: "mw", marks: circles },
  {
    id: "coin",
    title: "Un coin franc",
    text: "Là où l’arche rejoint le fût, l’angle reste droit, comme en haut à gauche du m.",
    chars: "nd",
    marks: (c, x) => (c === "n" ? square(x, -532) : square(x + 392, -U)),
  },
  {
    id: "coupe",
    title: "Un bout coupé",
    text: "Une barre n’a qu’un bout tranché, à la pente du logo.",
    chars: "iL1",
    marks: (c, x) => (c === "i" ? [-476, -549, -678].map((y) => cut(x, y)) : cut(c === "L" ? x : x + 140, -656.3)),
  },
];

export function Board({ rule }: { readonly rule: Rule }) {
  const chars = [...rule.chars];
  const starts: number[] = [];
  let end = 0;
  for (const c of chars) {
    starts.push(end);
    end += Math.ceil(glyph(c).w / U) * U + U;
  }
  const width = end - U;
  const top = -8 * U;
  const lines = Array.from({ length: Math.round(width / U) + 3 }, (_, i) => `M${(i - 1) * U} ${top}V${U}`);
  const rows = Array.from({ length: 10 }, (_, i) => `M${-U} ${top + i * U}H${width + U}`);
  return (
    <svg key={rule.id} role="img" data-path-draw="" data-mira="cut again" aria-label={`${chars.join(", ")} sur la grille du logo`} viewBox={`${-U} ${top} ${width + 2 * U} ${9 * U}`}>
      <path d={[...lines, ...rows].join("")} fill="none" stroke="var(--sui-color-border)" strokeWidth="3" />
      <g fill="none" stroke="var(--sui-color-fg)" strokeWidth="5">
        {chars.map((c, i) => (
          <path key={c} pathLength="1" transform={`translate(${starts[i]} 0)`} d={glyph(c).d} />
        ))}
      </g>
      <g className="ink" fill="var(--sui-color-fg)">
        {chars.map((c, i) => (
          <path key={c} transform={`translate(${starts[i]} 0)`} d={glyph(c).d} />
        ))}
      </g>
      <g fill="none" stroke={ACCENT} strokeWidth="16">
        {chars.map((c, i) => (
          <g key={c}>{rule.marks(c, starts[i] as number)}</g>
        ))}
      </g>
    </svg>
  );
}

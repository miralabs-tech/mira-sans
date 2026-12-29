/** Mira Mono at work: one piece of code on its cells, and the signs each quality lights in it. */
import type { ReactNode } from "react";

const SAMPLE = `type Id = string | null;
const ROOM = 100;

const label = (id: Id) =>
  id?.slice(1) ?? "minimum";

function show(ids: Id[]) {
  const all = ids.map(label);
  return all.length <= ROOM
    ? all.join(" | ")
    : \`\${all.length} items\`;
}`;

export type QualityId = "case" | "formes" | "axe";

interface Quality {
  readonly id: QualityId;
  readonly title: string;
  readonly text: ReactNode;
  /** One group, so that split keeps the lit signs at the odd places. */
  readonly lit: RegExp;
}

export const QUALITIES: readonly Quality[] = [
  { id: "case", title: "Une seule largeur", text: <>Le <code>m</code> et le <code>i</code> occupent la même case : les colonnes tombent d’aplomb.</>, lit: /([mi])/ },
  { id: "formes", title: "Rien ne se confond", text: <>Le <code>I</code>, le <code>l</code>, le <code>1</code> et la barre <code>|</code>, puis le <code>O</code> et le zéro <code>0</code> : chacun a sa forme.</>, lit: /([Il1|O0])/ },
  { id: "axe", title: "Un seul axe", text: <>Dans <code>=&gt;</code> et <code>&lt;=</code>, le trait fait face à la pointe, même en petit corps.</>, lit: /(=>|<=|=)/ },
];

export const Code = ({ quality }: { readonly quality: Quality }) => (
  <pre key={quality.id} data-mira="cut again">
    {SAMPLE.split(quality.lit).map((part, i) => (i % 2 ? <mark key={i}>{part}</mark> : part))}
  </pre>
);

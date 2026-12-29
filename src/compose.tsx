import { Field } from "@/standarui/react/components/field";
import { useFieldContext } from "@/standarui/react/field-context";
import warning from "@miralabs-tech/icones/esm/exclamationmark.triangle.js";
import { type ReactNode, useState } from "react";
import { Action, Checks, Choices, Icon } from "./controls";
import { font, type FontId, FONTS, kilobytes, type LetterA, shapes, type Style, WEIGHTS, type Zero } from "./font";
import { renameTtf, renameWoff2, slugOf } from "./font-name";
import type { PageProps } from "./shell";
import { zip } from "./zip";

/** Windows shows 31 letters of a family, and "SemiBold" with its space takes nine. */
const LONGEST_NAME = 22;
const FORMATS = [["ttf", renameTtf], ["woff2", renameWoff2]] as const;
const FAMILIES: Readonly<Record<FontId, { readonly font: string; readonly suggestion: string; readonly word: string; readonly line: string }>> = {
  sans: { font: "var(--font-sans)", suggestion: "Mira Sans Web", word: "Départ à 10\u00a0h\u00a020 du quai\u00a008", line: "La marée passe à 08\u00a0h\u00a040" },
  mono: { font: "var(--font-mono)", suggestion: "Mira Mono Code", word: "const area = 0x0a;", line: "map(a => a + 100)" },
};

function faultOf(name: string, family: FontId, a: LetterA, zero: Zero): string | null {
  const slug = slugOf(name);
  if (!name.trim()) return "Donnez un nom à la variante.";
  if (!slug) return "Mettez au moins une lettre de a à z ou un chiffre.";
  const taken = FONTS.find((f) => slugOf(f.name).toLowerCase() === slug.toLowerCase());
  const released = taken?.id === family && a === "double" && zero === taken.zero;
  return taken && !released ? `Choisissez un autre nom : ${taken.name} existe déjà.` : null;
}

async function bytes(url: string): Promise<Uint8Array> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  return new Uint8Array(await response.arrayBuffer());
}

function save(file: Blob, name: string): void {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(file);
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 60_000);
}

interface Variant {
  readonly name: string;
  readonly family: FontId;
  readonly a: LetterA;
  readonly zero: Zero;
  readonly styles: readonly Style[];
}

async function download(root: string, { name, family, a, zero, styles }: Variant): Promise<void> {
  const slug = slugOf(name);
  const fonts = styles.flatMap((style) =>
    FORMATS.map(async ([ext, rename]) => ({
      name: `${slug}-${style}.${ext}`,
      data: rename(await bytes(`${root}variants/${family}/${a}-${zero}/${style}.${ext}`), name),
    })),
  );
  const licence = bytes(`${root}OFL.txt`).then((data) => ({ name: "OFL.txt", data }));
  save(zip(await Promise.all([...fonts, licence])), `${slug}.zip`);
}

const Shape = ({ sample, family, features, children }: { readonly sample: string; readonly family: string; readonly features: string; readonly children: ReactNode }) => (
  <>
    <b aria-hidden="true" style={{ fontFamily: family, fontFeatureSettings: features }}>
      {sample}
    </b>
    {children}
  </>
);

const NameInput = ({ value, onChange }: { readonly value: string; readonly onChange: (value: string) => void }) => {
  const field = useFieldContext();
  return (
    <input
      {...field?.controlProps}
      aria-invalid={field?.invalid || undefined}
      data-part="field:control"
      value={value}
      maxLength={LONGEST_NAME}
      autoComplete="off"
      spellCheck={false}
      onChange={(e) => onChange(e.target.value)}
    />
  );
};

const quoted = (text: string) => `"${text.replace(/["\\]/g, "\\$&")}"`;

const sheetOf = ({ name, styles }: Variant): string =>
  WEIGHTS.filter((w) => styles.includes(w.style))
    .map(
      (w) => `@font-face {
  font-family: ${quoted(name)};
  font-weight: ${w.weight};
  font-display: swap;
  src: url("${slugOf(name)}-${w.style}.woff2") format("woff2");
}`,
    )
    .join("\n");

/** What to do with the archive once it is there. */
const Next = (variant: Variant) => (
  <div className="next" role="status" data-mira="cut">
    <h2 className="mira-title-3">{variant.name} est à vous</h2>
    <p>
      Dans l’archive <strong>{slugOf(variant.name)}.zip</strong>, ouvrez les fichiers TTF pour installer la police. Pour un site, posez les WOFF2 à côté
      de votre feuille de style et collez-y ces lignes.
    </p>
    <pre role="region" aria-label="CSS de la variante" tabIndex={0}>
      {sheetOf(variant)}
    </pre>
    <Action
      idle="Copier le CSS"
      busy="Copie"
      done="CSS copié"
      failed="Le navigateur refuse la copie."
      run={() => navigator.clipboard.writeText(sheetOf(variant))}
    />
  </div>
);

const wrong = (text: string) => (
  <>
    <Icon of={warning} />
    {text}
  </>
);

export function Compose({ marque, root }: PageProps) {
  const [a, setA] = useState<LetterA>("round");
  const [zero, setZero] = useState<Zero>("slashed");
  const [styles, setStyles] = useState<readonly Style[]>(["Regular", "SemiBold"]);
  const [family, setFamily] = useState<FontId>("sans");
  const [typed, setTyped] = useState<string | null>(null);

  const [packed, setPacked] = useState<Variant | null>(null);

  const source = FONTS.find((f) => f.id === family) as (typeof FONTS)[number];
  const sample = FAMILIES[family];
  const value = typed ?? sample.suggestion;
  const name = value.trim();
  const fault = faultOf(value, family, a, zero);
  const chosen = WEIGHTS.filter((w) => styles.includes(w.style));
  const count = chosen.length;
  const many = count > 1 ? "s" : "";
  const sizes = font.variants[family][`${a}-${zero}`];

  return (
    <>
      <div className="wrap composer">
        <h1 className="mira-title-1" data-mira="cut">Composer une variante</h1>
        <div className="compose">
          <form data-mira="arch" className="form" onSubmit={(e) => e.preventDefault()}>
            <Field group label="Famille">
              <Choices
                className="choices"
                label="Famille"
                value={family}
                onChange={setFamily}
                options={FONTS.map((f) => ({
                  value: f.id,
                  content: (
                    <Shape sample="i" family={FAMILIES[f.id].font} features={shapes("double", f.zero, f.zero)}>
                      {f.name}
                    </Shape>
                  ),
                }))}
              />
            </Field>
            <Field group label="Lettre a">
              <Choices
                className="choices"
                label="Lettre a"
                value={a}
                onChange={setA}
                options={[
                  { value: "double", content: <Shape sample="a" family={sample.font} features={shapes("double", source.zero, source.zero)}>Deux étages</Shape> },
                  { value: "round", content: <Shape sample="a" family={sample.font} features={shapes("round", source.zero, source.zero)}>Rond</Shape> },
                ]}
              />
            </Field>
            <Field group label="Zéro">
              <Choices
                className="choices"
                label="Zéro"
                value={zero}
                onChange={setZero}
                options={[
                  { value: "open", content: <Shape sample="0" family={sample.font} features={shapes("double", "open", source.zero)}>Ouvert</Shape> },
                  { value: "slashed", content: <Shape sample="0" family={sample.font} features={shapes("double", "slashed", source.zero)}>Barré</Shape> },
                ]}
              />
            </Field>
            <Field group label="Graisses" invalid={count === 0} errorText={wrong("Choisissez au moins une graisse.")}>
              <Checks
                className="checks"
                label="Graisses"
                value={styles}
                onChange={setStyles}
                options={WEIGHTS.map(({ style, weight }) => ({ value: style, content: style, style: { fontWeight: weight } }))}
              />
            </Field>
            <Field
              label="Nom"
              invalid={fault !== null}
              helperText={fault === null ? "C’est le nom affiché dans vos logiciels." : null}
              errorText={fault === null ? null : wrong(fault)}
            >
              <NameInput value={value} onChange={setTyped} />
            </Field>
          </form>
          <div className="sheet" data-mira="cut" data-theme={`${marque}-jour`}>
            <div key={`${family} ${a} ${zero}`} className="show" data-mira="cut again" style={{ fontFamily: sample.font, fontFeatureSettings: shapes(a, zero, source.zero) }}>
              <p className="word" style={{ fontWeight: chosen.at(-1)?.weight ?? 600 }}>
                {sample.word}
              </p>
              <ul className="runs">
                {chosen.map(({ style, weight }) => (
                  <li key={style} style={{ fontWeight: weight }}>
                    {sample.line}
                  </li>
                ))}
              </ul>
            </div>
            <div className="pack">
              <div>
                <ul aria-label="Graisses de la variante">
                  {chosen.map(({ style }) => (
                    <li key={style}>
                      {slugOf(name) || source.file}-{style}, {kilobytes(sizes[style].ttf + sizes[style].woff2, 0)}
                    </li>
                  ))}
                </ul>
                <p className="mira-small">Pour chaque graisse, un TTF à installer et un WOFF2 pour le web.</p>
              </div>
              <Action
                variant="filled"
                idle={count === 0 ? "Télécharger" : `Télécharger ${count} graisse${many}`}
                busy="Assemblage"
                done={`Graisse${many} téléchargée${many}`}
                failed="Un fichier n’est pas arrivé. Réessayez."
                disabled={count === 0 || fault !== null}
                run={async () => {
                  const variant = { name, family, a, zero, styles: chosen.map((w) => w.style) };
                  await download(root, variant);
                  setPacked(variant);
                }}
              />
            </div>
            {packed ? <Next {...packed} /> : null}
          </div>
        </div>
      </div>
    </>
  );
}

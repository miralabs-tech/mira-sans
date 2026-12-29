import { Field } from "@/standarui/react/components/field";
import { useFieldContext } from "@/standarui/react/field-context";
import warning from "@miralabs-tech/icones/esm/exclamationmark.triangle.js";
import { type ReactNode, useState } from "react";
import { Action, Checks, Choices, Icon } from "./controls";
import { font, kilobytes, type LetterA, shapes, type Style, WEIGHTS, type Zero } from "./font";
import { renameTtf, renameWoff2, slugOf } from "./font-name";
import type { PageProps } from "./shell";
import { zip } from "./zip";

const RELEASED = "Mira Sans";
/** Windows shows 31 letters of a family, and "SemiBold" with its space takes nine. */
const LONGEST_NAME = 22;
const FORMATS = [["ttf", renameTtf], ["woff2", renameWoff2]] as const;

function faultOf(name: string, a: LetterA, zero: Zero): string | null {
  const slug = slugOf(name);
  if (!name.trim()) return "Donnez un nom à la variante.";
  if (!slug) return "Mettez au moins une lettre de a à z ou un chiffre.";
  const changed = a !== "double" || zero !== "open";
  return changed && slug.toLowerCase() === slugOf(RELEASED).toLowerCase() ? "Choisissez un autre nom : Mira Sans est la police d’origine." : null;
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
  readonly a: LetterA;
  readonly zero: Zero;
  readonly styles: readonly Style[];
}

async function download(root: string, { name, a, zero, styles }: Variant): Promise<void> {
  const slug = slugOf(name);
  const fonts = styles.flatMap((style) =>
    FORMATS.map(async ([ext, rename]) => ({
      name: `${slug}-${style}.${ext}`,
      data: rename(await bytes(`${root}variants/${a}-${zero}/${style}.${ext}`), name),
    })),
  );
  const licence = bytes(`${root}OFL.txt`).then((data) => ({ name: "OFL.txt", data }));
  save(zip(await Promise.all([...fonts, licence])), `${slug}.zip`);
}

const Shape = ({ sample, features, children }: { readonly sample: string; readonly features: string; readonly children: ReactNode }) => (
  <>
    <b aria-hidden="true" style={{ fontFeatureSettings: features }}>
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
  const [typed, setTyped] = useState("Mira Sans Web");

  const [packed, setPacked] = useState<Variant | null>(null);

  const name = typed.trim();
  const fault = faultOf(typed, a, zero);
  const chosen = WEIGHTS.filter((w) => styles.includes(w.style));
  const count = chosen.length;
  const many = count > 1 ? "s" : "";
  const sizes = font.variants[`${a}-${zero}`];

  return (
    <>
      <div className="wrap composer">
        <h1 className="mira-title-1" data-mira="cut">Composer une variante</h1>
        <div className="compose">
          <form data-mira="arch" className="form" onSubmit={(e) => e.preventDefault()}>
            <Field group label="Lettre a">
              <Choices
                className="choices"
                label="Lettre a"
                value={a}
                onChange={setA}
                options={[
                  { value: "double", content: <Shape sample="a" features={shapes("double", "open")}>Deux étages</Shape> },
                  { value: "round", content: <Shape sample="a" features={shapes("round", "open")}>Rond</Shape> },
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
                  { value: "open", content: <Shape sample="0" features={shapes("double", "open")}>Ouvert</Shape> },
                  { value: "slashed", content: <Shape sample="0" features={shapes("double", "slashed")}>Barré</Shape> },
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
              <NameInput value={typed} onChange={setTyped} />
            </Field>
          </form>
          <div className="sheet" data-mira="cut" data-theme={`${marque}-jour`}>
            <div key={`${a} ${zero}`} className="show" data-mira="cut again" style={{ fontFeatureSettings: shapes(a, zero) }}>
              <p className="word" style={{ fontWeight: chosen.at(-1)?.weight ?? 600 }}>
                Départ à 10&nbsp;h&nbsp;20 du quai&nbsp;08
              </p>
              <ul className="runs">
                {chosen.map(({ style, weight }) => (
                  <li key={style} style={{ fontWeight: weight }}>
                    La marée passe à 08&nbsp;h&nbsp;40
                  </li>
                ))}
              </ul>
            </div>
            <div className="pack">
              <div>
                <ul aria-label="Graisses de la variante">
                  {chosen.map(({ style }) => (
                    <li key={style}>
                      {slugOf(name) || "MiraSans"}-{style}, {kilobytes(sizes[style].ttf + sizes[style].woff2, 0)}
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
                  const variant = { name, a, zero, styles: chosen.map((w) => w.style) };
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

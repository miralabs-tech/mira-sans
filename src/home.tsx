import { PopoverContent, PopoverPositioner, PopoverRoot, PopoverTrigger } from "@/standarui/react/components/popover";
import { SearchField } from "@/standarui/react/components/search-field";
import { Slider } from "@/standarui/react/components/slider";
import { SplitText } from "@/standarui/react/site/split-text";
import { ToggleGroup } from "@/standarui/react/components/toggle-group";
import loupe from "@miralabs-tech/icones/esm/magnifyingglass.js";
import lines from "@miralabs-tech/icones/esm/line.3.horizontal.decrease.js";
import cross from "@miralabs-tech/icones/esm/xmark.js";
import { type ReactNode, useMemo, useRef, useState } from "react";
import { Board, RULES, type RuleId } from "./board";
import { absent, codeOf, familiesOf, search } from "./chars";
import { Code, QUALITIES, type QualityId } from "./code";
import { Action, Checks, Choices, Icon, Toggle } from "./controls";
import { fileOf, font, FONTS, italicOf, kilobytes, shapes, WEIGHTS } from "./font";
import mark from "./mark.svg" with { type: "text" };
import { useRows } from "./nav";
import type { Marque, PageProps } from "./shell";

const FAMILIES = familiesOf(font.chars);
const OPEN_AT_FIRST = ["Minuscules", "Capitales"];

const ruled = <V extends string>(rules: readonly { readonly id: V; readonly title: string; readonly text: ReactNode }[]) =>
  rules.map((r) => ({
    value: r.id,
    content: (
      <>
        <strong>{r.title}</strong>
        <span>{r.text}</span>
      </>
    ),
  }));

export function Home({ marque, root }: PageProps) {
  const night = `${marque}-nuit`;
  const day = `${marque}-jour`;
  return (
    <>
      <Hero marque={marque} />
      <div className="night-under" data-theme={night}>
        <Try marque={marque} />
      </div>
      <Construction day={day} night={night} />
      <Alphabet day={day} />
      <Reading day={day} />
      <Mono day={day} night={night} />
      <Files day={day} root={root} />
      <Closing night={night} />
    </>
  );
}

function Hero({ marque }: { readonly marque: Marque }) {
  const [weight, setWeight] = useState("600");
  return (
    <section className="hero" data-theme={`${marque}-nuit`}>
      <div className="wrap">
        <div className="m">
          <div className="mark" dangerouslySetInnerHTML={{ __html: mark }} />
          <h1 className="name">
            Mira <br />
            Sans
          </h1>
          <div key={weight} className="window" data-mira="cut again" aria-hidden="true">
            <span style={{ fontWeight: Number(weight) }}>é</span>
          </div>
          <Choices
            className="weights"
            label="Graisse de la lettre"
            shard
            value={weight}
            onChange={setWeight}
            options={WEIGHTS.map((w) => ({ value: String(w.weight), content: w.style, style: { fontWeight: w.weight } }))}
          />
        </div>
        <div className="pitch">
          <p className="mira-lead">Une police de tous les jours, tracée avec les règles du m de miralabs.</p>
          <div className="actions">
            <a href="#telecharger" data-part="button:root" data-variant="filled">
              Télécharger Mira Sans
            </a>
            <a href="composer/" data-part="button:root">
              Composer une variante
            </a>
          </div>
        </div>
      </div>
    </section>
  );
}

function Try({ marque }: { readonly marque: Marque }) {
  const [text, setText] = useState("Zoé a 10 idées pour l’été");
  const [weight, setWeight] = useState("400");
  const [size, setSize] = useState(96);
  const [round, setRound] = useState(marque === "games");
  const [slashed, setSlashed] = useState(true);
  return (
    <section id="essayer" className="day" data-theme={`${marque}-jour`}>
      <div className="wrap block">
        <div className="head">
          <h2 className="mira-title-1">Essayez-la avec vos mots</h2>
        </div>
        <textarea
          className="type"
          aria-label="Texte à essayer"
          rows={2}
          spellCheck={false}
          value={text}
          onChange={(e) => setText(e.target.value)}
          style={{
            fontSize: `min(${size}px, 16cqw)`,
            fontWeight: Number(weight),
            fontFeatureSettings: shapes(round ? "round" : "double", slashed ? "slashed" : "open"),
          }}
        />
        <div data-mira="arch" className="settings">
          <ToggleGroup
            aria-label="Graisse"
            deselectable={false}
            value={[weight]}
            onValueChange={(d) => setWeight(d.value[0] ?? weight)}
            options={WEIGHTS.map((w) => ({ value: String(w.weight), label: String(w.weight) }))}
          />
          <Slider
            label="Corps"
            min={16}
            max={160}
            value={size}
            onValueChange={(d) => setSize(d.value[0] ?? size)}
            getValueText={(d) => `${d.value} px`}
          />
          <div className="pair">
            <Toggle label="a rond" on={round} onChange={setRound} />
            <Toggle label="Zéro barré" on={slashed} onChange={setSlashed} />
          </div>
        </div>
      </div>
    </section>
  );
}

function Construction({ day, night }: { readonly day: string; readonly night: string }) {
  const [id, setId] = useState<RuleId>("arche");
  const rule = RULES.find((r) => r.id === id) as (typeof RULES)[number];
  return (
    <section id="construction" data-theme={day}>
      <div className="wrap block follow">
        <div className="head">
          <h2 className="mira-title-1">Le m donne les règles</h2>
          <p className="mira-lead lead">En SemiBold, les 62 lettres et chiffres tombent sur la grille du logo.</p>
        </div>
        <div className="build">
          <div data-mira="arch" className="board" data-theme={night}>
            <Board rule={rule} />
          </div>
          <Choices
            className="rules"
            label="Règle montrée"
            shard
            value={id}
            onChange={setId}
            options={ruled(RULES)}
          />
        </div>
      </div>
    </section>
  );
}

function Alphabet({ day }: { readonly day: string }) {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState<readonly string[]>(OPEN_AT_FIRST);
  const [glyph, setGlyph] = useState("g");
  const shown = useMemo(
    () => (query.trim() ? search(FAMILIES, query) : FAMILIES.filter((f) => open.includes(f.label)).flatMap((f) => f.chars)),
    [query, open],
  );
  const code = codeOf(glyph);
  const lost = absent(FAMILIES, query);
  const tiles = useRef<HTMLDivElement>(null);
  useRows(tiles);
  return (
    <section id="alphabet" data-theme={day}>
      <div className="wrap block follow">
        <div className="head">
          <h2 className="mira-title-1">{[...font.chars].length} caractères, le français au complet</h2>
        </div>
        <div className="glyphs">
          <div data-mira="arch" className="inspect">
            <div key={glyph} className="big" data-mira="cut again">
              {glyph}
            </div>
            <dl>
              <dt>Unicode</dt>
              <dd>U+{code}</dd>
              <dt>HTML</dt>
              <dd>{`&#x${code};`}</dd>
            </dl>
            <Action
              idle="Copier le signe"
              busy="Copie"
              done="Signe copié"
              failed="Le navigateur refuse la copie."
              run={() => navigator.clipboard.writeText(glyph)}
            />
          </div>
          <div>
            <div className="find">
              <div className="lookup">
                <SearchField
                label="Chercher un signe"
                aria-keyshortcuts="/"
                hotkey={(e) => e.key === "/"}
                clearLabel="Effacer la recherche"
                placeholder="é, zéro, U+00E9"
                icon={<Icon of={loupe} />}
                value={query}
                onValueChange={(d) => setQuery(d.value)}
                parts={{ clearTrigger: { children: <Icon of={cross} /> } }}
                />
                {query ? null : <kbd aria-hidden="true">/</kbd>}
              </div>
              <div className="filter">
                <PopoverRoot label="Familles de signes" presentation="anchored" placement="bottom-end" gap={8}>
                  <PopoverTrigger data-part="button:root popover:trigger">
                    <Icon of={lines} />
                    Filtres
                    <span className="count">{open.length}</span>
                  </PopoverTrigger>
                  <PopoverPositioner>
                    <PopoverContent>
                      <Checks
                        className="families"
                        label="Familles de signes"
                        value={open}
                        onChange={setOpen}
                        options={FAMILIES.map(({ label }) => ({ value: label, content: label }))}
                      />
                    </PopoverContent>
                  </PopoverPositioner>
                </PopoverRoot>
              </div>
            </div>
            {lost.length && shown.length ? <p className="lost">Absents de la police : {lost.join(" ")}</p> : null}
            {shown.length ? (
              <Choices ref={tiles} className="tiles" label="Signes" value={glyph} onChange={setGlyph} options={shown.map((c) => ({ value: c, content: c }))} />
            ) : (
              <p className="empty mira-body">
                Aucun signe ne correspond.
                <button
                  type="button"
                  data-part="button:root"
                  onClick={() => {
                    setQuery("");
                    setOpen(FAMILIES.map((f) => f.label));
                  }}
                >
                  Tout afficher
                </button>
              </p>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}

const Reading = ({ day }: { readonly day: string }) => (
  <section data-theme={day}>
    <div className="wrap block follow">
      <div className="head">
        <h2 className="mira-title-1">Dans un texte</h2>
      </div>
      <div className="reading">
        <p className="mira-lead">
          Le m de miralabs tient en huit traits de large. Ses deux arches sont de vrais cercles, et son pied gauche est tranché : le morceau détaché
          est devenu l’éclat.
        </p>
        <div className="text mira-body">
          <p>
            Mira Sans reprend ces mesures pour tout l’alphabet. Le n retourné donne le u, le m retourné donne le w. L’accent du é, le point du i et la
            cédille sont taillés dans l’éclat.
          </p>
          <p>
            Pour un mot à part, une vraie italique&nbsp;: <em>elle penche de dix degrés, son a est rond, son f descend sous la ligne, et ses coupes gardent l’angle du logo.</em>
          </p>
          <p className="mira-small">
            Les chiffres ont tous la même largeur : 1&nbsp;204 et 8&nbsp;730 s’alignent dans une colonne. La virgule est le point, plus une corne.
            L’apostrophe est un coin, pour ne pas se confondre avec un accent dans «&nbsp;l’été&nbsp;».
          </p>
        </div>
      </div>
    </div>
  </section>
);

function Mono({ day, night }: { readonly day: string; readonly night: string }) {
  const [id, setId] = useState<QualityId>("case");
  const quality = QUALITIES.find((q) => q.id === id) as (typeof QUALITIES)[number];
  return (
    <section id="mono" data-theme={day}>
      <div className="wrap block follow">
        <div className="head">
          <h2 className="mira-title-1">
            <span className="mono">Mira Mono</span>, pour le code
          </h2>
          <p className="mira-lead lead">Les mêmes lettres, chacune dans une case de même largeur.</p>
        </div>
        <div className="build">
          <div data-mira="arch" className="board code" data-theme={night}>
            <Code quality={quality} />
          </div>
          <Choices className="rules" label="Qualité montrée" shard value={id} onChange={setId} options={ruled(QUALITIES)} />
        </div>
      </div>
    </section>
  );
}

const Files = ({ day, root }: { readonly day: string; readonly root: string }) => (
  <section id="telecharger" data-theme={day}>
    <div className="wrap block follow">
      <div className="head">
        <h2 className="mira-title-1">Deux familles, cinq graisses</h2>
        <p className="mira-lead lead">Chaque graisse a son italique. Le TTF s’installe sur votre ordinateur, le WOFF2 se pose sur un site.</p>
      </div>
      <table className="files">
        <thead>
          <tr>
            <th scope="col">Graisse</th>
            <th scope="col" className="opt">
              Pour
            </th>
            <th scope="col" className="num">
              Droite
            </th>
            <th scope="col" className="num">
              Italique
            </th>
          </tr>
        </thead>
        {FONTS.map(({ id, name, file, uses }) => (
          <tbody key={id} className={id === "mono" ? "mono-files" : undefined}>
            <tr>
              <th scope="rowgroup" colSpan={4} className="family">
                {name}
              </th>
            </tr>
            {WEIGHTS.map(({ style, weight }) => (
              <tr key={style}>
                <th scope="row" className="sample" style={{ fontWeight: weight }}>
                  {style}
                </th>
                <td className="opt">{uses[style]}</td>
                {([[style, font.released], [italicOf(style), font.italics]] as const).map(([full, sizes]) => (
                  <td key={full} className="num">
                    {(["ttf", "woff2"] as const).map((ext) => (
                      <a
                        key={ext}
                        data-part="link:root"
                        href={`${root}fonts/${fileOf(file, full)}.${ext}`}
                        download
                        aria-label={`Télécharger ${name} ${full} en ${ext.toUpperCase()}`}
                      >
                        {ext.toUpperCase()}
                      </a>
                    ))}
                    <span className="size">{kilobytes(sizes[id][style].woff2)}</span>
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        ))}
      </table>
    </div>
  </section>
);

const Closing = ({ night }: { readonly night: string }) => (
  <section data-theme={night}>
    <div className="wrap block close">
      <div className="head">
        <h2 className="mira-title-1">
          <SplitText>{"Un a rond, un zéro barré\u00a0? Composez la vôtre"}</SplitText>
        </h2>
        <p className="mira-lead lead">Mira Sans ou Mira Mono : cochez vos formes et vos graisses, donnez un nom, téléchargez. Rien à installer.</p>
        <div className="actions">
          <a href="composer/" data-part="button:root" data-variant="filled">
            Composer une variante
          </a>
        </div>
      </div>
      <div data-mira="arch" className="forms" data-wipe-reveal="right" role="img" aria-label="Les deux formes du a et du zéro">
        <span style={{ fontFeatureSettings: shapes("double", "open") }}>a</span>
        <span style={{ fontFeatureSettings: shapes("round", "open") }}>a</span>
        <span style={{ fontFeatureSettings: shapes("double", "open") }}>0</span>
        <span style={{ fontFeatureSettings: shapes("double", "slashed") }}>0</span>
      </div>
    </div>
  </section>
);

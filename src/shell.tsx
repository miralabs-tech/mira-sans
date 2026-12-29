import { type CSSProperties, useRef, useState } from "react";
import { useSafeLayoutEffect as useLayoutEffect } from "@/standarui/react/use-safe-layout-effect";
import { useSection } from "./nav";

export type Marque = "tech" | "games";
export type Page = "home" | "compose";

export interface PageProps {
  readonly marque: Marque;
  /** Path from the page to the root of the site, "./" on the home page. */
  readonly root: string;
}

const REPOSITORY = "https://github.com/miralabs-tech/miralabs-font";
const SITES: Readonly<Record<Marque, string>> = { tech: "https://www.miralabs.tech", games: "https://github.com/miralabs-games" };

const Lockup = ({ marque }: { readonly marque: Marque }) => (
  <a className="lockup" href={SITES[marque]}>
    miralabs<span>.{marque}</span>
  </a>
);

const SECTIONS = [
  ["essayer", "Essayer"],
  ["construction", "Construction"],
  ["alphabet", "Alphabet"],
  ["mono", "Mira Mono"],
  ["telecharger", "Télécharger"],
] as const;
const IDS = SECTIONS.map(([id]) => id);

/** The shard slides to the section on screen. */
function Sections() {
  const list = useRef<HTMLElement>(null);
  const current = useSection(IDS);
  const [offset, setOffset] = useState(0);
  useLayoutEffect(() => {
    const link = list.current?.querySelector<HTMLElement>("[aria-current]");
    if (link) setOffset(link.offsetLeft);
  });
  return (
    <nav ref={list} aria-label="Pages" data-part="tabs:list" style={{ "--sui-indicator-offset": `${offset}px` } as CSSProperties}>
      {SECTIONS.map(([id, label]) => (
        <a key={id} href={`#${id}`} data-part="tabs:trigger" aria-current={id === current ? "location" : undefined}>
          {label}
        </a>
      ))}
      <a href="composer/" data-part="tabs:trigger">
        Composer une variante
      </a>
      <span data-part="tabs:indicator" hidden={current === null} />
    </nav>
  );
}

const Pages = () => (
  <nav aria-label="Pages" data-part="tabs:list">
    <a href="../" data-part="tabs:trigger">
      Les polices
    </a>
    <a href="./" data-part="tabs:trigger" aria-current="page">
      <span data-mira="shard" />
      Composer une variante
    </a>
  </nav>
);

export const Header = ({ page, marque }: { readonly page: Page; readonly marque: Marque }) => (
  <>
    <a href="#contenu" className="skip" data-part="button:root" data-snav-ignore="">
      Aller au contenu
    </a>
    <header className="bar">
      <div className="wrap nav">
        <Lockup marque={marque} />
        {page === "home" ? <Sections /> : <Pages />}
      </div>
    </header>
  </>
);

export const Footer = ({ marque }: { readonly marque: Marque }) => (
  <footer>
    <div className="wrap foot">
      <Lockup marque={marque} />
      <nav aria-label="Pied de page">
        <a data-part="link:root" href={REPOSITORY}>
          GitHub
        </a>
        <a data-part="link:root" href="https://openfontlicense.org">
          Licence OFL 1.1
        </a>
      </nav>
    </div>
  </footer>
);

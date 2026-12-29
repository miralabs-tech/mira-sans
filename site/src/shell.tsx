import type { ReactNode } from "react";

export type Marque = "tech" | "games";
export type Page = "home" | "compose";

export interface PageProps {
  readonly marque: Marque;
  /** Path from the page to the root of the site, "./" on the home page. */
  readonly root: string;
}

const REPOSITORY = "https://github.com/miralabs-tech/mira-sans";
const SITES: Readonly<Record<Marque, string>> = { tech: "https://www.miralabs.tech", games: "https://github.com/miralabs-games" };

const Lockup = ({ marque }: { readonly marque: Marque }) => (
  <a className="lockup" href={SITES[marque]}>
    miralabs<span>.{marque}</span>
  </a>
);

const Tab = ({ href, here, children }: { readonly href: string; readonly here?: boolean; readonly children: ReactNode }) => (
  <a href={href} data-part="tabs:trigger" aria-current={here ? "page" : undefined}>
    {here ? <span data-mira="shard" /> : null}
    {children}
  </a>
);

export const Header = ({ page, marque }: { readonly page: Page; readonly marque: Marque }) => (
  <header className="wrap nav">
    <Lockup marque={marque} />
    <nav aria-label="Pages" data-part="tabs:list">
      {page === "home" ? (
        <>
          <Tab href="#essayer">Essayer</Tab>
          <Tab href="#construction">Construction</Tab>
          <Tab href="#alphabet">Alphabet</Tab>
          <Tab href="composer/">Composer une variante</Tab>
        </>
      ) : (
        <>
          <Tab href="../">Mira Sans</Tab>
          <Tab href="./" here>
            Composer une variante
          </Tab>
        </>
      )}
    </nav>
  </header>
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

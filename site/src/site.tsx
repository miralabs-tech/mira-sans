import { StandaruiNavProvider } from "@/standarui/react";
import { Compose } from "./compose";
import { Home } from "./home";
import { plugins } from "./nav";
import { Footer, Header, type Page, type PageProps } from "./shell";

const PAGES = { home: Home, compose: Compose } as const;

export function Site({ page, ...props }: PageProps & { readonly page: Page }) {
  const Content = PAGES[page];
  return (
    <StandaruiNavProvider plugins={plugins}>
      <div className="page" data-theme={`${props.marque}-nuit`}>
        <Header page={page} marque={props.marque} />
        <main id="contenu">
          <Content {...props} />
        </main>
        <Footer marque={props.marque} />
      </div>
    </StandaruiNavProvider>
  );
}

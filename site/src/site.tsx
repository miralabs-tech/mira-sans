import { StandaruiNavProvider } from "@/standarui/react";
import { Compose } from "./compose";
import { Home } from "./home";
import { Footer, type Page, type PageProps } from "./shell";

const PAGES = { home: Home, compose: Compose } as const;

export function Site({ page, ...props }: PageProps & { readonly page: Page }) {
  const Content = PAGES[page];
  return (
    <StandaruiNavProvider>
      <div className="page" data-theme={`${props.marque}-nuit`}>
        <Content {...props} />
        <Footer marque={props.marque} />
      </div>
    </StandaruiNavProvider>
  );
}

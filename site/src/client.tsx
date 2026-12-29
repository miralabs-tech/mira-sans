import "./standarui/styles/site/page-transition.css";
import "./standarui/styles/site/path-draw.css";
import "./standarui/styles/site/split-text.css";
import "./standarui/styles/site/wipe-reveal.css";
import "./mira.css";
import "./site.css";
import { hydrateRoot } from "react-dom/client";
import type { Marque, Page } from "./shell";
import { Site } from "./site";

const { page, marque, root } = document.documentElement.dataset as { page: Page; marque: Marque; root: string };
hydrateRoot(document.getElementById("site") as HTMLElement, <Site page={page} marque={marque} root={root} />);

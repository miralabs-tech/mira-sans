/** Writes the site in dist/: one bundle, and each page already rendered, for miralabs.tech and for miralabs.games. */
import { cp, rm } from "node:fs/promises";
import { join } from "node:path";
import { createElement } from "react";
import { renderToString } from "react-dom/server";
import { fileOf, FONTS, italicOf, WEIGHTS } from "../src/font";
import type { Marque, Page } from "../src/shell";
import { Site } from "../src/site";

const site = join(import.meta.dir, "..");
export const dist = join(site, "dist");

const PAGES: readonly { readonly path: string; readonly page: Page; readonly marque: Marque }[] = [
  { path: "", page: "home", marque: "tech" },
  { path: "composer/", page: "compose", marque: "tech" },
  { path: "games/", page: "home", marque: "games" },
  { path: "games/composer/", page: "compose", marque: "games" },
];

const TEXTS: Readonly<Record<Page, { readonly title: string; readonly description: string }>> = {
  home: {
    title: "Mira Sans et Mira Mono, les polices de miralabs",
    description: "Deux polices libres, tracées avec les règles du m de miralabs : Mira Sans pour lire, Mira Mono pour coder. Cinq graisses et leurs italiques, le français au complet.",
  },
  compose: {
    title: "Composer une variante de Mira Sans ou de Mira Mono",
    description: "Choisissez la famille, la forme du a et du zéro, vos graisses et un nom, puis téléchargez votre variante.",
  },
};

/** The browser reads this rule before an external sheet has come: left in page-transition.css alone, most returns to the home page cut dry. */
const CROSSING = "@view-transition{navigation:auto;types:sui-page}";

const PRELOADED: readonly string[] = ["Regular", "SemiBold"];

function html({ page, marque, path }: (typeof PAGES)[number], script: string, style: string): string {
  const root = "../".repeat(path.split("/").length - 1) || "./";
  const { title, description } = TEXTS[page];
  const file = (name: string, s: string) => `${root}fonts/${fileOf(name, s)}.woff2`;
  const face = (family: string, weight: number, slant: string, url: string) =>
    `@font-face{font-family:"${family}";font-weight:${weight};font-style:${slant};font-display:swap;src:url("${url}") format("woff2")}`;
  const faces = FONTS.flatMap((f) =>
    WEIGHTS.flatMap((w) => [face(f.name, w.weight, "normal", file(f.file, w.style)), face(f.name, w.weight, "italic", file(f.file, italicOf(w.style)))]),
  );
  return `<!doctype html>
<html lang="fr" data-theme="${marque}-nuit" data-page="${page}" data-marque="${marque}" data-root="${root}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${title}</title>
<meta name="description" content="${description}">
${marque === "games" ? '<meta name="robots" content="noindex">\n' : ""}<link rel="icon" href="${root}icon.svg" type="image/svg+xml">
${PRELOADED.map((s) => `<link rel="preload" href="${file("MiraSans", s)}" as="font" type="font/woff2" crossorigin>`).join("\n")}
<style>${CROSSING}${faces.join("")}</style>
<link rel="stylesheet" href="${root}assets/${style}">
<script type="module" src="${root}assets/${script}"></script>
</head>
<body><div id="site">${renderToString(createElement(Site, { page, marque, root }))}</div></body>
</html>
`;
}

export async function build(): Promise<void> {
  await rm(dist, { recursive: true, force: true });
  const bundle = await Bun.build({
    entrypoints: [join(site, "src/client.tsx")],
    outdir: join(dist, "assets"),
    naming: "[name]-[hash].[ext]",
    minify: true,
    define: { "process.env.NODE_ENV": '"production"' },
  });
  const named = (ext: string) => {
    const found = bundle.outputs.find((o) => o.path.endsWith(ext));
    if (!found) throw new Error(`the bundle holds no ${ext} file`);
    return found.path.split(/[\\/]/).at(-1) as string;
  };
  await Promise.all([
    ...PAGES.map((p) => Bun.write(join(dist, p.path, "index.html"), html(p, named(".js"), named(".css")))),
    cp(join(site, "font/released"), join(dist, "fonts"), { recursive: true }),
    cp(join(site, "font/variants"), join(dist, "variants"), { recursive: true }),
    cp(join(site, "font/OFL.txt"), join(dist, "OFL.txt")),
    cp(join(site, "src/icon.svg"), join(dist, "icon.svg")),
  ]);
  for (const o of bundle.outputs) console.log(o.path.split(/[\\/]/).at(-1), `${Math.round(Bun.gzipSync(await o.arrayBuffer()).length / 1000)} kB gzipped`);
  console.log(PAGES.length, "pages in", dist);
}

if (import.meta.main) await build();

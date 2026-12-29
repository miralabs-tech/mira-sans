/** Checks the built site in real browsers: bun e2e/check.ts [folder for screenshots]. Exit 1 when something is off. */
import { join } from "node:path";
import { type Browser, type BrowserContextOptions, chromium, firefox, type Page, webkit } from "playwright";
import { build } from "../scripts/build";
import { serve } from "../scripts/serve";

const WIDTHS = [320, 390, 768, 1024, 1440, 1920];
const AT_ONCE = 5;
const shots = process.argv[2];

let faults = 0;
const fault = (text: string) => {
  faults++;
  console.log("FAULT", text);
};
const expect = (holds: boolean, text: string) => holds || fault(text);

await build();
const server = serve(0);
const site = `${server.url}mira-sans/`;
const browsers = { chromium: await chromium.launch(), firefox: await firefox.launch(), webkit: await webkit.launch() };

interface Visit extends BrowserContextOptions {
  readonly browser?: Browser;
  readonly width?: number;
  readonly settle?: number;
  /** The visit breaks something on purpose: the errors it writes in the console are expected. */
  readonly quiet?: boolean;
}

async function visit(path: string, use: (page: Page) => Promise<void>, { browser = browsers.chromium, width = 1440, settle = 1800, quiet, ...options }: Visit = {}) {
  const context = await browser.newContext({ viewport: { width, height: 900 }, ...options });
  context.setDefaultTimeout(5000);
  const page = await context.newPage();
  const where = `/${path} ${width}`;
  page.on("pageerror", (e) => !quiet && fault(`${where}: ${String(e).slice(0, 300)}`));
  page.on("console", (m) => !quiet && ["error", "warning"].includes(m.type()) && fault(`${where}: ${m.text().slice(0, 300)}`));
  await page.goto(site + path);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(settle);
  await use(page);
  await context.close();
}

const shot = async (page: Page, name: string, fullPage = false) => {
  if (shots) await page.screenshot({ path: join(shots, `${name}.png`), fullPage });
};

/** The inputs of standarui are hidden behind their label, which is what a visitor presses. */
const press = (page: Page, label: string) => page.locator("label", { hasText: new RegExp(`^${label}$`) }).click();

/** Overflow, targets under 44 px, cut labels and weak contrast, read on what is painted. */
const audit = (page: Page) =>
  page.evaluate(() => {
    const found = new Set<string>();
    const ids = [...document.querySelectorAll("[id]")].map((e) => e.id);
    for (const id of ids.filter((x, i) => ids.indexOf(x) !== i)) found.add(`id used twice: ${id}`);
    const channel = (v: number) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
    const light = ([r = 0, g = 0, b = 0]: number[]) => 0.2126 * channel(r / 255) + 0.7152 * channel(g / 255) + 0.0722 * channel(b / 255);
    const rgba = (css: string) => {
      const n = (css.match(/[\d.]+/g) ?? []).map(Number);
      const unit = css.startsWith("color(srgb") ? 255 : 1;
      return [(n[0] ?? 0) * unit, (n[1] ?? 0) * unit, (n[2] ?? 0) * unit, n[3] ?? 1];
    };
    const ground = (e: Element): number[] => {
      const chosen = e.closest("[data-part~='toggle-group:item'][data-state='on']");
      if (chosen) return rgba(getComputedStyle(chosen.parentElement?.querySelector("[data-part~='toggle-group:indicator']") as Element).backgroundColor);
      for (let at: Element | null = e; at; at = at.parentElement) {
        const c = rgba(getComputedStyle(at).backgroundColor);
        if ((c[3] ?? 0) > 0.99) return c;
      }
      return [255, 255, 255];
    };
    for (const e of document.querySelectorAll<HTMLElement>(".page *")) {
      const box = e.getBoundingClientRect();
      if (!box.width || !box.height || e.closest("svg")) continue;
      const style = getComputedStyle(e);
      const label = `${e.tagName}.${e.className} "${(e.textContent ?? "").trim().slice(0, 24)}"`;
      const beyond = Math.round(box.right - document.documentElement.clientWidth);
      if ((beyond > 1 || box.left < -1) && !e.closest(".mark")) found.add(`leaves the screen by ${Math.max(beyond, Math.round(-box.left))} px: ${label}`);
      if (e.matches("a, button, input:not(label input), textarea, label:has(input)") && box.height < 43.5) found.add(`target of ${Math.round(box.height)} px: ${label}`);
      if (e.matches("a, button") && e.scrollWidth > e.clientWidth + 1 && style.display !== "inline") found.add(`cut label: ${label}`);
      const speaks = [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent?.trim());
      if (!speaks || style.visibility === "hidden" || e.closest(":disabled") || style.opacity === "0") continue;
      const [high = 0, low = 0] = [light(rgba(style.color)), light(ground(e))].sort((a, b) => b - a);
      const contrast = (high + 0.05) / (low + 0.05);
      if (contrast < (Number.parseFloat(style.fontSize) >= 24 ? 3 : 4.5)) found.add(`contrast of ${contrast.toFixed(2)}: ${label}`);
    }
    return [...found];
  });

const jobs: (() => Promise<void>)[] = [];

for (const path of ["", "composer/", "games/", "games/composer/"])
  for (const width of WIDTHS)
    jobs.push(() =>
      visit(
        path,
        async (page) => {
          for (const f of await audit(page)) fault(`/${path} ${width}: ${f}`);
          await shot(page, `${path.replaceAll("/", "-") || "home-"}${width}`, true);
        },
        { width },
      ),
    );

jobs.push(() =>
  visit("", async (page) => {
    for (const [i, rule] of ["EH", "mw", "nd", "iL1"].entries()) {
      await page.locator(".rules label").nth(i).click();
      const name = await page.locator(".board svg").getAttribute("aria-label");
      expect(name === `${[...rule].join(", ")} sur la grille du logo`, `rule ${i + 1} shows ${name}`);
      await page.waitForTimeout(500);
      await shot(page, `rule-${i + 1}`);
    }
    await page.locator(".weights label").first().click();
    expect((await page.locator(".window span").evaluate((e) => getComputedStyle(e).fontWeight)) === "300", "the big letter keeps its weight");
    await page.getByRole("radio", { name: "700" }).click();
    await page.getByRole("slider", { name: "Corps" }).press("End");
    const type = await page.locator(".type").evaluate((e) => [getComputedStyle(e).fontWeight, getComputedStyle(e).fontSize].join(" "));
    expect(type === "700 160px", `the tried text is ${type} instead of 700 160px`);
  }),
);

jobs.push(() =>
  visit("", async (page) => {
    const tiles = page.locator(".tiles label");
    const before = await tiles.count();
    const filters = page.getByRole("button", { name: /Filtres/ });
    await filters.click();
    await press(page, "Accents");
    expect((await tiles.count()) > before + 100, `accents bring ${(await tiles.count()) - before} signs`);
    await page.waitForTimeout(500);
    await shot(page, "filters");
    for (const f of await audit(page)) fault(`filters open: ${f}`);
    await page.keyboard.press("Escape");
    await page.waitForTimeout(500);
    expect((await page.getByRole("dialog").count()) === 0, "Escape leaves the filters open");
    expect(await filters.evaluate((e) => e === document.activeElement), "focus does not come back to Filtres");
    const box = page.getByRole("searchbox");
    for (const [query, least, most] of [["e", 9, 20], ["U+00E9", 1, 1], ["zéro", 1, 1], ["Ą", 2, 2]] as const) {
      await box.fill(query);
      const n = await tiles.count();
      expect(n >= least && n <= most, `searching ${query} finds ${n} signs`);
    }
    await box.fill("ж");
    expect(await page.getByText("Aucun signe ne correspond").isVisible(), "an empty search says nothing");
    await page.getByRole("button", { name: "Tout afficher" }).click();
    expect((await tiles.count()) > 300, `everything shows ${await tiles.count()} signs`);
  }),
);

jobs.push(() =>
  visit(
    "",
    async (page) => {
      await page.locator(".tiles label").nth(1).click();
      await page.getByRole("button", { name: "Copier le signe" }).click();
      await page.waitForTimeout(300);
      await shot(page, "copied");
      expect((await page.evaluate(() => navigator.clipboard.readText())) === "b", "the copied sign is not the chosen one");
    },
    { permissions: ["clipboard-read", "clipboard-write"] },
  ),
);

for (const [name, browser] of Object.entries(browsers))
  jobs.push(() =>
    visit(
      "composer/",
      async (page) => {
        await press(page, "Bold");
        await page.getByRole("textbox", { name: "Nom" }).fill("Été 2027");
        const button = page.getByRole("button", { name: "Télécharger 3 graisses" });
        const width = (await button.boundingBox())?.width;
        const [download] = await Promise.all([page.waitForEvent("download"), button.click()]);
        await page.waitForTimeout(700);
        await shot(page, `downloaded-${name}`);
        expect((await button.getAttribute("data-status")) === "done", `${name}: the button does not say it is done`);
        expect((await button.boundingBox())?.width === width, `${name}: the button changes width`);
        expect(download.suggestedFilename() === "Ete2027.zip", `${name}: the archive is called ${download.suggestedFilename()}`);
        const bytes = [...(await Bun.file(await download.path()).bytes())];
        const fonts = await page.evaluate(async (all) => {
          const file = Uint8Array.from(all);
          const v = new DataView(file.buffer);
          const read: string[] = [];
          for (let at = 0; v.getUint32(at, true) === 0x04034b50; ) {
            const size = v.getUint32(at + 18, true);
            const start = at + 30 + v.getUint16(at + 26, true);
            const entry = new TextDecoder().decode(file.subarray(at + 30, start));
            if (!entry.endsWith(".txt")) await new FontFace("Trial", file.slice(start, start + size)).load();
            read.push(entry);
            at = start + size;
          }
          return read;
        }, bytes);
        const want = ["Regular", "SemiBold", "Bold"].flatMap((s) => [`Ete2027-${s}.ttf`, `Ete2027-${s}.woff2`]);
        expect(fonts.join() === [...want, "OFL.txt"].join(), `${name}: the archive holds ${fonts.join(", ")}`);
        console.log(`${name} loads the ${fonts.length - 1} fonts of the archive`);
      },
      { browser, acceptDownloads: true },
    ),
  );

jobs.push(() =>
  visit("composer/", async (page) => {
    const button = page.locator(".pack button");
    const name = page.getByRole("textbox", { name: "Nom" });
    const refused = async (text: string) => {
      expect(await page.locator("[data-part~='field:error-text']", { hasText: text }).isVisible(), `missing message: ${text}`);
      expect(await button.isDisabled(), `the download stays open under: ${text}`);
    };
    await name.fill("");
    await refused("Donnez un nom à la variante.");
    await name.fill("ж");
    await refused("Mettez au moins une lettre");
    await name.fill("mira sans");
    await refused("Choisissez un autre nom");
    await page.locator(".choices label").nth(0).click();
    await page.locator(".choices label").nth(2).click();
    expect(await button.isEnabled(), "the released font under its own name is refused");
    for (const style of ["Regular", "SemiBold"]) await press(page, style);
    await refused("Choisissez au moins une graisse.");
    for (const f of await audit(page)) fault(`refusals: ${f}`);
    await shot(page, "refused", true);
  }),
);

jobs.push(() =>
  visit(
    "composer/",
    async (page) => {
      await page.route("**/variants/**", (route) => route.abort());
      await page.getByRole("button", { name: /Télécharger/ }).click();
      await page.waitForTimeout(1200);
      expect(await page.getByText("Un fichier n’est pas arrivé").isVisible(), "a lost file is not reported");
      expect((await page.locator(".pack button").getAttribute("data-status")) === "idle", "the button does not come back after a lost file");
      await shot(page, "lost-file");
    },
    { quiet: true },
  ),
);

jobs.push(() =>
  visit(
    "",
    async (page) => {
      const moving = await page.evaluate(() => document.getAnimations().length);
      expect(moving === 0, `${moving} animations with reduced motion`);
    },
    { reducedMotion: "reduce", settle: 300 },
  ),
);

jobs.push(() =>
  visit(
    "",
    async (page) => {
      expect(await page.getByRole("heading", { level: 1 }).isVisible(), "no title without JavaScript");
      const links = await page.locator("a[href]").evaluateAll((all) => all.map((a) => (a as HTMLAnchorElement).href));
      const inside = [...new Set(links.filter((l) => l.startsWith(site)).map((l) => l.replace(/#.*/, "")))];
      const lost = (await Promise.all(inside.map(async (l) => ((await fetch(l)).ok ? "" : l)))).filter(Boolean);
      expect(inside.length === 12 && lost.length === 0, `${inside.length} internal links, lost: ${lost.join(", ") || "none"}`);
    },
    { javaScriptEnabled: false },
  ),
);

for (const path of ["", "composer/"])
  jobs.push(() =>
    visit(path, async (page) => {
      const seen: string[] = [];
      for (let i = 0; i < 16; i++) {
        await page.keyboard.press("Tab");
        seen.push(
          await page.evaluate(() => {
            const e = document.activeElement as HTMLElement;
            if (e === document.body) return "(end)";
            const ringed = [e, e.closest("label"), e.closest("[data-part~='slider:control']")].some((x) => {
              const s = x && getComputedStyle(x);
              return s && s.outlineStyle !== "none" && Number.parseFloat(s.outlineWidth) >= 3;
            });
            return `${ringed ? "" : "NO RING "}${(e.closest("label") ?? e).textContent?.trim().slice(0, 18) || e.getAttribute("aria-label") || e.tagName}`;
          }),
        );
      }
      for (const s of seen.filter((x) => x.startsWith("NO RING"))) fault(`/${path} keyboard: ${s}`);
      console.log(`/${path} keyboard:`, seen.join(" > "));
    }),
  );

for (const [path, want] of [["", "normal"], ["composer/", "normal"], ["games/", '"ss01"'], ["games/composer/", '"ss01"']] as const)
  jobs.push(() =>
    visit(path, async (page) => {
      const wrong = await page.evaluate(
        (features) =>
          [...document.querySelectorAll<HTMLElement>(".page *")]
            .filter((e) => [...e.childNodes].some((n) => n.nodeType === 3 && /a/.test(n.textContent ?? "")))
            .filter((e) => !e.closest("svg, .type, [style*=font-feature-settings]") && getComputedStyle(e).fontFeatureSettings !== features)
            .map((e) => `${e.tagName} "${e.textContent?.slice(0, 20)}"`),
        want,
      );
      for (const w of wrong) fault(`/${path} shape of the a: ${w}`);
      if (path === "games/") expect((await page.locator(".type").evaluate((e) => getComputedStyle(e).fontFeatureSettings)).startsWith('"ss01"'), "the text to try on games starts with the other a");
    }),
  );

const started = performance.now();
const queue = jobs.values();
await Promise.all(
  Array.from({ length: AT_ONCE }, async () => {
    for (const job of queue) await job().catch((e) => fault(String(e).slice(0, 500)));
  }),
);
await Promise.all(Object.values(browsers).map((b) => b.close()));
server.stop(true);
console.log(`${jobs.length} checks in ${Math.round((performance.now() - started) / 1000)} s,`, faults ? `${faults} faults` : "no fault");
process.exit(faults ? 1 : 0);

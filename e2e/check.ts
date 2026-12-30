/** Checks the built site in real browsers: bun e2e/check.ts [folder for screenshots]. Exit 1 when something is off. */
import { join } from "node:path";
import { type Browser, type BrowserContextOptions, chromium, type Download, firefox, type Page, webkit } from "playwright";
import { build } from "../scripts/build";
import { serve } from "../scripts/serve";
import { FONTS, shapes } from "../src/font";

const WIDTHS = [320, 390, 768, 1024, 1110, 1440, 1920];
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
const site = `${server.url}miralabs-font/`;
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

/** The entries of the archive, each font loaded by the browser, with the advances of i and m in it. */
const readArchive = async (page: Page, download: Download) =>
  page.evaluate(async (all) => {
    const file = Uint8Array.from(all);
    const v = new DataView(file.buffer);
    const read: { name: string; i: number; m: number }[] = [];
    const ink = document.createElement("canvas").getContext("2d") as CanvasRenderingContext2D;
    for (let at = 0; v.getUint32(at, true) === 0x04034b50; ) {
      const size = v.getUint32(at + 18, true);
      const start = at + 30 + v.getUint16(at + 26, true);
      const name = new TextDecoder().decode(file.subarray(at + 30, start));
      let [i, m] = [0, 0];
      if (!name.endsWith(".txt")) {
        const face = await new FontFace(`Trial${read.length}`, file.slice(start, start + size)).load();
        document.fonts.add(face);
        ink.font = `100px Trial${read.length}, serif`;
        [i, m] = [ink.measureText("i").width, ink.measureText("m").width];
      }
      read.push({ name, i, m });
      at = start + size;
    }
    return read;
  }, [...(await Bun.file(await download.path()).bytes())]);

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
      const panel = e.matches("a, button, textarea, label:has(input)") && e.closest('.sheet, [data-mira~="arch"]');
      const past = panel ? Math.round(box.right - panel.getBoundingClientRect().right) : 0;
      if (past > 1) found.add(`leaves its panel by ${past} px: ${label}`);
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
    for (const [query, want] of [["&#233;", "é"], ["\\u00e9", "é"], ["été", "té"], ["  zéro ", "0"]] as const) {
      await box.fill(query);
      const got = (await tiles.allTextContents()).join("");
      expect(got === want, `searching ${query} finds ${got} instead of ${want}`);
    }
    await box.fill("thé ж");
    expect(await page.getByText("Absents de la police : ж").isVisible(), "a sign the font lacks is not named");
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
        expect(await page.locator(".next pre").textContent().then((t) => ['font-family: "Été 2027"', 'url("Ete2027-Bold.woff2")'].every((x) => t?.includes(x))), `${name}: the end does not say how to use the variant`);
        const fonts = (await readArchive(page, download)).map((f) => f.name);
        const want = ["Regular", "SemiBold", "Bold"].flatMap((s) => [`Ete2027-${s}.ttf`, `Ete2027-${s}.woff2`]);
        expect(fonts.join() === [...want, "OFL.txt"].join(), `${name}: the archive holds ${fonts.join(", ")}`);
        console.log(`${name} loads the ${fonts.length - 1} fonts of the archive`);
        const family = await page.locator(".next pre").evaluate((e) => getComputedStyle(e).fontFamily.replace(/["']/g, ""));
        expect(family.startsWith("Mira Mono"), `${name}: the code at the end is set in ${family}`);
      },
      { browser, acceptDownloads: true },
    ),
  );

for (const [name, browser] of Object.entries(browsers))
  jobs.push(() =>
    visit(
      "composer/",
      async (page) => {
        await press(page, "iMira Mono");
        const typed = await page.getByRole("textbox", { name: "Nom" }).inputValue();
        expect(typed === "Mira Mono Code", `${name}: Mira Mono suggests ${typed}`);
        const [download] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Télécharger 2 graisses" }).click()]);
        await page.waitForTimeout(700);
        await shot(page, `downloaded-mono-${name}`);
        expect(download.suggestedFilename() === "MiraMonoCode.zip", `${name}: the archive is called ${download.suggestedFilename()}`);
        const entries = await readArchive(page, download);
        const want = ["Regular", "SemiBold"].flatMap((s) => [`MiraMonoCode-${s}.ttf`, `MiraMonoCode-${s}.woff2`]);
        const names = entries.map((f) => f.name).join(", ");
        expect(names === [...want, "OFL.txt"].join(", "), `${name}: the archive of Mira Mono holds ${names}`);
        for (const f of entries.filter((f) => f.name !== "OFL.txt")) expect(f.i > 0 && f.i === f.m, `${name}: in ${f.name} i advances ${f.i} and m ${f.m}`);
        console.log(`${name} loads the ${entries.length - 1} fonts of Mira Mono, all of one width`);
      },
      { browser, acceptDownloads: true },
    ),
  );

for (const width of [320, 1440])
  jobs.push(() =>
    visit(
      "composer/",
      async (page) => {
        const box = page.getByRole("textbox", { name: "Nom" });
        await press(page, "iMira Mono");
        expect((await box.inputValue()) === "Mira Mono Code", `${width}: Mira Mono suggests ${await box.inputValue()}`);
        await page.waitForTimeout(700);
        for (const f of await audit(page)) fault(`compose Mira Mono ${width}: ${f}`);
        await shot(page, `compose-mono-${width}`, true);
        for (const typed of ["Quai 8", ""]) {
          await box.fill(typed);
          await press(page, "iMira Sans");
          expect((await box.inputValue()) === typed, `${width}: a change of family turns "${typed}" into "${await box.inputValue()}"`);
          await press(page, "iMira Mono");
        }
      },
      { width },
    ),
  );

jobs.push(() =>
  visit("", async (page) => {
    const tried = FONTS.flatMap((f) =>
      (["double", "round"] as const).flatMap((a) =>
        (["open", "slashed"] as const).map((zero) => ({ family: f.name, path: `variants/${f.id}/${a}-${zero}/Regular.woff2`, features: shapes(a, zero, f.zero) })),
      ),
    );
    await page.evaluate(() => {
      const line = document.createElement("div");
      line.id = "trial";
      line.textContent = "a0 Aa0";
      line.style.cssText = "position: fixed; inset: 0 auto auto 0; z-index: 99; padding: 20px; background: #fff; color: #000; font-size: 120px; line-height: 1.4; white-space: pre";
      document.body.append(line);
    });
    const paint = async (family: string, features: string) => {
      await page.locator("#trial").evaluate(
        async (e, [family, features]) => {
          e.style.fontFamily = `"${family}"`;
          e.style.fontFeatureSettings = features as string;
          await document.fonts.load(`120px "${family}"`, "a0 Aa0");
          await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
        },
        [family, features] as const,
      );
      return page.locator("#trial").screenshot();
    };
    for (const [n, { family, path, features }] of tried.entries()) {
      await page.evaluate(async ([name, url]) => document.fonts.add(await new FontFace(name as string, `url(${url})`).load()), [`Variant${n}`, path] as const);
      const released = await paint(family, features);
      const variant = await paint(`Variant${n}`, "normal");
      expect(released.equals(variant), `${path} does not look like ${family} with ${features}`);
    }
    console.log(`${tried.length} previews compared with their download`);
  }),
);

for (const path of ["", "games/"])
  jobs.push(() =>
    visit(path, async (page) => {
      const slanted = page.locator(".reading em");
      await slanted.scrollIntoViewIfNeeded();
      await shot(page, `${path.replaceAll("/", "-") || "home-"}italic`);
      const loaded = await page.evaluate(async () => {
        await document.fonts.ready;
        return [...document.fonts].filter((f) => f.style === "italic" && f.status === "loaded").map((f) => `${f.family.replaceAll('"', "")} ${f.weight}`);
      });
      expect(loaded.join() === "Mira Sans 400", `/${path} loads these italics: ${loaded.join(", ") || "none"}`);
    }),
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
    const choose = (i: number) => page.locator(".choices label").nth(i).click();
    await choose(2);
    await choose(4);
    expect(await button.isEnabled(), "the released font under its own name is refused");
    await choose(1);
    await name.fill("Mira Sans");
    await refused("Mira Sans existe déjà.");
    await name.fill("Mira Mono");
    await choose(3);
    await refused("Mira Mono existe déjà.");
    await choose(2);
    await choose(5);
    expect(await button.isEnabled(), "Mira Mono under its own name and shapes is refused");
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
      const moving = await page.evaluate(() => document.getAnimations().filter((a) => a.timeline instanceof DocumentTimeline).length);
      expect(moving === 0, `${moving} animations with reduced motion`);
      const veiled = await page.evaluate(() => [...document.querySelectorAll(".ink, [data-split-text-unit], [data-wipe-reveal]")].filter((e) => getComputedStyle(e).opacity !== "1" || !["none", ""].includes(getComputedStyle(e).maskImage)).length);
      expect(veiled === 0, `${veiled} contents wait for the scroll with reduced motion`);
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
      expect(inside.length === 42 && lost.length === 0, `${inside.length} internal links, lost: ${lost.join(", ") || "none"}`);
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

for (const width of [320, 1440])
  jobs.push(() =>
    visit(
      "",
      async (page) => {
        for (const [i, [id, want]] of ([["case", "i m"], ["formes", "0 1 I O l |"], ["axe", "<= = =>"]] as const).entries()) {
          await page.locator("#mono .rules label").nth(i).click();
          await page.waitForTimeout(500);
          const seen = await page.locator("#mono pre").evaluate((pre) => {
            const marks = [...pre.querySelectorAll("mark")];
            return {
              lit: [...new Set(marks.map((m) => m.textContent ?? ""))].sort().join(" "),
              widths: marks.map((m) => m.getBoundingClientRect().width),
              beyond: pre.scrollWidth - pre.clientWidth,
              loaded: [...document.fonts].some((f) => f.family.replace(/["']/g, "") === "Mira Mono" && f.status === "loaded"),
            };
          });
          expect(seen.lit === want, `${width}: ${id} lights ${seen.lit} instead of ${want}`);
          expect(seen.beyond <= 0, `${width}: the code overflows by ${seen.beyond} px on ${id}`);
          if (id === "case") expect(Math.max(...seen.widths) - Math.min(...seen.widths) <= 0.1, `${width}: the lit cells are from ${Math.min(...seen.widths)} to ${Math.max(...seen.widths)} px wide`);
          expect(seen.loaded, `${width}: no face of Mira Mono is loaded`);
          await shot(page, `mono-${width}-${i + 1}`);
        }
        if (width !== 1440) return;
        const state = () =>
          page.evaluate(() => {
            const pre = document.querySelector("#mono pre") as Element;
            return {
              cuts: document.getAnimations().filter((a) => (a.effect as KeyframeEffect).target === pre && a.playState === "running").map((a) => `${(a as CSSAnimation).animationName} ${a.effect?.getComputedTiming().duration}`).join(),
              lit: [...pre.querySelectorAll("mark")].map((m) => m.textContent).join(" "),
            };
          });
        await page.locator("#mono .rules label").first().click();
        const clicked = await state();
        expect(clicked.cuts === "mira-cut 300", `a click on a quality plays ${clicked.cuts || "nothing"}`);
        await page.waitForTimeout(500);
        await page.keyboard.press("ArrowDown");
        const pressed = await state();
        expect(pressed.cuts === "", `an arrow key on a quality plays ${pressed.cuts}`);
        expect(pressed.lit !== clicked.lit, "an arrow key leaves the lit signs as they are");
      },
      { width },
    ),
  );

/* The laws of the design system that can be measured. */

jobs.push(() =>
  visit("", async (page) => {
    for (const [link, title] of [["Essayer", "Essayez-la"], ["Alphabet", "caractères"], ["Mira Mono", "pour le code"], ["Télécharger", "Deux familles"]] as const) {
      await page.getByRole("navigation", { name: "Pages" }).getByRole("link", { name: link, exact: true }).click();
      await page.waitForTimeout(1300);
      const here = await page.locator(".bar [aria-current]").textContent();
      expect(here === link, `you are here says ${here} on ${link}`);
      const under = await page.evaluate(() => document.querySelector(".bar")?.getBoundingClientRect().bottom ?? 0);
      const top = (await page.getByRole("heading", { name: title }).boundingBox())?.y ?? 0;
      expect(top >= under && top < 400, `${link} lands with its title at ${Math.round(top)} px, the bar ends at ${Math.round(under)}`);
      const shard = await page.evaluate(() => Math.round((document.querySelector(".bar [data-part~='tabs:indicator']")?.getBoundingClientRect().x ?? 0) - (document.querySelector(".bar [aria-current]")?.getBoundingClientRect().x ?? 0)));
      expect(shard >= 0 && shard <= 12, `the shard stands ${shard} px from ${link}`);
      await shot(page, `here-${link}`);
    }
  }),
);

for (const width of [390, 1440])
  jobs.push(() =>
    visit(
      "",
      async (page) => {
        await page.getByRole("button", { name: /Filtres/ }).click();
        await press(page, "Signes");
        await press(page, "Accents");
        await page.keyboard.press("Escape");
        const last = page.locator(".tiles label").last();
        await last.scrollIntoViewIfNeeded();
        await last.click();
        await page.waitForTimeout(700);
        const big = await page.locator(".big").evaluate((e) => ({ text: e.textContent, top: e.getBoundingClientRect().top, bottom: e.getBoundingClientRect().bottom }));
        expect(big.text === (await last.textContent()), `${width}: the big sign is ${big.text}`);
        expect(big.top >= 0 && big.bottom <= 900, `${width}: the chosen sign is off the screen, from ${Math.round(big.top)} to ${Math.round(big.bottom)}`);
        await shot(page, `chosen-${width}`);
      },
      { width },
    ),
  );

for (const [path, width] of [["", 390], ["", 1440], ["composer/", 1440]] as const)
  jobs.push(() =>
    visit(
      path,
      async (page) => {
        const height = await page.evaluate(() => document.documentElement.scrollHeight);
        for (let y = 0; y < height; y += 300) {
          await page.evaluate((to) => window.scrollTo({ top: to, behavior: "instant" }), y);
          const lights = await page.locator("[data-variant='filled']").evaluateAll((all) => all.filter((e) => e.getBoundingClientRect().bottom > 0 && e.getBoundingClientRect().top < innerHeight).length);
          expect(lights <= 1, `/${path} ${width}: ${lights} main actions on the screen at ${y} px`);
        }
      },
      { width, settle: 300 },
    ),
  );

jobs.push(() =>
  visit("", async (page) => {
    const slow = await page.evaluate(() => {
      const ms = (list: string) => list.split(",").map((t) => Number.parseFloat(t) * (t.includes("ms") ? 1 : 1000));
      return [...document.querySelectorAll(".page *")]
        .filter((e) => !e.closest(".mark") && Math.max(...ms(getComputedStyle(e).transitionDuration), ...document.getAnimations().filter((a) => a.timeline instanceof DocumentTimeline && (a.effect as KeyframeEffect).target === e).map((a) => Number(a.effect?.getComputedTiming().duration))) > 700)
        .map((e) => `${e.tagName}.${e.className}`);
    });
    for (const s of new Set(slow)) fault(`slower than 700 ms: ${s}`);
    for (const target of [".tiles label", ".rules label", ".weights label", ".actions a"]) {
      const one = page.locator(target).first();
      await one.scrollIntoViewIfNeeded();
      await one.hover();
      await page.mouse.down();
      await page.waitForTimeout(130);
      const scale = await one.evaluate((e) => getComputedStyle(e).scale);
      expect(Math.abs(Number(scale) - 0.97) < 0.004, `pressing ${target} for 130 ms shows ${scale}`);
      await page.mouse.move(2, 400);
      await page.mouse.up();
    }
  }),
);

jobs.push(() =>
  visit("", async (page) => {
    const gaps = await page.evaluate(() => {
      const box = (q: string, i = 0) => (document.querySelectorAll(q)[i] as Element).getBoundingClientRect();
      return [
        ["title to its content", box("#construction .build").top - box("#construction .head").bottom, "section to section", box("#alphabet .head").top - box("#construction .build").bottom],
        ["rule title to its text", box(".rules label span span").top - box(".rules strong").bottom, "rule to rule", box(".rules strong", 1).top - box(".rules label > span > span").bottom],
        ["search to filters", box(".filter").left - box(".lookup").right, "sign to signs", box(".glyphs > div", 1).left - box(".inspect").right],
      ] as const;
    });
    for (const [inner, a, outer, b] of gaps) expect(a < b, `${inner} is ${Math.round(a)} px, ${outer} is ${Math.round(b)} px`);
  }),
);

jobs.push(() =>
  visit("", async (page) => {
    const covered = await page.evaluate(async () => {
      const found: string[] = [];
      for (const e of document.querySelectorAll<HTMLElement>("main :is(a, button, textarea, input, [role='slider'])")) {
        if (!e.checkVisibility()) continue;
        e.focus();
        await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
        const box = (e.closest("label") ?? e).getBoundingClientRect();
        const bar = document.querySelector(".bar")?.getBoundingClientRect().bottom ?? 0;
        if (scrollY > 130 && box.bottom <= bar) found.push(e.textContent || e.tagName);
      }
      return found;
    });
    for (const c of covered) fault(`the bar covers the focused ${c}`);
    await page.locator(".tiles input").nth(3).focus();
    await page.keyboard.press("ArrowDown");
    const move = await page.evaluate(() => {
      const all = [...document.querySelectorAll(".tiles label")];
      const from = all[3]?.getBoundingClientRect();
      const to = document.activeElement?.closest("label")?.getBoundingClientRect();
      return { column: from?.x === to?.x, row: (to?.y ?? 0) > (from?.y ?? 0), chosen: document.querySelector(".tiles [data-state='checked']") === document.activeElement?.closest("label") };
    });
    expect(move.column && move.row && move.chosen, `arrow down in the signs: ${JSON.stringify(move)}`);
    await page.locator("body").click({ position: { x: 5, y: 300 } });
    await page.keyboard.press("/");
    expect(await page.getByRole("searchbox").evaluate((e) => e === document.activeElement), "/ does not reach the search");
  }),
);

jobs.push(() =>
  visit("", async (page) => {
    await page.evaluate(() => {
      const pad = { id: "check", index: 0, connected: true, mapping: "standard", axes: [0, 0, 0, 0], timestamp: 0, buttons: Array.from({ length: 17 }, () => ({ pressed: false, touched: false, value: 0 })) };
      Object.assign(window, { pad });
      navigator.getGamepads = () => [pad as unknown as Gamepad, null, null, null];
      window.dispatchEvent(Object.assign(new Event("gamepadconnected"), { gamepad: pad }));
    });
    const push = async (button: number) => {
      for (const pressed of [true, false]) {
        await page.evaluate(
          ([b, down]) => {
            const { pad } = window as unknown as { pad: { timestamp: number; buttons: object[] } };
            pad.buttons[b as number] = { pressed: down, touched: down, value: down ? 1 : 0 };
            pad.timestamp = performance.now();
          },
          [button, pressed] as const,
        );
        await page.waitForTimeout(90);
      }
    };
    const DOWN = 13;
    const A = 0;
    const path: string[] = [];
    const at = () => page.evaluate(() => (document.activeElement?.closest("label") ?? document.activeElement)?.textContent?.trim().slice(0, 14) || document.activeElement?.getAttribute("aria-label") || document.activeElement?.tagName || "");
    const arrived = () => page.evaluate(() => document.activeElement?.closest("footer") !== null);
    for (let i = 0; i < 40 && !(await arrived()); i++) {
      await push(DOWN);
      path.push(await at());
    }
    console.log("gamepad, down:", path.join(" > "));
    expect(await arrived(), `the gamepad stops at ${path.at(-1)} on its way down`);
    const ring = await page.evaluate(() => [document.activeElement, document.activeElement?.closest("label")].some((e) => e && getComputedStyle(e).outlineStyle === "solid"));
    expect(ring, "the gamepad's focus wears no ring");
    await page.locator(".actions a").nth(1).focus();
    await Promise.all([page.waitForURL("**/composer/"), push(A).catch(() => {})]);
  }),
);

jobs.push(() =>
  visit("", async (page) => {
    await page.addInitScript(() => addEventListener("pagereveal", (e) => Object.assign(window, { crossed: (e as unknown as { viewTransition: object | null }).viewTransition !== null })));
    const crossed = () => page.evaluate(() => (window as unknown as { crossed?: boolean }).crossed === true);
    for (let i = 0; i < 3; i++) {
      await page.locator(".actions a").nth(1).click();
      await page.waitForURL("**/composer/");
      await page.waitForTimeout(700);
      expect(await crossed(), "no transition towards the variant page");
      await page.locator(".bar").getByRole("link", { name: "Les polices" }).click();
      await page.waitForURL(site);
      await page.waitForTimeout(700);
      expect(await crossed(), "no transition back to the home page");
    }
  }),
);

jobs.push(() =>
  visit(
    "",
    async (page) => {
      const lost = await page.evaluate(() => [".rules > [data-mira]", "[data-part~='slider:range']", ".tiles label[data-state='checked']", "[data-part~='toggle-group:indicator']"].filter((q) => ["rgba(0, 0, 0, 0)", "rgb(255, 255, 255)"].includes(getComputedStyle(document.querySelector(q) as Element).backgroundColor)));
      for (const l of lost) fault(`${l} vanishes under a system palette`);
      await shot(page, "forced-colors", true);
    },
    { forcedColors: "active" },
  ),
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

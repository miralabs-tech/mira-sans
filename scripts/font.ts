/** Brings the font into font/, from a checkout of the main branch whose generator and finisher are built: bun run font [checkout] */
import { cp, mkdir, mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { fileOf, FONTS, italicOf, type LetterA, type Style, WEIGHTS, type Zero } from "../src/font";

const site = join(import.meta.dir, "..");
const main = resolve(Bun.argv[2] ?? join(site, "../mira-sans"));
const into = join(site, "font");
const program = (path: string) => join(main, process.platform === "win32" ? `${path}.exe` : path);
const mirasans = program("build/mirasans");
const check = program("build/check");
const finish = program("finisher/build/finish");

for (const file of [mirasans, check, finish])
  if (!(await Bun.file(file).exists())) throw new Error(`${file} is missing: build it as the README of ${main} says`);

async function run(command: string[], cwd: string): Promise<void> {
  const done = Bun.spawn(command, { cwd, stdout: "pipe", stderr: "pipe" });
  const [out, err, code] = await Promise.all([new Response(done.stdout).text(), new Response(done.stderr).text(), done.exited]);
  if (code !== 0) throw new Error(`${command.join(" ")} exits ${code}\n${out}${err}`);
}

const SHAPES: readonly (readonly [LetterA, Zero])[] = [["double", "open"], ["double", "slashed"], ["round", "open"], ["round", "slashed"]];
const FORMATS = ["woff2", "ttf"] as const;
type Sizes = Record<Style, Record<(typeof FORMATS)[number], number>>;

const sizesIn = async (nameOf: (style: Style) => string): Promise<Sizes> =>
  Object.fromEntries(await Promise.all(WEIGHTS.map(async ({ style }) => [style, Object.fromEntries(FORMATS.map((f) => [f, Bun.file(`${nameOf(style)}.${f}`).size]))]))) as Sizes;

/** The shapes of a choice in every weight. The finisher leaves the name table open, for the page to write the visitor's name. */
async function variant({ id, name, zero: own }: (typeof FONTS)[number], [a, zero]: (typeof SHAPES)[number], work: string): Promise<readonly [string, Sizes]> {
  const key = `${a}-${zero}`;
  const folder = join(work, `${id}-${key}`);
  const to = join(into, "variants", id, key);
  await Promise.all([mkdir(folder), mkdir(to, { recursive: true })]);
  const plain = a === "double" && zero === own;
  const family = plain ? name : `${name} ${a} ${zero}`;
  const width = id === "mono" ? ["--width", "fixed"] : [];
  await run([mirasans, "--finish", finish, ...width, ...(plain ? [] : ["--name", family, "--a", a, "--zero", zero])], folder);
  await Promise.all(WEIGHTS.map(({ style }) => run([finish, "--name-last", join(folder, "build", `${family.replaceAll(" ", "")}-${style}.ttf`), join(to, style)], folder)));
  return [key, await sizesIn((style) => join(to, style))];
}

const work = await mkdtemp(join(tmpdir(), "mira-sans-"));
try {
  await rm(into, { recursive: true, force: true });
  await mkdir(into);
  for (const { id } of FONTS) await cp(join(main, "fonts", id), join(into, "released"), { recursive: true });
  await cp(join(main, "OFL.txt"), join(into, "OFL.txt"));
  await Promise.all([run([check, "grid", join(work, "board.json")], work), run([check, "chars", join(work, "chars.txt")], work)]);
  const variants = Object.fromEntries(await Promise.all(FONTS.map(async (f) => [f.id, Object.fromEntries(await Promise.all(SHAPES.map((s) => variant(f, s, work))))])));
  const chars = (await Bun.file(join(work, "chars.txt")).text()).replace(/\r?\n$/, "");
  const board = await Bun.file(join(work, "board.json")).json();
  const sizesOf = async (named: (style: Style) => string) =>
    Object.fromEntries(await Promise.all(FONTS.map(async ({ id, file }) => [id, await sizesIn((style) => join(into, "released", fileOf(file, named(style))))])));
  const [released, italics] = await Promise.all([sizesOf((style) => style), sizesOf(italicOf)]);
  await Bun.write(join(into, "font.json"), JSON.stringify({ chars, released, italics, variants, board }));
  console.log(`${FONTS.length} families, ${SHAPES.length} choices of shapes, ${WEIGHTS.length} weights, ${[...chars].length} characters`);
} finally {
  await rm(work, { recursive: true, force: true });
}

import { afterAll, expect, test } from "bun:test";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { renameTtf, renameWoff2, slugOf } from "../src/font-name";
import { zip } from "../src/zip";

const site = join(import.meta.dir, "..");
const variants = join(site, ".generated/variants");
const made: string[] = [];
const temp = async () => {
  const dir = await mkdtemp(join(tmpdir(), "mira-sans-"));
  made.push(dir);
  return dir;
};
afterAll(() => Promise.all(made.map((dir) => rm(dir, { recursive: true }))));

const uv = async (...args: string[]) => {
  const run = Bun.spawn(["uv", "run", "--no-project", "python", ...args], { cwd: join(site, ".."), stdout: "pipe", stderr: "pipe" });
  const [out, err, code] = await Promise.all([new Response(run.stdout).text(), new Response(run.stderr).text(), run.exited]);
  return { out: out + err, code };
};

test("a PostScript name keeps plain letters and figures", () => {
  expect(slugOf("Été 2027, n° 1")).toBe("Ete2027n1");
  expect(slugOf("  ")).toBe("");
});

for (const key of ["double-open", "double-slashed", "round-open", "round-slashed"])
  for (const family of ["A", "Mira Sans Web", "Quai $& Été 22 signes"])
    test.concurrent(`fontTools reads ${key} named “${family}” and finds nothing else changed`, async () => {
      const dir = await temp();
      for (const style of ["Light", "Regular", "Medium", "SemiBold", "Bold"])
        for (const [ext, rename] of [["ttf", renameTtf], ["woff2", renameWoff2]] as const)
          await Bun.write(join(dir, `${style}.${ext}`), rename(await Bun.file(join(variants, key, `${style}.${ext}`)).bytes(), family));
      const { out, code } = await uv("site/tests/check_fonts.py", join(variants, key), dir, family);
      expect(out).toContain("10 files read back, 0 faults");
      expect(code).toBe(0);
    }, 60_000);

test("Python opens the archive and finds the same bytes", async () => {
  const file = join(await temp(), "a.zip");
  const data = await Bun.file(join(variants, "round-open/Bold.woff2")).bytes();
  await Bun.write(file, zip([{ name: "Été-Bold.woff2", data }, { name: "OFL.txt", data: new TextEncoder().encode("licence") }]));
  const { out, code } = await uv("-c", "import sys,zipfile;z=zipfile.ZipFile(sys.argv[1]);print(z.testzip(),[(ascii(i.filename),i.file_size) for i in z.infolist()])", file);
  expect(out).toContain("None");
  expect(out).toContain(`${data.length}`);
  expect(code).toBe(0);
});

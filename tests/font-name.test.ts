import { afterAll, expect, test } from "bun:test";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { brotliDecompressSync } from "node:zlib";
import { WEIGHTS } from "../src/font";
import { renameTtf, renameWoff2, slugOf } from "../src/font-name";
import { zip } from "../src/zip";

const variants = join(import.meta.dir, "../font/variants");

/** The parsers below share nothing with src/font-name.ts: a mistake there must not hide here. */
type Tables = Map<string, Buffer>;

const sum = (b: Buffer): number => {
  let total = 0;
  for (let i = 0; i < b.length; i += 4) total = (total + ((b[i] ?? 0) << 24) + ((b[i + 1] ?? 0) << 16) + ((b[i + 2] ?? 0) << 8) + (b[i + 3] ?? 0)) >>> 0;
  return total;
};

function readTtf(file: Uint8Array): Tables {
  const b = Buffer.from(file);
  const tables: Tables = new Map();
  for (let i = 0; i < b.readUInt16BE(4); i++) {
    const at = 12 + 16 * i;
    const tag = b.toString("latin1", at, at + 4);
    const start = b.readUInt32BE(at + 8);
    const table = Buffer.from(b.subarray(start, start + b.readUInt32BE(at + 12)));
    if (table.length !== b.readUInt32BE(at + 12) || start % 4) throw new Error(`${tag} is misplaced`);
    if (tag === "head") table.writeUInt32BE(0, 8);
    if (sum(table) !== b.readUInt32BE(at + 4)) throw new Error(`the checksum of ${tag} is wrong`);
    tables.set(tag, table);
  }
  if (sum(b) !== 0xb1b0afba) throw new Error("the checksum of the file is wrong");
  return tables;
}

const TAGS = "cmap head hhea hmtx maxp name OS/2 post cvt  fpgm glyf loca prep CFF  VORG EBDT EBLC gasp hdmx kern LTSH PCLT VDMX vhea vmtx BASE GDEF GPOS GSUB".match(/.{4} ?/g) as string[];

/** Tables as WOFF2 stores them: glyf, loca and hmtx stay transformed, which is enough to see that they did not move. */
function readWoff2(file: Uint8Array): Tables {
  const b = Buffer.from(file);
  if (b.toString("latin1", 0, 4) !== "wOF2" || b.readUInt32BE(8) !== b.length) throw new Error("not a WOFF2, or a wrong length");
  let at = 48;
  const long = () => {
    let n = 0;
    for (let byte = 128; byte > 127; ) {
      byte = b[at++] as number;
      n = n * 128 + (byte & 127);
    }
    return n;
  };
  const list: [tag: string, length: number][] = [];
  for (let i = 0; i < b.readUInt16BE(12); i++) {
    const flags = b[at++] as number;
    const known = (flags & 63) < 63;
    const tag = known ? (TAGS[flags & 63] as string).slice(0, 4) : b.toString("latin1", at, (at += 4));
    const length = long();
    const transformed = tag === "glyf" || tag === "loca" ? flags >> 6 !== 3 : flags >> 6 !== 0;
    list.push([tag, transformed ? long() : length]);
  }
  const data = brotliDecompressSync(b.subarray(at, at + b.readUInt32BE(20)));
  const tables: Tables = new Map();
  let start = 0;
  for (const [tag, length] of list) {
    tables.set(tag, data.subarray(start, start + length));
    start += length;
  }
  if (start !== data.length) throw new Error("bytes are left after the last table");
  return tables;
}

const WINDOWS = 3;

function names(table: Buffer): Map<number, string> {
  const found = new Map<number, string>();
  for (let at = 6; at < table.readUInt16BE(4); at += 12) {
    if (table.readUInt16BE(at) !== WINDOWS) continue;
    const start = table.readUInt16BE(4) + table.readUInt16BE(at + 10);
    found.set(table.readUInt16BE(at + 6), Buffer.from(table.subarray(start, start + table.readUInt16BE(at + 8))).swap16().toString("utf16le"));
  }
  return found;
}

const made: string[] = [];
afterAll(() => Promise.all(made.map((dir) => rm(dir, { recursive: true }))));

test("a PostScript name keeps plain letters and figures", () => {
  expect(slugOf("Été 2027, n° 1")).toBe("Ete2027n1");
  expect(slugOf("  ")).toBe("");
});

for (const key of ["sans", "mono"].flatMap((family) => ["double-open", "double-slashed", "round-open", "round-slashed"].map((shape) => `${family}/${shape}`)))
  for (const [ext, rename, read] of [["ttf", renameTtf, readTtf], ["woff2", renameWoff2, readWoff2]] as const)
    test.concurrent(`the ${ext} of ${key} takes a name, and nothing else moves`, async () => {
      for (const { style } of WEIGHTS) {
        const built = await Bun.file(join(variants, key, `${style}.${ext}`)).bytes();
        const before = read(built);
        for (const family of ["A", "Mira Sans Web", "Quai $& Été 22 signes"]) {
          const after = read(rename(built, family));
          expect([...after.keys()]).toEqual([...before.keys()]);
          for (const [tag, table] of before) if (tag !== "name") expect(after.get(tag)?.equals(table), `${style} ${family} ${tag}`).toBe(true);
          const plain = style === "Regular" || style === "Bold";
          const old = names(before.get("name") as Buffer);
          const now = names(after.get("name") as Buffer);
          expect(now.get(1)).toBe(plain ? family : `${family} ${style}`);
          expect(now.get(3)).toBe(`0.200;${family} ${style}`);
          expect(now.get(4)).toBe(`${family} ${style}`);
          expect(now.get(6)).toBe(`${slugOf(family)}-${style}`);
          expect(now.get(16)).toBe(family);
          for (const id of [0, 2, 5, 13, 14, 17, 256]) expect(now.get(id)).toBe(old.get(id) as string);
        }
      }
    });

test("the readers of this file refuse a broken font", async () => {
  const ttf = await Bun.file(join(variants, "sans/round-open/Bold.ttf")).bytes();
  const woff2 = await Bun.file(join(variants, "sans/round-open/Bold.woff2")).bytes();
  ttf[5000] = (ttf[5000] as number) ^ 1;
  expect(() => readTtf(ttf)).toThrow("checksum");
  expect(() => readWoff2(woff2.subarray(0, woff2.length - 9))).toThrow();
});

test("another program opens the archive and finds the same bytes", async () => {
  const dir = await mkdtemp(join(tmpdir(), "mira-sans-"));
  made.push(dir);
  const data = await Bun.file(join(variants, "sans/round-open/Bold.woff2")).bytes();
  await Bun.write(join(dir, "a.zip"), zip([{ name: "Ete-Bold.woff2", data }, { name: "OFL.txt", data: new TextEncoder().encode("licence") }]));
  const open = process.platform === "win32" ? ["C:/Windows/System32/tar.exe", "-xf", "a.zip"] : ["unzip", "-q", "a.zip"];
  expect(Bun.spawnSync(open, { cwd: dir }).exitCode).toBe(0);
  expect(Buffer.from(await Bun.file(join(dir, "Ete-Bold.woff2")).bytes()).equals(Buffer.from(data))).toBe(true);
  expect(await Bun.file(join(dir, "OFL.txt")).text()).toBe("licence");
});

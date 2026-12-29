/** Writes a visitor's name in a font file. Only the name table changes: shapes, spacing and kerning are the ones the generator built. */

const ID = { family: 1, unique: 3, full: 4, postscript: 6, typographicFamily: 16, typographicStyle: 17 } as const;
const CARRIES_FAMILY: readonly number[] = [ID.family, ID.unique, ID.full, ID.typographicFamily];
const WINDOWS = 3;

const view = (b: Uint8Array) => new DataView(b.buffer, b.byteOffset, b.byteLength);
const padded = (n: number) => (n + 3) & ~3;
const utf16 = new TextDecoder("utf-16be");

/** "Été 2027" becomes "Ete2027": a PostScript name holds plain letters and figures only. */
export const slugOf = (name: string): string => name.normalize("NFD").replace(/[^A-Za-z0-9]/g, "");

function renameTable(table: Uint8Array, family: string): Uint8Array<ArrayBuffer> {
  const v = view(table);
  const storage = v.getUint16(4);
  const records = Array.from({ length: v.getUint16(2) }, (_, i) => {
    const at = 6 + i * 12;
    const start = storage + v.getUint16(at + 10);
    return {
      platform: v.getUint16(at),
      encoding: v.getUint16(at + 2),
      language: v.getUint16(at + 4),
      id: v.getUint16(at + 6),
      text: utf16.decode(table.subarray(start, start + v.getUint16(at + 8))),
    };
  }).filter((r) => r.platform === WINDOWS);
  const read = (id: number) => {
    const found = records.find((r) => r.id === id);
    if (!found) throw new Error(`name table without record ${id}`);
    return found.text;
  };
  const before = read(ID.typographicFamily);
  const postscript = `${slugOf(family)}-${read(ID.typographicStyle)}`;
  const texts = records.map((r) =>
    r.id === ID.postscript ? postscript : CARRIES_FAMILY.includes(r.id) ? r.text.replace(before, () => family) : r.text,
  );

  const head = 6 + records.length * 12;
  const out = new Uint8Array(head + texts.reduce((n, t) => n + t.length * 2, 0));
  const w = view(out);
  w.setUint16(2, records.length);
  w.setUint16(4, head);
  let offset = 0;
  records.forEach((r, i) => {
    const text = texts[i] as string;
    [r.platform, r.encoding, r.language, r.id, text.length * 2, offset].forEach((n, k) => w.setUint16(6 + i * 12 + k * 2, n));
    for (let c = 0; c < text.length; c++) w.setUint16(head + offset + c * 2, text.charCodeAt(c));
    offset += text.length * 2;
  });
  return out;
}

function checksum(b: Uint8Array): number {
  const whole = new Uint8Array(padded(b.length));
  whole.set(b);
  const v = view(whole);
  let sum = 0;
  for (let i = 0; i < whole.length; i += 4) sum = (sum + v.getUint32(i)) >>> 0;
  return sum;
}

export function renameTtf(file: Uint8Array, family: string): Uint8Array<ArrayBuffer> {
  const v = view(file);
  const count = v.getUint16(4);
  const tables = Array.from({ length: count }, (_, i) => {
    const at = 12 + i * 16;
    const tag = String.fromCharCode(...file.subarray(at, at + 4));
    const start = v.getUint32(at + 8);
    const data = file.slice(start, start + v.getUint32(at + 12));
    return { tag, at, data: tag === "name" ? renameTable(data, family) : data };
  });
  const head = 12 + count * 16;
  const out = new Uint8Array(head + tables.reduce((n, t) => n + padded(t.data.length), 0));
  const w = view(out);
  out.set(file.subarray(0, head));
  let offset = head;
  let adjustment = 0;
  for (const { tag, at, data } of tables) {
    if (tag === "head") {
      view(data).setUint32(8, 0);
      adjustment = offset + 8;
    }
    w.setUint32(at + 4, checksum(data));
    w.setUint32(at + 8, offset);
    w.setUint32(at + 12, data.length);
    out.set(data, offset);
    offset += padded(data.length);
  }
  w.setUint32(adjustment, (0xb1b0afba - checksum(out)) >>> 0);
  return out;
}

const HEADER = 48;
const NAME_TAG = 5;
const ANY_TAG = 63;
const GLYF_AND_LOCA: readonly number[] = [10, 11];

function base128(n: number): number[] {
  const bytes = [n & 127];
  for (let rest = n >>> 7; rest > 0; rest >>>= 7) bytes.unshift((rest & 127) | 128);
  return bytes;
}

/**
 * site/prepare.py puts the name table last and uncompressed: three bytes of Brotli header, the table, then the byte that
 * ends the stream. Everything before it stays compressed as built.
 */
export function renameWoff2(file: Uint8Array, family: string): Uint8Array<ArrayBuffer> {
  const v = view(file);
  let at = HEADER;
  const readBase128 = () => {
    let n = 0;
    for (;;) {
      const byte = file[at++] as number;
      n = n * 128 + (byte & 127);
      if (byte < 128) return n;
    }
  };
  let last = { tag: -1, lengthAt: 0, length: 0 };
  for (let i = v.getUint16(12); i > 0; i--) {
    const flags = file[at++] as number;
    const tag = flags & 63;
    if (tag === ANY_TAG) at += 4;
    const lengthAt = at;
    last = { tag, lengthAt, length: readBase128() };
    const transformed = GLYF_AND_LOCA.includes(tag) ? flags >> 6 !== 3 : flags >> 6 !== 0;
    if (transformed) readBase128();
  }
  if (last.tag !== NAME_TAG) throw new Error("WOFF2 whose name table is not the last one: run site/prepare.py");
  const tail = at + v.getUint32(20) - 1 - last.length;
  const name = renameTable(file.subarray(tail, tail + last.length), family);
  const block = ((name.length - 1) << 3) | (1 << 19);
  const parts = [
    file.subarray(0, last.lengthAt),
    Uint8Array.from(base128(name.length)),
    file.subarray(at, tail - 3),
    Uint8Array.of(block & 255, (block >> 8) & 255, block >> 16),
    name,
    Uint8Array.of(3),
  ];
  const size = parts.reduce((n, p) => n + p.length, 0);
  const out = new Uint8Array(padded(size));
  let offset = 0;
  for (const p of parts) {
    out.set(p, offset);
    offset += p.length;
  }
  const w = view(out);
  w.setUint32(8, out.length);
  w.setUint32(16, v.getUint32(16) + padded(name.length) - padded(last.length));
  w.setUint32(20, v.getUint32(20) + name.length - last.length);
  return out;
}

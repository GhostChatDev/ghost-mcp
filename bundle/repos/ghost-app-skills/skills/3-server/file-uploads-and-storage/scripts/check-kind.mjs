// Says what a file really is, from its bytes. The name and the type the browser sends are only claims. Node 22, no packages.
//   node scripts/check-kind.mjs photo.jpg paper.pdf           one line each, exits with 1 if one is not fit
//   node scripts/check-kind.mjs --allow png,jpeg,webp --max-mb 10 FILE...
//   node scripts/check-kind.mjs demo OUT                      makes true and lying files in OUT and checks that each is judged rightly
// In your server: import { look, judge } from "./check-kind.mjs"; judge(look(first256KB), { name, size, allow, maxBytes })
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";

/** kind: [type for the header, endings that go with it] */
export const KINDS = {
  png: ["image/png", "png"], jpeg: ["image/jpeg", "jpg jpeg jfif"], gif: ["image/gif", "gif"], webp: ["image/webp", "webp"],
  avif: ["image/avif", "avif"], heic: ["image/heic", "heic heif"], pdf: ["application/pdf", "pdf"],
  mp4: ["video/mp4", "mp4 m4v m4a"], mov: ["video/quicktime", "mov"], webm: ["video/webm", "webm mkv"],
  mp3: ["audio/mpeg", "mp3"], wav: ["audio/wav", "wav"], ogg: ["audio/ogg", "ogg oga opus"],
  zip: ["application/zip", "zip docx xlsx pptx odt epub"], gzip: ["application/gzip", "gz tgz"],
  svg: ["image/svg+xml", "svg"], html: ["text/html", "html htm"], program: ["application/octet-stream", "exe dll"], script: ["text/plain", "sh"],
};
const DANGER = new Set(["svg", "html", "program", "script"]); // can run something on the reader's side

/** Looks at the first bytes (256 KB are enough) and gives { kind, type, width, height }. kind is null if it is not known. */
export function look(b) {
  const at = (from, text) => b.length >= from + text.length && b.toString("latin1", from, from + text.length) === text;
  const is = (kind, width, height) => ({ kind, type: KINDS[kind][0], width, height });
  if (at(0, "\x89PNG\r\n\x1a\n") && at(12, "IHDR") && b.length >= 24) return is("png", b.readUInt32BE(16), b.readUInt32BE(20));
  if (at(0, "\xff\xd8\xff")) { const s = jpegSize(b); return is("jpeg", s?.[0], s?.[1]); }
  if ((at(0, "GIF87a") || at(0, "GIF89a")) && b.length >= 10) return is("gif", b.readUInt16LE(6), b.readUInt16LE(8));
  if (at(0, "RIFF") && at(8, "WEBP")) { const s = webpSize(b, at); return is("webp", s?.[0], s?.[1]); }
  if (at(0, "RIFF") && at(8, "WAVE")) return is("wav");
  if (at(4, "ftyp")) {
    const brand = b.toString("latin1", 8, 12);
    if (/^avi[fs]$/.test(brand)) return is("avif"); if (/^(hei[cxms]|hev[cx]|mif1|msf1)$/.test(brand)) return is("heic");
    if (brand === "qt  ") return is("mov"); if (/^(isom|iso\d|mp4\d|M4[AVB] |avc1|dash|MSNV|3gp\d)$/.test(brand)) return is("mp4");
    return { kind: null, type: null };
  }
  if (at(0, "%PDF-")) return is("pdf");
  if (at(0, "\x1aE\xdf\xa3")) return is("webm");
  if (at(0, "ID3") || (b[0] === 0xff && (b[1] & 0xe6) === 0xe2)) return is("mp3");
  if (at(0, "OggS")) return is("ogg"); if (at(0, "PK\x03\x04")) return is("zip"); if (at(0, "\x1f\x8b\x08")) return is("gzip");
  if (at(0, "MZ") || at(0, "\x7fELF") || at(0, "\xcf\xfa\xed\xfe") || at(0, "\xca\xfe\xba\xbe")) return is("program");
  if (at(0, "#!")) return is("script");
  const wide = at(0, "\xff\xfe") ? "utf16le" : "utf8"; // text can hide behind blanks, a byte mark and comments
  const text = b.toString(wide, 0, 8192).replace(/^\uFEFF/, "").replace(/^(\s+|<!--[\s\S]*?-->|<\?[\s\S]*?\?>|<!doctype svg[^>[]*(\[[\s\S]*?\]\s*)?>)+/i, "");
  if (/^<([a-z][\w.-]*:)?svg[\s>/]/i.test(text)) return is("svg");
  if (/^<(!doctype|html|head|body|script|iframe|img|div|p|a|style|table|title|meta|link|h1|form|object|embed)\b/i.test(text)) return is("html");
  return { kind: null, type: null };
}
function jpegSize(b) { // walks from mark to mark until the one that holds the size
  for (let i = 2; i + 9 < b.length; ) {
    if (b[i] !== 0xff) return null; const mark = b[i + 1];
    if (mark === 0xff) { i++; continue; }
    if (mark >= 0xc0 && mark <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(mark)) return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)];
    if (mark === 0xda || mark === 0xd9) return null;
    i += 2 + b.readUInt16BE(i + 2);
  }
  return null;
}
function webpSize(b, at) {
  if (b.length < 30) return null;
  if (at(12, "VP8X")) return [1 + b.readUIntLE(24, 3), 1 + b.readUIntLE(27, 3)];
  if (at(12, "VP8 ")) return [b.readUInt16LE(26) & 0x3fff, b.readUInt16LE(28) & 0x3fff];
  if (at(12, "VP8L")) { const n = b.readUInt32LE(21); return [1 + (n & 0x3fff), 1 + ((n >> 14) & 0x3fff)]; }
  return null;
}
/** Gives { ok, why }: why is a sentence for the person who sends the file. */
export function judge(found, { name = "", size, allow = ["png", "jpeg", "webp"], maxBytes = 10_000_000, maxPixels = 40_000_000 }) {
  const no = (code, why) => ({ ok: false, code, why });
  if (!size) return no("empty", "This file is empty.");
  if (size > maxBytes) return no("too_big", `This file is too big. At most ${Math.floor(maxBytes / 1e6)} MB.`);
  if (!found.kind) return no("unknown", `We cannot tell what this file is. Send ${allow.join(", ")}.`);
  if (!allow.includes(found.kind)) return no("not_allowed", `This is a ${found.kind} file. Send ${allow.join(", ")}.`);
  if (found.type.startsWith("image/") && !["avif", "heic", "svg"].includes(found.kind)) {
    if (!found.width || !found.height) return no("broken", "This picture is broken. Save it again and send that.");
    if (found.width * found.height > maxPixels) return no("too_many_pixels", `This picture has ${found.width} x ${found.height} points, that is too many.`);
  }
  const ending = path.extname(name).slice(1).toLowerCase();
  if (ending && !KINDS[found.kind][1].split(" ").includes(ending)) return { ok: true, note: `named .${ending}, but it is ${found.kind}` }; // phones do this: go on with the real kind
  return { ok: true };
}
function readHead(file) {
  const fd = fs.openSync(file, "r");
  try { const b = Buffer.alloc(256 * 1024); const n = fs.readSync(fd, b, 0, b.length, 0); return { head: b.subarray(0, n), size: fs.fstatSync(fd).size }; } finally { fs.closeSync(fd); }
}
/** A small true PNG, or one that only says it is huge. */
export function makePng(width, height, say = [width, height]) {
  const part = (name, data) => { const body = Buffer.concat([Buffer.from(name), data]), out = Buffer.alloc(8); out.writeUInt32BE(data.length); out.writeUInt32BE(zlib.crc32(body), 4); return Buffer.concat([out.subarray(0, 4), body, out.subarray(4)]); };
  const head = Buffer.alloc(13); head.writeUInt32BE(say[0], 0); head.writeUInt32BE(say[1], 4); head[8] = 8; head[9] = 2;
  const rows = Buffer.concat(Array.from({ length: height }, (_, y) => Buffer.concat([Buffer.from([0]), Buffer.from(Array.from({ length: width }, (_, x) => [40 + x * 3, 120, 60 + y * 3].map((v) => v & 255)).flat())])));
  return Buffer.concat([Buffer.from("\x89PNG\r\n\x1a\n", "latin1"), part("IHDR", head), part("IDAT", zlib.deflateSync(rows)), part("IEND", Buffer.alloc(0))]);
}
function demo(folder) {
  fs.mkdirSync(folder, { recursive: true }); const l1 = (t) => Buffer.from(t, "latin1"), bad = [];
  const jpeg = Buffer.concat([l1("\xff\xd8\xff\xe0\x00\x10JFIF\0\x01\x01\0\0\x01\0\x01\0\0\xff\xc0\x00\x11\x08\x00\x30\x00\x40\x03"), Buffer.alloc(20)]);
  const webp = Buffer.concat([l1("RIFF\x20\0\0\0WEBPVP8X\x0a\0\0\0\0\0\0\0\x3f\0\0\x2f\0\0"), Buffer.alloc(8)]);
  for (const [name, bytes, want, size] of [
    ["true.png", makePng(64, 48), "ok", "64x48"], ["true.jpg", jpeg, "ok", "64x48"], ["true.webp", webp, "ok", "64x48"],
    ["phone.jpg", makePng(8, 8), "ok", "8x8"], ["page.png", l1("\n<!-- hi --><html><script>alert(1)</script>"), "not_allowed"],
    ["drawing.png", l1('<?xml version="1.0"?>\n<!DOCTYPE svg PUBLIC "x" "y">\n<svg onload="alert(1)"/>'), "not_allowed"], ["wide.svg", Buffer.concat([l1("\xff\xfe"), Buffer.from("<svg/>", "utf16le")]), "not_allowed"],
    ["tool.jpg", l1("MZ\x90\0"), "not_allowed"], ["paper.pdf", l1("%PDF-1.7\n"), "not_allowed"], ["nothing.png", Buffer.alloc(0), "empty"],
    ["notes.png", l1("only some words"), "unknown"], ["bomb.png", makePng(8, 8, [60000, 60000]), "too_many_pixels"], ["half.jpg", l1("\xff\xd8\xff\xe0"), "broken"],
  ]) {
    const file = path.join(folder, name); fs.writeFileSync(file, bytes);
    const { head, size: n } = readHead(file), found = look(head), got = judge(found, { name, size: n });
    const right = (got.ok ? "ok" : got.code) === want && (!size || `${found.width}x${found.height}` === size); if (!right) bad.push(name);
    console.log(`${right ? "ok " : "BAD"} ${name.padEnd(12)} ${String(found.kind).padEnd(8)} ${got.ok ? got.note ?? "taken" : got.why}`);
  }
  console.log(bad.length ? `WRONG: ${bad.join(", ")}` : `OK: 13 files judged rightly, they are in ${folder}`); process.exitCode = bad.length ? 1 : 0;
}
if (process.argv[1] && import.meta.filename === fs.realpathSync(process.argv[1])) {
  const args = process.argv.slice(2), take = (flag) => { const i = args.indexOf(flag); return i < 0 ? undefined : args.splice(i, 2)[1]; };
  if (args[0] === "demo" && args[1]) demo(args[1]);
  else {
    const allow = take("--allow")?.split(",").map((k) => (k === "jpg" ? "jpeg" : k)) ?? Object.keys(KINDS).filter((k) => !DANGER.has(k)), maxBytes = Number(take("--max-mb") ?? 10) * 1e6;
    const strange = allow.filter((k) => !KINDS[k]);
    if (strange.length || !(maxBytes > 0)) { console.error(strange.length ? `--allow: ${strange.join(", ")} is not known. Known: ${Object.keys(KINDS).join(", ")}` : "--max-mb needs a number above 0"); process.exit(2); }
    if (!args.length) { console.error("node check-kind.mjs [--allow png,jpeg] [--max-mb 10] FILE... | demo OUT"); process.exitCode = 2; }
    for (const file of args) {
      if (!fs.statSync(file, { throwIfNoEntry: false })?.isFile()) { console.log(`NO  ${file}: there is no such file`); process.exitCode = 1; continue; }
      const { head, size } = readHead(file), found = look(head), got = judge(found, { name: file, size, allow, maxBytes });
      console.log(`${got.ok ? "ok " : "NO "} ${file}: ${found.kind ?? "unknown"}${found.width ? ` ${found.width}x${found.height}` : ""}, ${size} bytes. ${got.note ?? got.why ?? ""}`); if (!got.ok) process.exitCode = 1;
    }
  }
}

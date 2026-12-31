// Facts about a .glb, read from the file itself: the official Khronos validator plus its size from the file's own bounds.
import fs from "node:fs";
import { createRequire } from "node:module";

const validator = createRequire(import.meta.url)("gltf-validator");

export function readGlb(buf) {
  if (buf.length < 20 || buf.readUInt32LE(0) !== 0x46546c67) throw new Error("This is not a .glb file.");
  const size = buf.readUInt32LE(12);
  if (buf.readUInt32LE(16) !== 0x4e4f534a || 20 + size > buf.length) throw new Error("The .glb has no readable JSON part.");
  return JSON.parse(buf.subarray(20, 20 + size).toString("utf8"));
}

const mul = (a, b) => Array.from({ length: 16 }, (_, i) => [0, 1, 2, 3].reduce((n, k) => n + a[k * 4 + (i % 4)] * b[Math.floor(i / 4) * 4 + k], 0));
function local(node) {
  if (node.matrix) return node.matrix;
  const [x, y, z, w] = node.rotation || [0, 0, 0, 1], [sx, sy, sz] = node.scale || [1, 1, 1], [tx, ty, tz] = node.translation || [0, 0, 0];
  return [(1 - 2 * (y * y + z * z)) * sx, 2 * (x * y + z * w) * sx, 2 * (x * z - y * w) * sx, 0,
    2 * (x * y - z * w) * sy, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z + x * w) * sy, 0,
    2 * (x * z + y * w) * sz, 2 * (y * z - x * w) * sz, (1 - 2 * (x * x + y * y)) * sz, 0, tx, ty, tz, 1];
}

// width (x), height (y), depth (z) in metres, over every mesh as placed in the scene
export function bounds(gltf) {
  const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
  const visit = (i, parent, seen) => {
    if (seen.has(i)) return;
    seen.add(i);
    const node = gltf.nodes[i], m = mul(parent, local(node));
    for (const p of gltf.meshes?.[node.mesh]?.primitives || []) {
      const acc = gltf.accessors?.[p.attributes?.POSITION];
      if (!acc?.min) continue;
      for (let c = 0; c < 8; c++) {
        const v = [0, 1, 2].map((k) => (c & (1 << k) ? acc.max[k] : acc.min[k]));
        for (let k = 0; k < 3; k++) {
          const w = m[k] * v[0] + m[4 + k] * v[1] + m[8 + k] * v[2] + m[12 + k];
          lo[k] = Math.min(lo[k], w); hi[k] = Math.max(hi[k], w);
        }
      }
    }
    for (const child of node.children || []) visit(child, m, seen);
  };
  const one = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  const seen = new Set();
  for (const i of gltf.scenes?.[gltf.scene || 0]?.nodes || []) visit(i, one, seen);
  if (lo[0] === Infinity) return null;
  return { size: hi.map((h, k) => +(h - lo[k]).toFixed(4)), floor: +lo[1].toFixed(4) };
}

export async function checkGlb(file, want = {}) {
  const buf = fs.readFileSync(file);
  const gltf = readGlb(buf);
  const report = await validator.validateBytes(new Uint8Array(buf), { maxIssues: 20 });
  const info = report.info, box = bounds(gltf);
  const rows = [];
  const add = (ok, name, detail) => rows.push({ ok, line: `${ok ? "PASSED" : "FAILED"} ${name}: ${detail}` });
  add(report.issues.numErrors === 0, "glTF validator", `${report.issues.numErrors} errors, ${report.issues.numWarnings} warnings` +
    report.issues.messages.filter((m) => m.severity === 0).slice(0, 3).map((m) => `; ${m.code}`).join(""));
  add(info.totalTriangleCount > 0, "has a mesh", `${info.totalTriangleCount} triangles, ${info.materialCount} materials, ${info.animationCount} animations`);
  const kb = +(buf.length / 1024).toFixed(1);
  if (want.max_tris != null) add(info.totalTriangleCount <= want.max_tris, "triangle budget", `${info.totalTriangleCount} of ${want.max_tris}`);
  if (want.max_materials != null) add(info.materialCount <= want.max_materials, "material budget", `${info.materialCount} of ${want.max_materials}`);
  if (want.max_kb != null) add(kb <= want.max_kb, "file size budget", `${kb} KB of ${want.max_kb}`);
  if (want.height_m != null) add(box && Math.abs(box.size[1] - want.height_m) <= want.height_m * 0.02, "height", `${box?.size[1]} m, wanted ${want.height_m} m`);
  const head = `${kb} KB; size ${box ? box.size.join(" x ") : "?"} m (width x height x depth); lowest point ${box?.floor ?? "?"} m`;
  return { ok: rows.every((r) => r.ok), text: [head, ...rows.map((r) => r.line), "UNVERIFIED looks: nobody has looked at it."].join("\n") };
}

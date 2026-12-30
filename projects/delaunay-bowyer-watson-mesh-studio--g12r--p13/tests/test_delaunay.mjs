import assert from "node:assert/strict";
import { triangulate, verifyDelaunayInvariant, renderMeshSVG } from "../src/delaunay.js";

const pts = [];
let seed = 42;
const rand = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
for (let i = 0; i < 30; i++) pts.push({ x: 20 + rand() * 460, y: 20 + rand() * 460 });

const tris = triangulate(pts);
assert.ok(tris.length >= 30);
assert.equal(verifyDelaunayInvariant(pts, tris), true, "All triangles must satisfy empty-circumcircle invariant");
assert.ok(renderMeshSVG(pts, tris).includes("<polygon"));
assert.throws(() => triangulate([{ x: 0, y: 0 }, { x: 1, y: 1 }]), RangeError);
console.log("P13 delaunay tests passed.");

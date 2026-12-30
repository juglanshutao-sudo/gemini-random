import assert from "node:assert/strict";
import { bowyerWatson, verifyDelaunayInvariant } from "../src/delaunay.js";

// Small-scale 1e-5 coordinates (previously broke absolute 1e-10 tolerance)
const tiny = [
  { x: 0, y: 0 },
  { x: 1e-5, y: 0 },
  { x: 0.5e-5, y: 1e-5 },
  { x: 0.5e-5, y: 0.3e-5 },
];
const tinyRes = bowyerWatson(tiny);
assert.equal(tinyRes.tris.length, 3, "Small-scale interior point must yield 3 triangles");
assert.equal(verifyDelaunayInvariant(tiny, tinyRes.tris), true);

// Duplicate point handling
const dupRes = bowyerWatson([
  { x: 0, y: 0 }, { x: 100, y: 0 }, { x: 50, y: 100 }, { x: 50, y: 50 }, { x: 50, y: 50 },
]);
assert.equal(dupRes.duplicatesRemoved, 1);
assert.equal(dupRes.tris.length, 3);
console.log("P13 V2 tests passed.");

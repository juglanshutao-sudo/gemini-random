import assert from "node:assert/strict";
import { centralPolygonRadius, generateTessellation, renderTessellationSVG, reflectAcrossGeodesic } from "../src/poincare.js";

const r73 = centralPolygonRadius(7, 3);
assert.ok(r73 > 0 && r73 < 1);
const tiles = generateTessellation(7, 3, 2);
assert.ok(tiles.length > 8);
for (const t of tiles) {
  for (const v of t.verts) {
    assert.ok(v.re * v.re + v.im * v.im < 1.0, "All vertices must remain strictly inside unit disk");
  }
}

// Reflection is an involution
const p1 = tiles[0].verts[0], p2 = tiles[0].verts[1], z = { re: 0.1, im: -0.2 };
const z2 = reflectAcrossGeodesic(reflectAcrossGeodesic(z, p1, p2), p1, p2);
assert.ok(Math.hypot(z2.re - z.re, z2.im - z.im) < 1e-9);

// True geodesic circular arcs emitted in SVG
const svg = renderTessellationSVG(tiles, 400);
assert.ok(svg.includes("<path d=\"M ") && svg.includes(" A "), "SVG must render hyperbolic geodesic circular arcs");

// Validation guards
assert.throws(() => centralPolygonRadius(4, 4), RangeError);
assert.throws(() => centralPolygonRadius(2, 7), RangeError);
assert.throws(() => generateTessellation(7, 3, -1), RangeError);

console.log("P12 poincare V2 tests passed.");

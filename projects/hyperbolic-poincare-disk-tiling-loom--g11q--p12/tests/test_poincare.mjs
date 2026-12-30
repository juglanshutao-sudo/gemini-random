import assert from "node:assert/strict";
import { centralPolygonRadius, generateTessellation, renderTessellationSVG, cAbs2 } from "../src/poincare.js";

// Non-hyperbolic {4,4} must throw
assert.throws(() => centralPolygonRadius(4, 4), RangeError);

const tiles = generateTessellation(7, 3, 2);
assert.ok(tiles.length > 15);
for (const t of tiles) {
  for (const v of t.verts) {
    assert.ok(cAbs2(v) < 1.0, "All Poincare disk vertices must stay strictly inside unit disk");
  }
}
const svg = renderTessellationSVG(tiles, 400);
assert.ok(svg.startsWith("<svg") && svg.includes("<polygon"));
console.log("P12 hyperbolic tessellation tests passed, tiles:", tiles.length);

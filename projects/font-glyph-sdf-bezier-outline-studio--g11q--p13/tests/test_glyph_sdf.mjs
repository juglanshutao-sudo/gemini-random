import assert from "node:assert/strict";
import { computeGlyphSDF, evalCubicBezier, evalQuadBezier } from "../src/glyph_sdf.js";

// Quadratic & cubic closed contour SDF
const quadDiamond = [[
  { type: "quad", p0: { x: 0.5, y: 0.2 }, p1: { x: 0.8, y: 0.2 }, p2: { x: 0.8, y: 0.5 } },
  { type: "quad", p0: { x: 0.8, y: 0.5 }, p1: { x: 0.8, y: 0.8 }, p2: { x: 0.5, y: 0.8 } },
  { type: "quad", p0: { x: 0.5, y: 0.8 }, p1: { x: 0.2, y: 0.8 }, p2: { x: 0.2, y: 0.5 } },
  { type: "quad", p0: { x: 0.2, y: 0.5 }, p1: { x: 0.2, y: 0.2 }, p2: { x: 0.5, y: 0.2 } },
]];
const fQuad = computeGlyphSDF(quadDiamond, 32, 32);
assert.ok(fQuad[16 * 32 + 16] < 0, "Center of closed quad shape must be negative (inside)");
assert.ok(fQuad[0] > 0, "Corner outside quad shape must be positive");

const cubicBlob = [[
  { type: "cubic", p0: { x: 0.5, y: 0.2 }, p1: { x: 0.75, y: 0.2 }, p2: { x: 0.8, y: 0.35 }, p3: { x: 0.8, y: 0.5 } },
  { type: "cubic", p0: { x: 0.8, y: 0.5 }, p1: { x: 0.8, y: 0.75 }, p2: { x: 0.65, y: 0.8 }, p3: { x: 0.5, y: 0.8 } },
  { type: "cubic", p0: { x: 0.5, y: 0.8 }, p1: { x: 0.25, y: 0.8 }, p2: { x: 0.2, y: 0.65 }, p3: { x: 0.2, y: 0.5 } },
  { type: "cubic", p0: { x: 0.2, y: 0.5 }, p1: { x: 0.2, y: 0.25 }, p2: { x: 0.35, y: 0.2 }, p3: { x: 0.5, y: 0.2 } },
]];
const fCubic = computeGlyphSDF(cubicBlob, 32, 32);
assert.ok(fCubic[16 * 32 + 16] < 0 && fCubic[0] > 0);
assert.ok(Math.abs(evalCubicBezier({x:0,y:0},{x:0,y:1},{x:1,y:1},{x:1,y:0}, 0.5).x - 0.5) < 1e-9);
assert.ok(Math.abs(evalQuadBezier({x:0,y:0},{x:0.5,y:1},{x:1,y:0}, 0.5).y - 0.5) < 1e-9);

// Empty contour guards
assert.throws(() => computeGlyphSDF([], 16, 16), RangeError);
assert.throws(() => computeGlyphSDF([[{ type: "line", p0: { x: 0, y: 0 } }]], 16, 16), RangeError);

console.log("P13 glyph SDF V2 tests passed.");

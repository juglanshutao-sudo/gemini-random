import assert from "node:assert/strict";
import { computeGlyphSDF } from "../src/glyph_sdf.js";

// Hollow square ring ("O"): outer [0.2, 0.8]^2, inner hole [0.35, 0.65]^2
const ring = [
  [
    { type: "line", p0: {x:0.2,y:0.2}, p1: {x:0.8,y:0.2} },
    { type: "line", p0: {x:0.8,y:0.2}, p1: {x:0.8,y:0.8} },
    { type: "line", p0: {x:0.8,y:0.8}, p1: {x:0.2,y:0.8} },
    { type: "line", p0: {x:0.2,y:0.8}, p1: {x:0.2,y:0.2} },
  ],
  [
    { type: "line", p0: {x:0.35,y:0.35}, p1: {x:0.65,y:0.35} },
    { type: "line", p0: {x:0.65,y:0.35}, p1: {x:0.65,y:0.65} },
    { type: "line", p0: {x:0.65,y:0.65}, p1: {x:0.35,y:0.65} },
    { type: "line", p0: {x:0.35,y:0.65}, p1: {x:0.35,y:0.35} },
  ]
];
const sdf = computeGlyphSDF(ring, 40, 40);
// Center (0.5, 0.5) is inside hole -> positive SDF (~0.15)
const centerVal = sdf[20 * 40 + 20];
assert.ok(centerVal > 0.12 && centerVal < 0.18, `Expected hole center ~0.15, got ${centerVal}`);
// Stroke midpoint (0.275, 0.5) -> negative SDF (~ -0.075)
const strokeVal = sdf[20 * 40 + 11];
assert.ok(strokeVal < -0.05, `Expected negative stroke SDF, got ${strokeVal}`);
console.log("P13 glyph SDF tests passed");

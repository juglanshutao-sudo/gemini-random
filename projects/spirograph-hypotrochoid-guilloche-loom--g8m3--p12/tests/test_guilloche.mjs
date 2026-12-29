import assert from "node:assert/strict";
import { buildGuillocheSVG, closedLoopRevolutions, sampleTrochoid } from "../src/guilloche_math.js";

// 1. Decimal R, r closes exactly without NaN or gap!
const dec = sampleTrochoid({ R: 120.5, r: 45.25, d: 55 });
const f = dec.points[0], l = dec.points[dec.points.length - 1];
assert.ok(Math.hypot(f.x - l.x, f.y - l.y) < 1e-5);

const small = sampleTrochoid({ R: 10, r: 0.4, d: 5 });
assert.ok(Number.isFinite(small.points[0].x));
assert.equal(closedLoopRevolutions(10, 0.4), 1);

// 2. opacity: 0 is preserved via ??
const svg = buildGuillocheSVG([{ R: 120, r: 45, d: 55, opacity: 0 }]);
assert.ok(svg.includes('stroke-opacity="0"'));
console.log("P12 V2 Guilloche Loom: PASS 3 tests");

import assert from "node:assert/strict";
import { buildGuillocheSVG, closedLoopRevolutions, sampleTrochoid, symmetryOrder } from "../src/guilloche_math.js";

// 1. Exact closed-loop period and start/end closure
assert.equal(closedLoopRevolutions(120, 45), 3);
assert.equal(symmetryOrder(120, 45), 8);
const res = sampleTrochoid({ R: 120, r: 45, d: 55 });
const first = res.points[0], last = res.points[res.points.length - 1];
assert.ok(Math.hypot(first.x - last.x, first.y - last.y) < 1e-6);

// 2. SVG output is well-formed
const svg = buildGuillocheSVG([{ R: 120, r: 45, d: 55 }]);
assert.ok(svg.startsWith("<svg") && svg.includes("<path") && svg.endsWith("</svg>"));

// 3. Invalid params throw RangeError
assert.throws(() => sampleTrochoid({ R: 0, r: 10 }), RangeError);
console.log("P12 Guilloche Loom: PASS 3 tests");

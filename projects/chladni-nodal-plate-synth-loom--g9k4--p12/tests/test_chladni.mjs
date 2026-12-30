import assert from "node:assert/strict";
import { chladniField, extractNodalSegments, renderChladniSVG } from "../src/chladni_math.js";

// Diagonal symmetry for a=1, b=-1 -> f(x, x) == 0 everywhere
assert.ok(Math.abs(chladniField(0.37, 0.37, 3, 5, 1, -1)) < 1e-12);
const segs = extractNodalSegments({ n: 3, m: 5, a: 1, b: -1, res: 32 });
assert.ok(segs.length > 50, `Expected >50 segments, got ${segs.length}`);
const svg = renderChladniSVG({ n: 2, m: 5, res: 24, size: 300 });
assert.ok(svg.startsWith("<svg") && svg.includes("<path d=\"M"));
console.log("P12 Chladni tests passed, segments:", segs.length);

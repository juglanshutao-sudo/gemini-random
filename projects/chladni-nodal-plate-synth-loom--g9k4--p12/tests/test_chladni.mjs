import assert from "node:assert/strict";
import { chladniField, extractNodalSegments, renderChladniSVG } from "../src/chladni_math.js";

assert.ok(Math.abs(chladniField(0.37, 0.37, 3, 5, 1, -1)) < 1e-12);
const segs = extractNodalSegments({ n: 3, m: 5, a: 1, b: -1, res: 32 });
assert.ok(segs.length > 50);
assert.ok(segs.every(([x1, y1, x2, y2]) => Math.hypot(x2 - x1, y2 - y1) > 1e-9));
const svg = renderChladniSVG({ n: 2, m: 5, res: 24, size: 300, stroke: "#38bdf8" });
assert.ok(svg.startsWith("<svg") && svg.includes("<path d=\"M"));
assert.throws(() => extractNodalSegments({ n: NaN }));
console.log("P12 V2 Chladni tests passed, segments:", segs.length);

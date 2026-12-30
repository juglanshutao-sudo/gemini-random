import assert from "node:assert/strict";
import { hilbertD2XY, hilbertXY2D, generateCurve, averageStepJump, renderCurveSVG } from "../src/curves.js";

// Bijection test for order=4 (256 points)
for (let d = 0; d < 256; d++) {
  const { x, y } = hilbertD2XY(4, d);
  assert.equal(hilbertXY2D(4, x, y), d);
}
const hPts = generateCurve("hilbert", 4);
const mPts = generateCurve("morton", 4);
assert.ok(Math.abs(averageStepJump(hPts) - 1.0) < 1e-9, "Hilbert consecutive steps must all have Euclidean length 1");
assert.ok(averageStepJump(mPts) > 1.3, "Morton Z-order has larger average step jumps than Hilbert");
const svg = renderCurveSVG(hPts, 16, 400);
assert.ok(svg.includes("<svg") && svg.includes("<line"));
console.log("P12 curves tests passed.");

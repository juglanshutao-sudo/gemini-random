import assert from "node:assert/strict";
import {
  hilbertD2XY, hilbertXY2D,
  mortonD2XY, mortonXY2D,
  peanoD2XY, peanoXY2D,
  generateCurve, averageStepJump,
} from "../src/curves.js";

// Hilbert bijection & unit step
for (let order = 1; order <= 4; order++) {
  const n = 1 << order;
  for (let d = 0; d < n * n; d++) {
    const [x, y] = hilbertD2XY(order, d);
    assert.equal(hilbertXY2D(order, x, y), d);
  }
}
assert.equal(averageStepJump(generateCurve("hilbert", 4).pts), 1.0);

// Peano bijection & unit step (3^k x 3^k)
for (let order = 1; order <= 3; order++) {
  const n = Math.pow(3, order);
  for (let d = 0; d < n * n; d++) {
    const [x, y] = peanoD2XY(order, d);
    assert.equal(peanoXY2D(order, x, y), d);
  }
}
assert.equal(averageStepJump(generateCurve("peano", 3).pts), 1.0);

// Morton bijection & jump > 1
for (let d = 0; d < 64; d++) {
  const [x, y] = mortonD2XY(3, d);
  assert.equal(mortonXY2D(3, x, y), d);
}
assert.ok(averageStepJump(generateCurve("morton", 4).pts) > 1.5);
console.log("P12 V2 tests passed.");

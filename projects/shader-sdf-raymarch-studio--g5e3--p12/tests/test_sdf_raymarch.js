const test = require("node:test");
const assert = require("node:assert/strict");
const { sdSphere, sdBox, opSubtract, opSmoothMin, raymarch, estimateNormal } = require("../src/sdf_raymarch.js");

test("CSG ops, ray normalization, and interior start guard", () => {
  assert.ok(opSmoothMin(0.1, 0.1, 0.4) < 0.1);
  assert.equal(opSubtract(sdBox(0, 0, 0, 1, 1, 1), sdSphere(0, 0, 0, 0.5)), 0.5);
  assert.throws(() => raymarch([0, 0, 3], [0, 0, 0]), RangeError);
  const inside = raymarch([0.55, 0, 0], [0, 0, -1]);
  assert.equal(inside.inside, true);
  const h1 = raymarch([0, 0, 3.5], [0, 0, -1]);
  const h2 = raymarch([0, 0, 3.5], [0, 0, -2]);
  assert.equal(h1.hit, true);
  assert.ok(Math.abs(h1.dist - h2.dist) < 1e-4);
  const n = estimateNormal(0, 0, 3.5 - h1.dist);
  assert.ok(Math.abs(Math.hypot(...n) - 1.0) < 1e-3);
});

const test = require("node:test");
const assert = require("node:assert/strict");
const { sdSphere, opSmoothMin, raymarch, estimateNormal } = require("../src/sdf_raymarch.js");

test("smooth minimum stays <= hard minimum and blends smoothly", () => {
  assert.ok(opSmoothMin(0.1, 0.1, 0.4) < 0.1);
  assert.equal(sdSphere(0, 0, 0, 1.0), -1.0);
});

test("raymarch hits center scene and normal is unit length", () => {
  const hit = raymarch([0, 0, 3.5], [0, 0, -1], 64, 20, 1e-3, 0.35);
  assert.equal(hit.hit, true);
  const n = estimateNormal(0, 0, 3.5 - hit.dist, 0.35);
  assert.ok(Math.abs(Math.hypot(...n) - 1.0) < 1e-3);
});

const assert = require("assert");
const { resampleContour, complexDFT, reconstructPoint } = require("../src/epicycle_dft");

const pts = Array.from({ length: 32 }, (_, i) => {
  const a = (2 * Math.PI * i) / 32;
  return { x: 10 * Math.cos(a) + 3 * Math.cos(3 * a), y: 10 * Math.sin(a) - 3 * Math.sin(3 * a) };
});
const coeffs = complexDFT(pts);
for (let i = 0; i < pts.length; i++) {
  const r = reconstructPoint(coeffs, i / pts.length);
  assert.ok(Math.hypot(r.x - pts[i].x, r.y - pts[i].y) < 1e-6);
}
const resampled = resampleContour([{ x: 0, y: 0 }, { x: 10, y: 0 }, { x: 10, y: 10 }], 16);
assert.strictEqual(resampled.length, 16);
console.log("P12 epicycle_dft tests PASS");

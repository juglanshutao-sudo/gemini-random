const assert = require("assert");
const { resampleContour, complexDFT, reconstructPoint } = require("../src/epicycle_dft");

// Closed square contour must cover all 4 edges symmetrically
const sq = [{ x: 0, y: 0 }, { x: 10, y: 0 }, { x: 10, y: 10 }, { x: 0, y: 10 }];
const rs = resampleContour(sq, 4, true);
assert.deepStrictEqual(rs, sq);

const coeffs = complexDFT(resampleContour(sq, 32, true));
for (let i = 0; i < 32; i++) {
  const r = reconstructPoint(coeffs, i / 32);
  assert.ok(Number.isFinite(r.x) && Number.isFinite(r.y));
}
assert.throws(() => complexDFT([]), RangeError);
console.log("P12 V2 tests PASS");

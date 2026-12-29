const assert = require("assert");
const { PHI, generatePenrose } = require("../src/penrose_core.js");
const r0 = generatePenrose(0, 100);
assert.strictEqual(r0.triangles.length, 10);
const r6 = generatePenrose(6, 200);
assert(Math.abs(r6.ratio - PHI) < 0.02);
// Total area preservation check
const area = t => 0.5 * Math.abs((t.B[0]-t.A[0])*(t.C[1]-t.A[1]) - (t.C[0]-t.A[0])*(t.B[1]-t.A[1]));
const a0 = generatePenrose(0, 200).triangles.reduce((s, t) => s + area(t), 0);
const a6 = r6.triangles.reduce((s, t) => s + area(t), 0);
assert(Math.abs(a0 - a6) < 1e-6, "Total area must be invariant under deflation");
assert.throws(() => generatePenrose(-1, 100), RangeError);
assert.throws(() => generatePenrose(12, 100), RangeError);
console.log("P12 Penrose V2 PASS");

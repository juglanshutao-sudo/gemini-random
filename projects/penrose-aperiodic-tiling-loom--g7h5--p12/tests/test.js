const assert = require("assert");
const { PHI, generatePenrose } = require("../src/penrose_core.js");
const res = generatePenrose(6, 200);
assert(res.triangles.length > 500);
assert(Math.abs(res.ratio - PHI) < 0.02, `Ratio ${res.ratio} should approach PHI ${PHI}`);
console.log("P12 Penrose PASS");

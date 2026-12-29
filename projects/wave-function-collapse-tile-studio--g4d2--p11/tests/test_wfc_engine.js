const assert = require('assert');
const { solveWFC, verifyConsistency } = require('../src/wfc_engine.js');

for (let seed = 1; seed <= 5; seed++) {
  const res = solveWFC(10, 10, seed);
  assert.strictEqual(res.success, true);
  assert.strictEqual(res.grid.length, 100);
  assert.strictEqual(verifyConsistency(res), true);
}
console.log('P11 V1 wfc_engine tests PASSED');

const assert = require('assert');
const { bjorklund, polyrhythmCycle } = require('../src/bjorklund.js');

// Canonical Toussaint (2005) rhythms
assert.deepStrictEqual(bjorklund(3, 8), [1, 0, 0, 1, 0, 0, 1, 0], 'E(3,8) Cuban tresillo');
assert.deepStrictEqual(bjorklund(5, 8), [1, 0, 1, 1, 0, 1, 1, 0], 'E(5,8) Cuban cinquillo');
assert.strictEqual(bjorklund(5, 13).reduce((a, b) => a + b, 0), 5);
assert.deepStrictEqual(bjorklund(0, 8), [0, 0, 0, 0, 0, 0, 0, 0]);
assert.deepStrictEqual(bjorklund(12, 8), [1, 1, 1, 1, 1, 1, 1, 1]);
// Rotation
assert.deepStrictEqual(bjorklund(3, 8, 1), [0, 1, 0, 0, 1, 0, 0, 1]);
assert.strictEqual(polyrhythmCycle([8, 12, 16]), 48);
console.log('P12 bjorklund tests PASSED');

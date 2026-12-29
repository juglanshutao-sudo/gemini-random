const assert = require('assert');
const { bjorklund, polyrhythmCycle } = require('../src/bjorklund.js');

assert.deepStrictEqual(bjorklund(3, 8), [1, 0, 0, 1, 0, 0, 1, 0]);
assert.deepStrictEqual(bjorklund(5, 8), [1, 0, 1, 1, 0, 1, 1, 0]);
assert.strictEqual(polyrhythmCycle([NaN, 8]), 8);
assert.strictEqual(polyrhythmCycle([1.3, 4]), 4);
assert.strictEqual(polyrhythmCycle([]), 1);
console.log('P12 V2 bjorklund tests PASSED');

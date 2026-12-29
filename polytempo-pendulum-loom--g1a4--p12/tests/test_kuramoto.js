const assert = require('assert');
const { createLoom, stepKuramoto, orderParameterR } = require('../src/kuramoto.js');
// Deterministic seed reproducibility
const a = createLoom(12, 99), b = createLoom(12, 99);
assert.deepStrictEqual(a.phases, b.phases);
// Strong coupling K=6 must increase phase coherence R -> >0.85
for (let i = 0; i < 600; i++) stepKuramoto(a, 0.02, 6.0);
const R = orderParameterR(a.phases);
assert(R > 0.85, `Expected phase-locking R>0.85, got ${R}`);
console.log('P12 kuramoto tests PASSED:', { syncedR: R.toFixed(4) });

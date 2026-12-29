const assert = require('assert');
const { CONTRACTS, sampleNodeWaveform, findRisingTrigger } = require('../src/circuit_sim.js');
assert.strictEqual(CONTRACTS.length, 8);
const c3 = CONTRACTS[2]; // DC_OFFSET at AC_COUPLE
const dcBuf = sampleNodeWaveform(c3, 'AC_COUPLE', 256, false);
const acBuf = sampleNodeWaveform(c3, 'AC_COUPLE', 256, true);
const mean = arr => arr.reduce((a,b)=>a+b,0)/arr.length;
assert(mean(dcBuf) > 4.0, 'DC offset fault should have high mean');
assert(Math.abs(mean(acBuf)) < 1e-4, 'AC coupling must strip DC offset');
assert(findRisingTrigger(acBuf, 0) > 0, 'Edge trigger should lock rising crossing');
console.log('P11 circuit_sim tests PASSED');

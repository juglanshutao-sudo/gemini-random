const assert = require('assert');
const { TILES, solveWFC, verifyConsistency } = require('../src/wfc_engine.js');

assert.strictEqual(solveWFC(0, 0, 1).success, false);
assert.strictEqual(solveWFC(-2, 3, 1).success, false);
const customTiles = TILES.map(t => ({ ...t, weight: t.id === 0 ? 0 : t.weight }));
const resNoGrass = solveWFC(6, 6, 3, 20, customTiles);
assert.strictEqual(resNoGrass.success, true);
assert.ok(!resNoGrass.grid.includes(0), 'Zero-weight tile 0 must never appear');
assert.strictEqual(verifyConsistency(resNoGrass, customTiles), true);
console.log('P11 V2 wfc_engine tests PASSED');

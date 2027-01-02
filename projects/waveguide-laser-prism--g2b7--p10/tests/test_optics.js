const assert = require('assert');
const eng = require('../src/optics_engine.js');

// Level 1 should solve with default 45-deg mirror
const r1 = eng.traceScene(eng.LEVELS[0]);
assert.strictEqual(r1.solved, true, 'Level 1 should solve');

// Test TIR when exiting glass (n1=1.52 -> n2=1.0) at grazing angle
const tir = eng.refractRay(Math.cos(0.3), Math.sin(0.3), 0, -1, 1.52, 1.0);
assert.strictEqual(tir.tir, true, 'Should trigger Total Internal Reflection');

// Level 2 dispersive beam should split into 3 channels (R, G, B)
const r2 = eng.traceScene(eng.LEVELS[1]);
const channels = new Set(r2.segments.map(s => s.channel));
assert.deepStrictEqual([...channels].sort(), ['B', 'G', 'R']);
console.log('P10 optics tests PASS');

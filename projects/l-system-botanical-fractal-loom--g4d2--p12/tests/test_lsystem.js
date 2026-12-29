const assert = require('assert');
const { PRESETS, rewriteLSystem, turtleSegments, toSVG } = require('../src/lsystem.js');

const str = rewriteLSystem(PRESETS.fern.axiom, PRESETS.fern.rules, 3);
const segs = turtleSegments(str, 25, 5);
assert.ok(segs.length > 50);
const svg = toSVG(segs);
assert.ok(svg.startsWith('<svg') && svg.includes('<line'));
const capped = rewriteLSystem('F', { F: 'FFFF' }, 20, 500);
assert.strictEqual(capped.length, 500);
console.log('P12 V1 lsystem tests PASSED');

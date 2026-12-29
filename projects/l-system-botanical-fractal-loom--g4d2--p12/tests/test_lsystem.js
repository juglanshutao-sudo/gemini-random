const assert = require('assert');
const { PRESETS, rewriteLSystem, turtleSegments, toSVG } = require('../src/lsystem.js');

assert.throws(() => rewriteLSystem('F', { F: 'FF' }, -1), RangeError);
assert.strictEqual(rewriteLSystem('FFFFFF', { F: 'FF' }, 0, 3), 'FFF');
assert.throws(() => turtleSegments('F]F', 25, 5), SyntaxError);
const str = rewriteLSystem(PRESETS.fern.axiom, PRESETS.fern.rules, 3);
assert.ok(toSVG(turtleSegments(str, 25, 5)).startsWith('<svg'));
console.log('P12 V2 lsystem tests PASSED');

const assert = require('assert');
const { cubicBezier, simulateSpring } = require('../src/motion_curves.js');

assert.throws(() => simulateSpring({ dt: 0 }), RangeError);
assert.throws(() => simulateSpring({ mass: 0 }), RangeError);
assert.throws(() => simulateSpring({ stiffness: -10 }), RangeError);
assert.ok(Math.abs(cubicBezier(0, 0, 1, 1)(0.42) - 0.42) < 1e-5);
assert.ok(simulateSpring({ stiffness: 200, damping: 12, mass: 1 }).overshootPct > 10);
console.log('P13 V2 motion_curves tests PASSED');

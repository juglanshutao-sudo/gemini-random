const assert = require('assert');
const { cubicBezier, simulateSpring } = require('../src/motion_curves.js');

const linear = cubicBezier(0, 0, 1, 1);
assert.ok(Math.abs(linear(0.37) - 0.37) < 1e-5);
const easeOut = cubicBezier(0.0, 0.0, 0.2, 1.0);
assert.ok(easeOut(0.5) > 0.7);
const sp = simulateSpring({ stiffness: 200, damping: 12, mass: 1 });
assert.ok(sp.overshootPct > 10, 'Underdamped spring must overshoot');
const crit = simulateSpring({ stiffness: 100, damping: 20, mass: 1 });
assert.ok(crit.overshootPct < 0.5, 'Critically damped spring should not overshoot');
console.log('P13 V1 motion_curves tests PASSED');

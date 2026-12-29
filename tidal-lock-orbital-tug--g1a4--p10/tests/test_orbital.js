const assert = require('assert');
const { MU, rk4Step, orbitalElements, hohmannDeltaV } = require('../src/orbital_engine.js');

// Circular orbit at r=150 should preserve radius and energy over 500 RK4 steps
let s = [150, 0, 0, Math.sqrt(MU / 150)];
const e0 = orbitalElements(s).eps;
for (let i = 0; i < 500; i++) s = rk4Step(s, 0.02);
const el = orbitalElements(s);
assert(Math.abs(el.eps - e0) / Math.abs(e0) < 1e-6, 'RK4 circular energy drift too high');
assert(el.e < 1e-4, 'Circular orbit eccentricity drifted');
const h = hohmannDeltaV(130, 240);
assert(h.total > 0 && h.dv1 > 0 && h.dv2 > 0, 'Hohmann delta-v invalid');
console.log('P10 orbital_engine tests PASSED:', { relErr: Math.abs(el.eps-e0)/Math.abs(e0), hohmannTotal: h.total.toFixed(2) });

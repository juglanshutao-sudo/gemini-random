const assert = require('assert');
const solver = require('../src/truss_solver.js');

// Statically determinate triangle truss
const nodes = [
  { x: 0, y: 0, fixX: true, fixY: true, fx: 0, fy: 0 },
  { x: 4, y: 0, fixX: false, fixY: true, fx: 0, fy: 0 },
  { x: 2, y: 2, fixX: false, fixY: false, fx: 0, fy: -50000 },
];
const members = [{ i: 0, j: 1 }, { i: 0, j: 2 }, { i: 1, j: 2 }];
const res = solver.solveTruss(nodes, members, 0);
assert.strictEqual(res.ok, true);
assert(res.members[0].axialForce > 0, 'Bottom chord must be in tension');
assert(res.members[1].axialForce < 0, 'Left diagonal must be in compression');

// Clamped thermal expansion (deltaT > 0) must induce compressive axial force!
const clamped = [
  { x: 0, y: 0, fixX: true, fixY: true, fx: 0, fy: 0 },
  { x: 4, y: 0, fixX: true, fixY: true, fx: 0, fy: 0 },
  { x: 2, y: 2, fixX: false, fixY: false, fx: 0, fy: 0 },
];
const resTh = solver.solveTruss(clamped, members, 50);
assert.strictEqual(resTh.ok, true);
assert(resTh.members[0].axialForce < -1e4, 'Clamped heating must induce compression');

// Singular unbraced mechanism must be caught cleanly
const mech = solver.solveTruss([
  { x: 0, y: 0, fixX: true, fixY: true },
  { x: 2, y: 0, fixX: false, fixY: false },
], [{ i: 0, j: 1 }], 0);
assert.strictEqual(mech.ok, false);
assert.strictEqual(mech.reason, 'singular_mechanism');
console.log('P11 truss solver tests PASS');

// V2 Regression: explicit alpha=0 (Invar) must yield zero thermal force
const invarRes = solver.solveTruss(clamped, members.map(m => ({ ...m, alpha: 0 })), 50);
assert.strictEqual(invarRes.ok, true);
assert(Math.abs(invarRes.members[0].axialForce) < 1e-6, 'alpha=0 must produce zero thermal force');

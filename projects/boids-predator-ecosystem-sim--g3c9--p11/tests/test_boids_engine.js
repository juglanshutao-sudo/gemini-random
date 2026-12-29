const assert = require('assert');
const { toroidalDelta, Ecosystem } = require('../src/boids_engine.js');

// 1. Toroidal shortest delta across wrap seam
assert.strictEqual(toroidalDelta(790, 10, 800), 20);
assert.strictEqual(toroidalDelta(10, 790, 800), -20);

// 2. Spatial-hash neighbor query matches exact brute force
const eco = new Ecosystem(600, 400, 60, 3, 99);
const grid = eco.buildHash(eco.prey);
for (let i = 0; i < 15; i++) {
  const b = eco.prey[i];
  const hashNbs = new Set(eco.queryNeighbors(grid, eco.prey, b.x, b.y, eco.visualRange).map(n => n.idx));
  const bruteNbs = new Set();
  for (let j = 0; j < eco.prey.length; j++) {
    if (i === j) continue;
    const dx = toroidalDelta(b.x, eco.prey[j].x, eco.width);
    const dy = toroidalDelta(b.y, eco.prey[j].y, eco.height);
    if (dx * dx + dy * dy <= eco.visualRange * eco.visualRange) bruteNbs.add(j);
  }
  assert.deepStrictEqual(hashNbs, bruteNbs, 'Spatial hash must match brute force across toroidal seams');
}

// 3. 150 steps remain finite with no NaN
for (let s = 0; s < 150; s++) eco.step();
for (const b of eco.prey) {
  assert.ok(Number.isFinite(b.x) && Number.isFinite(b.y) && Number.isFinite(b.vx) && Number.isFinite(b.vy));
}
console.log('P11 boids_engine tests PASSED');

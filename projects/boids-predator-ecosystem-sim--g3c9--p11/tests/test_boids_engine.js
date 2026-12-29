const assert = require('assert');
const { toroidalDelta, Ecosystem } = require('../src/boids_engine.js');

// 1. Dynamic span spatial hash matches brute force even when radius > cellSize (1.4 * predatorSense)
const eco = new Ecosystem(800, 500, 120, 4, 42);
const grid = eco.buildHash(eco.prey);
const chaseR = eco.predatorSense * 1.4;
for (const p of eco.predators) {
  const hashNbs = new Set(eco.queryNeighbors(grid, eco.prey, p.x, p.y, chaseR).map(n => n.idx));
  const bruteNbs = new Set();
  for (let j = 0; j < eco.prey.length; j++) {
    const dx = toroidalDelta(p.x, eco.prey[j].x, eco.width);
    const dy = toroidalDelta(p.y, eco.prey[j].y, eco.height);
    if (dx * dx + dy * dy <= chaseR * chaseR) bruteNbs.add(j);
  }
  assert.deepStrictEqual(hashNbs, bruteNbs, 'Dynamic span hash must have 0 misses at chase range');
}

// 2. Predator energy updates & minSpeed holds
const initE = eco.predators[0].energy;
for (let s = 0; s < 20; s++) eco.step();
assert.notStrictEqual(eco.predators[0].energy, initE);
for (const p of eco.predators) {
  assert.ok(Math.hypot(p.vx, p.vy) >= eco.minSpeed * 0.89);
}
console.log('P11 V2 boids_engine tests PASSED');

const assert = require('assert');
const { searchGrid } = require('../src/pathfinder.js');

const grid = Array.from({ length: 20 }, () => Array(25).fill(0));
for (let y = 2; y < 16; y++) grid[y][12] = 1;

const rA = searchGrid(grid, [1, 10], [23, 10], 'astar');
const rD = searchGrid(grid, [1, 10], [23, 10], 'dijkstra');
const rJ = searchGrid(grid, [1, 10], [23, 10], 'jps');

assert.strictEqual(rA.found, true);
assert.strictEqual(rJ.found, true);
assert.ok(Math.abs(rA.cost - rD.cost) < 1e-6, 'A* must match Dijkstra optimal cost');
assert.ok(Math.abs(rJ.cost - rA.cost) < 1e-6, 'JPS must match A* optimal cost');
assert.ok(rJ.expanded < rA.expanded, 'JPS should expand fewer nodes than A* on open grid');
console.log('P10 V1 pathfinder tests PASSED');

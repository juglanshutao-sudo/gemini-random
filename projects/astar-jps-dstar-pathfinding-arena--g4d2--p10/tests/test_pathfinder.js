const assert = require('assert');
const { searchGrid } = require('../src/pathfinder.js');

assert.strictEqual(searchGrid([], [0, 0], [0, 0], 'astar').found, false);
assert.strictEqual(searchGrid([[1, 0], [0, 0]], [0, 0], [1, 1], 'astar').found, false);
// Diagonal corner-cut blocked by default
assert.strictEqual(searchGrid([[0, 1], [1, 0]], [0, 0], [1, 1], 'astar').found, false);
assert.strictEqual(searchGrid([[0, 1], [1, 0]], [0, 0], [1, 1], 'jps').found, false);

const grid = Array.from({ length: 20 }, () => Array(25).fill(0));
for (let y = 2; y < 16; y++) grid[y][12] = 1;
const rA = searchGrid(grid, [1, 10], [23, 10], 'astar');
const rJ = searchGrid(grid, [1, 10], [23, 10], 'jps');
assert.ok(rA.found && rJ.found);
assert.ok(Math.abs(rJ.cost - rA.cost) < 1e-6);
assert.ok(rJ.expanded < rA.expanded);
console.log('P10 V2 pathfinder tests PASSED');

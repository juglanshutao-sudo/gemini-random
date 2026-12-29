const assert = require("assert");
const { solveNonogram } = require("../src/nonogram_solver.js");
const res = solveNonogram([[1,1],[5],[5],[3],[1]], [[2],[4],[4],[4],[2]]);
assert.strictEqual(res.solved, true);
assert.strictEqual(res.contradictory, false);
assert.deepStrictEqual(res.grid[0], [-1, 1, -1, 1, -1]);
assert.deepStrictEqual(res.grid[4], [-1, -1, 1, -1, -1]);
console.log("P11 Nonogram PASS");

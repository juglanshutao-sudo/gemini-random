import assert from "node:assert/strict";
import { possibleMasks, solveKakuro } from "../src/kakuro.js";

// Unique partition: sum 16 in 2 cells -> {7, 9}
assert.equal(possibleMasks(2, 16).length, 1);

const puzzle = {
  rows: 4, cols: 4,
  runs: [
    { sum: 16, cells: [[1,1],[1,2]] },
    { sum: 23, cells: [[2,1],[2,2],[2,3]] },
    { sum: 15, cells: [[3,2],[3,3]] },
    { sum: 17, cells: [[1,1],[2,1]] },
    { sum: 21, cells: [[1,2],[2,2],[3,2]] },
    { sum: 16, cells: [[2,3],[3,3]] },
  ]
};
const res = solveKakuro(puzzle, 2);
assert.equal(res.solvable, true);
assert.equal(res.unique, true);
const g = res.solutions[0];
assert.equal(g[1][1] + g[1][2], 16);
assert.equal(g[2][1] + g[2][2] + g[2][3], 23);
assert.equal(g[1][2] + g[2][2] + g[3][2], 21);
console.log("P11 kakuro tests passed, nodes:", res.nodes);

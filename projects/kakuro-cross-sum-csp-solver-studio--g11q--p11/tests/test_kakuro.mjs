import assert from "node:assert/strict";
import { possibleMasks, solveKakuro } from "../src/kakuro.js";

assert.equal(possibleMasks(2, 16).length, 1); // {7,9}
const sample = {
  rows: 4, cols: 4,
  runs: [
    { sum: 16, cells: [[1,1],[1,2]] },
    { sum: 23, cells: [[2,1],[2,2],[2,3]] },
    { sum: 15, cells: [[3,2],[3,3]] },
    { sum: 17, cells: [[1,1],[2,1]] },
    { sum: 21, cells: [[1,2],[2,2],[3,2]] },
    { sum: 16, cells: [[2,3],[3,3]] },
  ],
};
const res = solveKakuro(sample);
assert.equal(res.solvable, true);
assert.equal(res.unique, true);

// Unsolvable early-return includes unique: false
const unsolvable = { rows: 2, cols: 2, runs: [{ sum: 40, cells: [[0,0],[0,1]] }] };
const ures = solveKakuro(unsolvable);
assert.equal(ures.solvable, false);
assert.equal(ures.unique, false);

// Validation guards
assert.throws(() => solveKakuro({ rows: 0, cols: 3, runs: [{ sum: 3, cells: [[0,0],[0,1]] }] }), RangeError);
assert.throws(() => solveKakuro({ rows: 2, cols: 2, runs: [{ sum: 3, cells: [[0,0],[0,0]] }] }), RangeError);
assert.throws(() => solveKakuro({ rows: 2, cols: 2, runs: [{ sum: 3, cells: [[0,0],[5,1]] }] }), RangeError);
assert.throws(() => solveKakuro({ rows: 2, cols: 2, runs: [] }), RangeError);

console.log("P11 kakuro V2 tests passed.");

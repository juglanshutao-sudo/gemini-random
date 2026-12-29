import assert from "node:assert/strict";
import { solveBoardProbabilities } from "../src/minesweeper_solver.js";

// 1. Global totalMines deduces non-frontier cells as safe when frontier saturates all mines!
const b = [
  [null, null, null],
  [1, 1, 0],
];
// Frontier is (0,0) and (0,1) with 1 mine; (0,2) is non-frontier. With totalMines=1, (0,2) MUST be safe (0.0)!
const r = solveBoardProbabilities(b, 1);
assert.equal(r.probabilities["0,2"], 0);
assert.ok(r.safeCells.includes("0,2"));

// 2. Impossible totalMines throws RangeError/Error
assert.throws(() => solveBoardProbabilities(b, -1), RangeError);
assert.throws(() => solveBoardProbabilities([]), RangeError);
console.log("P11 V2 Minesweeper Solver: PASS 3 tests");

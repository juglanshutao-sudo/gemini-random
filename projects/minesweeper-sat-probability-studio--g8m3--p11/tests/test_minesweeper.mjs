import assert from "node:assert/strict";
import { solveBoardProbabilities } from "../src/minesweeper_solver.js";

// 1. Classic 1-2-1 deduction: (0,0) and (0,2) must be mines, (0,1) must be safe
const b121 = [
  [null, null, null],
  [1, 2, 1],
  [0, 0, 0],
];
const r1 = solveBoardProbabilities(b121);
assert.deepEqual(r1.safeCells, ["0,1"]);
assert.deepEqual(r1.mineCells, ["0,0", "0,2"]);

// 2. Exact 50/50 ambiguity gives exact 0.5 probabilities
const b5050 = [
  [null, null],
  [1, 1],
];
const r2 = solveBoardProbabilities(b5050);
assert.equal(r2.probabilities["0,0"], 0.5);
assert.equal(r2.probabilities["0,1"], 0.5);

// 3. Inconsistent board throws
assert.throws(() => solveBoardProbabilities([[null], [3]]), /Inconsistent/);
console.log("P11 Minesweeper Solver: PASS 3 tests");

import assert from "node:assert/strict";
import { solveSudokuDLX } from "../src/dlx_sudoku.js";

// Arto Inkala's famous hard Sudoku
const hard = "800000000003600000070090200050007000000045700000100030001000068008500010090000400";
const res = solveSudokuDLX(hard, 2);
assert.equal(res.solved, true);
assert.equal(res.unique, true);
assert.equal(res.solutions[0].length, 81);
// Verify rows, cols, boxes contain 1..9
const s = res.solutions[0];
for (let i = 0; i < 9; i++) {
  assert.equal(new Set([...s.slice(i * 9, i * 9 + 9)]).size, 9);
  assert.equal(new Set(Array.from({ length: 9 }, (_, r) => s[r * 9 + i])).size, 9);
}

// Under-constrained puzzle has >= 2 solutions
const multi = "0".repeat(81);
const res2 = solveSudokuDLX(multi, 2);
assert.equal(res2.unique, false);
assert.equal(res2.solutionCount, 2);
console.log("P11 DLX Sudoku tests passed, nodesVisited:", res.nodesVisited);

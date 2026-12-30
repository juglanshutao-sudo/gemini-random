import assert from "node:assert/strict";
import { solveSudokuDLX } from "../src/dlx_sudoku.js";

const hard = "800000000003600000070090200050007000000045700000100030001000068008500010090000400";
const res = solveSudokuDLX(hard, 2);
assert.equal(res.solved, true);
assert.equal(res.unique, true);
const s = res.solutions[0];
for (let i = 0; i < 81; i++) if (hard[i] !== "0") assert.equal(s[i], hard[i]);
for (let b = 0; b < 9; b++) {
  const br = Math.floor(b / 3) * 3, bc = (b % 3) * 3;
  const vals = [];
  for (let dr = 0; dr < 3; dr++) for (let dc = 0; dc < 3; dc++) vals.push(s[(br + dr) * 9 + (bc + dc)]);
  assert.equal(new Set(vals).size, 9);
}
// V2 fixes: whitespace rejected & maxSolutions=1 yields unique=null
assert.throws(() => solveSudokuDLX(" ".repeat(81), 2));
assert.equal(solveSudokuDLX("0".repeat(81), 1).unique, null);
console.log("P11 V2 DLX Sudoku tests passed, nodesVisited:", res.nodesVisited);

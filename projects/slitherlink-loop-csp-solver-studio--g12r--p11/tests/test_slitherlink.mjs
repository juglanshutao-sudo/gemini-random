import assert from "node:assert/strict";
import { solveSlitherlink, renderSlitherlinkSVG } from "../src/slitherlink.js";

// 2x2 puzzle with unique single-loop solution
const clues = [[3, 2], [2, 3]];
const res = solveSlitherlink(clues);
assert.equal(res.solvable, true);
assert.equal(res.solutions.length >= 1, true);
const svg = renderSlitherlinkSVG(clues, res.solutions[0]);
assert.ok(svg.includes("<svg") && svg.includes("<line"));

// Unsolvable (all 3s on 2x2 -> impossible)
const imp = [[3, 3], [3, 3]];
const rImp = solveSlitherlink(imp);
assert.equal(rImp.solvable, false);
assert.equal(rImp.unique, false);

assert.throws(() => solveSlitherlink([]), RangeError);
assert.throws(() => solveSlitherlink([[4]]), RangeError);
console.log("P11 slitherlink tests passed.");

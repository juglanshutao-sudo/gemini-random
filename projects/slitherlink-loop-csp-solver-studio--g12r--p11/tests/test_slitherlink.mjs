import assert from "node:assert/strict";
import { solveSlitherlink, renderSlitherlinkSVG, SAMPLE_PUZZLE } from "../src/slitherlink.js";

const sampleRes = solveSlitherlink(SAMPLE_PUZZLE);
assert.equal(sampleRes.solvable, true, "SAMPLE_PUZZLE must be solvable");
assert.equal(sampleRes.unique, true, "SAMPLE_PUZZLE must be uniquely solvable");
assert.ok(sampleRes.propagations > 0, "CSP propagation must trigger");

const uniq2 = solveSlitherlink([[2, 2], [2, 2]]);
assert.equal(uniq2.solvable, true);
assert.equal(uniq2.unique, true);

const multi2 = solveSlitherlink([[3, 2], [2, 3]]);
assert.equal(multi2.solvable, true);
assert.equal(multi2.unique, false);
assert.equal(multi2.solutions.length, 2);

const svg = renderSlitherlinkSVG(SAMPLE_PUZZLE, sampleRes.solutions[0]);
assert.ok(svg.includes("<svg") && svg.includes("<circle"));
assert.throws(() => renderSlitherlinkSVG(SAMPLE_PUZZLE, [1, 0]), RangeError);
console.log("P11 V2 tests passed.");

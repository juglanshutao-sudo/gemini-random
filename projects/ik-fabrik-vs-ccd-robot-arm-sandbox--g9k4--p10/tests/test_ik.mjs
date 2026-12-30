import assert from "node:assert/strict";
import { solveFABRIK, solveCCD, solveDLS, dist } from "../src/ik_solver.js";

const base = { x: 0, y: 0 }, lengths = [60, 50, 40, 30], target = { x: 110, y: 75 };
for (const sol of [solveFABRIK(base, lengths, target), solveCCD(base, lengths, target), solveDLS(base, lengths, target)]) {
  assert.ok(sol.error < 1e-2);
  for (let i = 0; i < lengths.length; i++) assert.ok(Math.abs(dist(sol.pts[i], sol.pts[i + 1]) - lengths[i]) < 1e-4);
}
// Regression test for BLOCKER: collinear -x target must NOT collapse link0 to 0!
const col = solveFABRIK({ x: 0, y: 0 }, [100, 100], { x: -100, y: 0 });
assert.ok(Math.abs(dist(col.pts[0], col.pts[1]) - 100) < 1e-3);
assert.ok(Math.abs(dist(col.pts[1], col.pts[2]) - 100) < 1e-3);
assert.ok(col.error < 1e-2);
assert.throws(() => solveDLS(base, [], target));
console.log("P10 V2 IK tests passed");

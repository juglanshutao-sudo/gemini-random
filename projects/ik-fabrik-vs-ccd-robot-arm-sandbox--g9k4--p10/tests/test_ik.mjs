import assert from "node:assert/strict";
import { solveFABRIK, solveCCD, solveDLS, dist } from "../src/ik_solver.js";

const base = { x: 0, y: 0 };
const lengths = [60, 50, 40, 30];
const target = { x: 110, y: 75 };

const f = solveFABRIK(base, lengths, target);
const c = solveCCD(base, lengths, target);
const d = solveDLS(base, lengths, target);

assert.ok(f.error < 1e-2, `FABRIK err=${f.error}`);
assert.ok(c.error < 1e-2, `CCD err=${c.error}`);
assert.ok(d.error < 1e-2, `DLS err=${d.error}`);

// Link length preservation check
for (const sol of [f, c, d]) {
  for (let i = 0; i < lengths.length; i++) {
    assert.ok(Math.abs(dist(sol.pts[i], sol.pts[i + 1]) - lengths[i]) < 1e-4);
  }
}

// Unreachable target stretches cleanly toward target
const far = solveFABRIK(base, lengths, { x: 500, y: 0 });
assert.ok(Math.abs(far.pts[4].x - 180) < 1e-4);
console.log("P10 IK tests passed:", { fabrik: f.iterations, ccd: c.iterations, dls: d.iterations });

import assert from "node:assert/strict";
import { stepRK4, totalEnergy, estimateLyapunov } from "../src/pendulum.js";

let s = [1.2, 0, -0.8, 0];
const e0 = totalEnergy(s);
for (let i = 0; i < 2000; i++) s = stepRK4(s, 0.002);
assert.ok(Math.abs(totalEnergy(s) - e0) < 1e-4, "Energy drift exceeded tolerance");

const lamChaos = estimateLyapunov([2.4, 0, 2.4, 0], 0.005, 1600);
assert.ok(lamChaos > 0.2, `Expected positive chaos Lyapunov, got ${lamChaos}`);

// Short-step final renormalization fix
const lamShort = estimateLyapunov([2.4, 0, 2.4, 0], 0.005, 15);
assert.ok(Number.isFinite(lamShort) && lamShort !== 0, "Short step Lyapunov should renormalize at final step");

// totalEnergy parameter validation
assert.throws(() => totalEnergy([0, 0, 0, 0], { m1: -1 }), RangeError);
console.log("P10 V2 tests passed.");

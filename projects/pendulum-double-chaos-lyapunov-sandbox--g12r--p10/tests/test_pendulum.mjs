import assert from "node:assert/strict";
import { stepRK4, totalEnergy, estimateLyapunov } from "../src/pendulum.js";

// Energy conservation over 1000 RK4 steps
let s = [1.8, 0.0, 2.1, 0.0];
const E0 = totalEnergy(s);
for (let i = 0; i < 1000; i++) s = stepRK4(s, 0.002);
assert.ok(Math.abs(totalEnergy(s) - E0) < 1e-4, "RK4 must conserve energy tightly");

// Positive Lyapunov exponent in high-energy chaotic regime vs near-zero in small-angle regular regime
const lyapChaos = estimateLyapunov([2.4, 0, 2.4, 0], 0.005, 1600);
const lyapRegular = estimateLyapunov([0.08, 0, 0.08, 0], 0.005, 1600);
assert.ok(lyapChaos > 0.3, `Expected positive chaotic Lyapunov exponent, got ${lyapChaos}`);
assert.ok(lyapChaos > lyapRegular + 0.25);

assert.throws(() => stepRK4(s, 0), RangeError);
console.log("P10 pendulum tests passed.");

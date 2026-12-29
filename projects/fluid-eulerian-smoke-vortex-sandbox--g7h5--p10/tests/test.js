const assert = require("assert");
const { StableFluid2D } = require("../src/fluid_core.js");
const f = new StableFluid2D(24, 0.0001, 0.0001, 1.5, 0.99);
f.addDensity(-5, 999, 50); // out-of-bounds clamped safely
f.addDensity(12, 12, 100);
f.addVelocity(12, 12, 10, -5);
const preDiv = f.maxDivergence();
f.step(0); // dt=0 no-op guard
for (let k = 0; k < 5; k++) f.step(0.05);
const postDiv = f.maxDivergence();
assert(Array.from(f.d).every(Number.isFinite), "All densities finite");
assert(postDiv < preDiv * 0.05, `Projection must reduce divergence sharply: pre=${preDiv} post=${postDiv}`);
console.log("P10 StableFluid2D V2 PASS");

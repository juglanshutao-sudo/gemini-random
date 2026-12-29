const assert = require("assert");
const { StableFluid2D } = require("../src/fluid_core.js");
const f = new StableFluid2D(24, 0.0001, 0.0001);
f.addDensity(12, 12, 100);
f.addVelocity(12, 12, 10, -5);
for (let k = 0; k < 5; k++) f.step(0.05);
assert(Number.isFinite(f.d[f.idx(12, 12)]), "Density must stay finite");
assert(f.maxDivergence() < 1.0, "Projection must suppress velocity divergence");
console.log("P10 StableFluid2D PASS");

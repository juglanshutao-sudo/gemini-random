const assert = require("assert");
const { OrbitalWorld, hohmannDeltaV } = require("../src/orbital_engine");

// Circular orbit energy conservation test (Velocity-Verlet symplectic stability)
const w = new OrbitalWorld(1.0, 0.0);
w.addBody({ name: "Sun", x: 0, y: 0, vx: 0, vy: 0, mass: 100.0, fixed: true });
w.addBody({ name: "Orbiter", x: 10.0, y: 0, vx: 0, vy: Math.sqrt(100.0 / 10.0), mass: 1.0 });
const e0 = w.totalEnergy();
for (let i = 0; i < 2000; i++) w.step(0.01);
const e1 = w.totalEnergy();
assert.ok(Math.abs((e1 - e0) / e0) < 1e-4, `Energy drift too high: ${e0} -> ${e1}`);

// Hohmann transfer sanity check (Earth-to-Mars dimensionless r1=1, r2=1.524, mu=1)
const h = hohmannDeltaV(1.0, 1.0, 1.524);
assert.ok(h.dv1 > 0.09 && h.dv1 < 0.11);
assert.ok(h.totalDv > 0.17 && h.totalDv < 0.20);
console.log("P10 orbital_engine tests PASS");

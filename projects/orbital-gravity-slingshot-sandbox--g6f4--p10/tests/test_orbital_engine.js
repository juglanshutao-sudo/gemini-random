const assert = require("assert");
const { OrbitalWorld, hohmannDeltaV } = require("../src/orbital_engine");

const w = new OrbitalWorld(1.0, 0.0);
w.addBody({ name: "Sun", x: 0, y: 0, vx: 0, vy: 0, mass: 100.0, fixed: true });
w.addBody({ name: "Orbiter", x: 10.0, y: 0, vx: 0, vy: Math.sqrt(10.0), mass: 1.0 });
const e0 = w.totalEnergy();
for (let i = 0; i < 2000; i++) w.step(0.01);
assert.ok(Math.abs((w.totalEnergy() - e0) / e0) < 1e-4);

// Coincident bodies with softening=0 must remain finite
const wc = new OrbitalWorld(1.0, 0.0);
wc.addBody({ name: "A", x: 0, y: 0, vx: 0, vy: 0, mass: 1.0 });
wc.addBody({ name: "B", x: 0, y: 0, vx: 0, vy: 0, mass: 1.0 });
assert.ok(Number.isFinite(wc.totalEnergy()));
assert.throws(() => wc.step(Infinity), RangeError);

const hDown = hohmannDeltaV(1.0, 2.0, 1.0);
assert.strictEqual(hDown.prograde, false);
assert.ok(hDown.dv1Signed < 0 && hDown.dv2Signed < 0);
console.log("P10 V2 tests PASS");

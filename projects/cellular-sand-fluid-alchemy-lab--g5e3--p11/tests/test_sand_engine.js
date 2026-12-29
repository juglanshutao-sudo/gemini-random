const test = require("node:test");
const assert = require("node:assert/strict");
const { SandWorld, EMPTY, SAND, WATER, FIRE, STEAM, OIL } = require("../src/sand_engine.js");

test("material validation and fire burnout lifetime", () => {
  const w = new SandWorld(8, 8);
  assert.throws(() => w.set(2, 2, 255), RangeError);
  w.set(4, 4, FIRE);
  for (let i = 0; i < 15; i++) w.step();
  assert.equal(w.get(4, 4), EMPTY);
});

test("sand sinks through water and fire boils water into steam", () => {
  const w = new SandWorld(8, 8);
  w.set(4, 1, SAND); w.set(4, 2, WATER);
  for (let i = 0; i < 10; i++) w.step();
  assert.equal(w.get(4, 7), SAND);
  const w2 = new SandWorld(8, 8);
  w2.set(3, 4, FIRE); w2.set(4, 4, WATER); w2.set(2, 4, OIL);
  w2.step();
  assert.equal(w2.get(2, 4), FIRE);
  assert.ok(Array.from(w2.grid).includes(STEAM));
});

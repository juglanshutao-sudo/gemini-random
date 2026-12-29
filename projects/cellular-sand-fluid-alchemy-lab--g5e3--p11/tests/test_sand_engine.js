const test = require("node:test");
const assert = require("node:assert/strict");
const { SandWorld, EMPTY, SAND, WATER, FIRE, STEAM, OIL } = require("../src/sand_engine.js");

test("sand sinks through water and settles at bottom", () => {
  const w = new SandWorld(8, 8);
  w.set(4, 1, SAND);
  w.set(4, 2, WATER);
  for (let i = 0; i < 10; i++) w.step();
  assert.equal(w.get(4, 7), SAND);
});

test("fire boils water into rising steam and ignites oil", () => {
  const w = new SandWorld(8, 8);
  w.set(3, 4, FIRE);
  w.set(4, 4, WATER);
  w.set(2, 4, OIL);
  w.step();
  assert.equal(w.get(2, 4), FIRE);
  let hasSteam = false;
  for (let i = 0; i < w.grid.length; i++) if (w.grid[i] === STEAM) hasSteam = true;
  assert.ok(hasSteam);
});

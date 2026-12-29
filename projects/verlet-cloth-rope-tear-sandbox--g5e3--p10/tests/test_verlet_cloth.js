const test = require("node:test");
const assert = require("node:assert/strict");
const { VerletCloth } = require("../src/verlet_cloth.js");

test("cloth falls under gravity and preserves pinned nodes", () => {
  const cloth = new VerletCloth(5, 4, 20, 3.0);
  const y0 = cloth.points[0].y;
  const bottomY0 = cloth.points[19].y;
  for (let i = 0; i < 15; i++) cloth.step(0.016, 500, 0, 6);
  assert.equal(cloth.points[0].y, y0);
  assert.ok(cloth.points[19].y > bottomY0);
});

test("over-stretched constraint tears cleanly", () => {
  const cloth = new VerletCloth(3, 2, 10, 1.5);
  cloth.points[5].y += 200;
  const res = cloth.step(0.016, 0, 0, 2);
  assert.ok(res.tornThisStep >= 1);
});

const test = require("node:test");
const assert = require("node:assert/strict");
const { VerletCloth } = require("../src/verlet_cloth.js");

test("rope mode (rows=1), shear constraints, and validation", () => {
  assert.throws(() => new VerletCloth(4, 3, 10, 0.5), RangeError);
  const rope = new VerletCloth(6, 1, 15, 2.5);
  assert.equal(rope.points[0].pinned, true);
  rope.step(0.016, 400, 10, 5);
  assert.ok(rope.points[5].y > rope.points[0].y);
  const shearCloth = new VerletCloth(3, 3, 10, 2.5, true);
  assert.ok(shearCloth.constraints.length > 12);
});

const assert = require("assert");
const { parseLevel, computeDeadSquares, solveSokoban } = require("../src/sokoban_solver");

// Wall-line deadlock detection (top row has no goals)
const wallLvl = parseLevel([
  "#######",
  "#     #",
  "# .$@ #",
  "#######",
]);
const dead = computeDeadSquares(wallLvl);
assert.ok(dead.has("1,3"), "Straight wall cell with no goal on that line must be dead");

// Replay legality check
const res = solveSokoban(wallLvl);
assert.strictEqual(res.solved, true);
assert.ok(res.moves > 0);
assert.throws(() => parseLevel([]), Error);
console.log("P11 V2 tests PASS");

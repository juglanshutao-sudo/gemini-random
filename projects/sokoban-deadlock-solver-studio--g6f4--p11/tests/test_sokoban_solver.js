const assert = require("assert");
const { parseLevel, computeDeadSquares, solveSokoban } = require("../src/sokoban_solver");

const lvl = parseLevel([
  "#######",
  "#  .  #",
  "#  $  #",
  "# .$@ #",
  "#######",
]);
const dead = computeDeadSquares(lvl);
assert.ok(dead.has("1,1"), "Top-left non-goal corner must be deadlocked");
const res = solveSokoban(lvl);
assert.strictEqual(res.solved, true);
assert.ok(res.moves > 0 && res.moves <= 20);
console.log("P11 sokoban_solver tests PASS:", res);

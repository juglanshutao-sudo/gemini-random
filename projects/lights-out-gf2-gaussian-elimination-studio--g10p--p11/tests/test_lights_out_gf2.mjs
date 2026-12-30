import test from "node:test";
import assert from "node:assert/strict";
import { solveLightsOutGF2, applyMoves } from "../src/lights_out_gf2.js";

test("5x5 all-on board has rank 23, nullity 2, exact min-weight 15", () => {
  const board = new Uint8Array(25).fill(1);
  const res = solveLightsOutGF2(5, 5, board);
  assert.equal(res.solvable, true);
  assert.equal(res.rank, 23);
  assert.equal(res.nullity, 2);
  assert.equal(res.minWeight, 15);
  assert.equal(res.exactMinWeight, true);
  assert.equal(applyMoves(5, 5, board, res.solution).reduce((a, b) => a + b, 0), 0);
});

test("non-square 2x3 board and unsolvable 5x5 board handled cleanly", () => {
  const res23 = solveLightsOutGF2(2, 3, new Uint8Array(6).fill(1));
  assert.equal(res23.solvable, true);
  assert.equal(res23.minWeight, 2);
  // Single corner light on 5x5 is unsolvable (not orthogonal to quiet patterns)
  const unsolv = new Uint8Array(25);
  unsolv[0] = 1;
  assert.equal(solveLightsOutGF2(5, 5, unsolv).solvable, false);
  assert.throws(() => applyMoves(2, 3, new Uint8Array(2), new Uint8Array(6)));
});

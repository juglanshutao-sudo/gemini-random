import test from "node:test";
import assert from "node:assert/strict";
import { solveLightsOutGF2, applyMoves } from "../src/lights_out_gf2.js";

test("5x5 all-on board has rank 23, nullity 2, and exact min-weight solution 15", () => {
  const board = new Uint8Array(25).fill(1);
  const res = solveLightsOutGF2(5, 5, board);
  assert.equal(res.solvable, true);
  assert.equal(res.rank, 23);
  assert.equal(res.nullity, 2);
  assert.equal(res.minWeight, 15);
  const after = applyMoves(5, 5, board, res.solution);
  assert.equal(after.reduce((a, b) => a + b, 0), 0);
});

test("quiet patterns leave board invariant", () => {
  const board = new Uint8Array(25);
  const res = solveLightsOutGF2(5, 5, board);
  assert.equal(res.nullspace.length, 2);
  for (const qp of res.nullspace) {
    const after = applyMoves(5, 5, board, qp);
    assert.equal(after.reduce((a, b) => a + b, 0), 0);
  }
});

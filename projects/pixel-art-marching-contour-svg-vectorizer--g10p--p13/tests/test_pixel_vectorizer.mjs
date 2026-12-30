import test from "node:test";
import assert from "node:assert/strict";
import { traceColorContours, pixelGridToSvg } from "../src/pixel_vectorizer.js";

test("diagonal pinch splits cleanly into 2 simple 4-vertex loops (no figure-8)", () => {
  const C = "#22c55e";
  const grid = [[C, null], [null, C]];
  const loops = traceColorContours(grid, C);
  assert.equal(loops.length, 2);
  assert.equal(loops[0].length, 4);
  assert.equal(loops[1].length, 4);
});

test("donut with hole and ragged grid rejection", () => {
  const C = "#38bdf8";
  const donut = [[C, C, C], [C, null, C], [C, C, C]];
  assert.equal(traceColorContours(donut, C).length, 2);
  assert.throws(() => traceColorContours([[C, C], [C]], C));
  assert.ok(pixelGridToSvg(donut, { scale: 10 }).includes('viewBox="0 0 30 30"'));
});

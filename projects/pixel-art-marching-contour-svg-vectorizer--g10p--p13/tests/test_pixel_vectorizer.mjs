import test from "node:test";
import assert from "node:assert/strict";
import { traceColorContours, pixelGridToSvg } from "../src/pixel_vectorizer.js";

test("3x3 solid square simplifies to exactly 4 vertices", () => {
  const C = "#22c55e";
  const grid = [[C, C, C], [C, C, C], [C, C, C]];
  const loops = traceColorContours(grid, C);
  assert.equal(loops.length, 1);
  assert.equal(loops[0].length, 4);
  const svg = pixelGridToSvg(grid, { scale: 10 });
  assert.ok(svg.includes('viewBox="0 0 30 30"'));
});

test("donut with hole produces 2 closed loops (outer + inner hole)", () => {
  const C = "#38bdf8";
  const grid = [
    [C, C, C],
    [C, null, C],
    [C, C, C],
  ];
  const loops = traceColorContours(grid, C);
  assert.equal(loops.length, 2);
});

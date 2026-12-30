import test from "node:test";
import assert from "node:assert/strict";
import { generateMultiscaleTiles, tilesToSvg } from "../src/truchet.js";

test("multiscale tiles partition area and emit exact sweep-flag=1 on bottom-right arc", () => {
  const size = 480;
  const tiles = generateMultiscaleTiles({ size, maxDepth: 3, splitProb: 0.6, seed: 123 });
  assert.equal(tiles.reduce((s, t) => s + t.s * t.s, 0), size * size);
  const single = [{ x: 0, y: 0, s: 100, depth: 0, orientation: 0 }];
  const svg = tilesToSvg(single, { size: 100, stroke: 'red" onload=alert(1)' });
  assert.ok(!svg.includes("onload"));
  assert.ok(svg.includes("M 50 100 A 50 50 0 0 1 100 50"), svg);
});

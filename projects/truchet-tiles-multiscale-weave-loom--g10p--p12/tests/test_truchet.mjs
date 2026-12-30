import test from "node:test";
import assert from "node:assert/strict";
import { generateMultiscaleTiles, tilesToSvg } from "../src/truchet.js";

test("multiscale tiles partition exact square area with zero gaps", () => {
  const size = 480;
  const tiles = generateMultiscaleTiles({ size, maxDepth: 3, splitProb: 0.6, seed: 123 });
  const totalArea = tiles.reduce((s, t) => s + t.s * t.s, 0);
  assert.equal(totalArea, size * size);
  const svg = tilesToSvg(tiles, { size, stroke: "red\" onload=alert(1)" });
  assert.ok(!svg.includes("onload"));
  assert.ok(svg.startsWith("<svg "));
});

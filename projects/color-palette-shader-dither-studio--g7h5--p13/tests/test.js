const assert = require("assert");
const { bayerDither, floydSteinbergDither, atkinsonDither } = require("../src/dither_core.js");
const W = 32, H = 32, mid = new Uint8Array(W * H).fill(128);
const mean = a => a.reduce((s, v) => s + v, 0) / a.length;
for (const fn of [bayerDither, floydSteinbergDither, atkinsonDither]) {
  const out = fn(mid, W, H);
  assert(out.every(v => v === 0 || v === 255));
  assert.deepStrictEqual(Array.from(fn(new Uint8Array([0]), 1, 1)), [0]);
  assert.deepStrictEqual(Array.from(fn(new Uint8Array([255]), 1, 1)), [255]);
  assert.throws(() => fn(mid, 0, 10), RangeError);
}
assert(Math.abs(mean(floydSteinbergDither(mid, W, H)) - 128) < 5);
console.log("P13 Dither V2 PASS");

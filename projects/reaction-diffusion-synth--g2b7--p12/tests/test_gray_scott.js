const assert = require('assert');
const eng = require('../src/gray_scott.js');

const grid = new eng.GrayScottGrid(48, 48);
for (let i = 0; i < 60; i++) grid.step(1.0);
for (let i = 0; i < grid.v.length; i++) {
  assert(Number.isFinite(grid.u[i]) && grid.u[i] >= 0 && grid.u[i] <= 1);
  assert(Number.isFinite(grid.v[i]) && grid.v[i] >= 0 && grid.v[i] <= 1);
}
const feat = grid.computeAudioFeatures();
assert(feat.meanV > 0.005, 'Pattern should grow rather than stalling');
assert(feat.entropyBits > 0.1, 'Spatial entropy should be positive');
console.log('P12 Gray-Scott tests PASS');

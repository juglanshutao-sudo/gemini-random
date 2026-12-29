const assert = require('assert');
const { StippleStudio } = require('../src/lloyd_engine.js');

// 1. Zero-weight region must never produce NaN
const halfWhite = (x, y) => (x < 40 ? 1.0 : 0.0);
const st = new StippleStudio(100, 100, halfWhite, 30, 7);
const e0 = st.relaxStep(1.3, 2).energy;
let eLast = e0;
for (let i = 0; i < 6; i++) eLast = st.relaxStep(1.3, 2).energy;
for (let i = 0; i < st.points.length; i++) {
  assert.ok(Number.isFinite(st.points[i]), 'All stipple coordinates must stay finite');
}
assert.ok(eLast < e0, 'Lloyd relaxation must reduce quantization energy');

// 2. Valid SVG export
const svg = st.toSVG(2.0);
assert.ok(svg.startsWith('<svg') && svg.includes('<circle') && svg.endsWith('</svg>'));
console.log('P13 lloyd_engine tests PASSED');

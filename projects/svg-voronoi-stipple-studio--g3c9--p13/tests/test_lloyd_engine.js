const assert = require('assert');
const { StippleStudio } = require('../src/lloyd_engine.js');

const halfWhite = (x, y) => (x < 40 ? 1.0 : 0.0);
const st = new StippleStudio(100, 100, halfWhite, 15, 7);
st.points[0] = 95; st.points[1] = 95;
const r1 = st.relaxStep(1.2, 2);
// 1. Stranded stipple rescued into x < 40
assert.ok(st.points[0] < 42, 'Stranded whitespace stipple must migrate into non-zero density region');
// 2. Post-step energy matches computeEnergy
assert.strictEqual(r1.energy, st.computeEnergy(2));
// 3. Invalid stride <= 0 or NaN must not hang
st.relaxStep(1.0, 0);
st.relaxStep(1.0, -3);
st.relaxStep(1.0, NaN);
console.log('P13 V2 lloyd_engine tests PASSED');

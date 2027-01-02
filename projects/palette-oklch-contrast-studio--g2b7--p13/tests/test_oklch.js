const assert = require('assert');
const st = require('../src/oklch_apca.js');

const ramp = st.generateRamp(235, 0.18);
assert.strictEqual(ramp.length, 10);
assert(st.wcagContrast([0, 0, 0], [255, 255, 255]) > 20.9, 'Black on white WCAG ~21:1');

// APCA polarity asymmetry check: dark-on-light positive, light-on-dark negative
const lcPos = st.apcaContrast([0, 0, 0], [255, 255, 255]);
const lcNeg = st.apcaContrast([255, 255, 255], [0, 0, 0]);
assert(lcPos > 100, 'Black on white APCA Lc > +100');
assert(lcNeg < -100, 'White on black APCA Lc < -100');
assert(Math.abs(lcPos) !== Math.abs(lcNeg), 'APCA polarity must be asymmetric');
const css = st.exportCssTokens('brand', ramp);
assert(css.includes('--brand-500:'));
console.log('P13 OKLCH/APCA tests PASS');

const assert = require('assert');
const { evalCubic, evalCurvature, HistoryStack, glyphToSvg } = require('../src/bezier_core.js');
// Midpoint of symmetric arc & non-zero curvature
const pt = evalCubic([0,0],[0,100],[100,100],[100,0], 0.5);
assert(Math.abs(pt[0]-50) < 1e-6 && Math.abs(pt[1]-75) < 1e-6);
const { kappa } = evalCurvature([0,0],[0,100],[100,100],[100,0], 0.5);
assert(Math.abs(kappa) > 1e-4, 'Curvature should be non-zero on curved arc');
const h = new HistoryStack([{x:1}]); h.push([{x:2}]);
assert.strictEqual(h.undo()[0].x, 1);
assert.strictEqual(h.redo()[0].x, 2);
const svg = glyphToSvg([{x:0,y:0,inX:0,inY:0,outX:10,outY:0},{x:20,y:20,inX:20,inY:10,outX:20,outY:20}]);
assert(svg.includes('<path d="M 0.0 0.0 C'));
console.log('P13 bezier_core tests PASSED');

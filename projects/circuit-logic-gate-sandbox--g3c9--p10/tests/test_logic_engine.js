const assert = require('assert');
const { Circuit, PUZZLES } = require('../src/logic_engine.js');

// 1. Half-adder verification
const ha = new Circuit();
ha.addNode('A', 'INPUT'); ha.addNode('B', 'INPUT');
ha.addNode('G1', 'XOR'); ha.addNode('G2', 'AND');
ha.addNode('SUM', 'OUTPUT'); ha.addNode('CARRY', 'OUTPUT');
ha.connect('A', 'G1', 0); ha.connect('B', 'G1', 1);
ha.connect('A', 'G2', 0); ha.connect('B', 'G2', 1);
ha.connect('G1', 'SUM', 0); ha.connect('G2', 'CARRY', 0);
const pHa = PUZZLES.find(p => p.id === 'half_adder');
const ver = ha.verifyTruthTable(pHa.inputs, pHa.outputs, pHa.fn);
assert.strictEqual(ver.passed, true, 'Half-adder truth table must pass');

// 2. Ring oscillator detection (3-NOT feedback loop)
const osc = new Circuit();
osc.addNode('N1', 'NOT'); osc.addNode('N2', 'NOT'); osc.addNode('N3', 'NOT');
osc.connect('N1', 'N2', 0); osc.connect('N2', 'N3', 0); osc.connect('N3', 'N1', 0);
osc.nodes.get('N1').value = 1;
const resOsc = osc.simulate(32);
assert.strictEqual(resOsc.settled, false, 'Zero-delay 3-NOT ring must report oscillation');
assert.ok(resOsc.oscillatingNodes.length > 0, 'Must identify oscillating nodes');

// 3. Unconnected floating input yields 'X'
const flt = new Circuit();
flt.addNode('G', 'NOT'); flt.addNode('Y', 'OUTPUT');
flt.connect('G', 'Y', 0);
const resFlt = flt.simulate();
assert.strictEqual(resFlt.outputs.Y, 'X');

console.log('P10 logic_engine tests PASSED');

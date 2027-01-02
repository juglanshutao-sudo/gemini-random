const assert = require('assert');
const { Circuit, PUZZLES } = require('../src/logic_engine.js');

// 1. Default-'X' ring oscillator must be detected WITHOUT manual .value=1 seeding
const osc = new Circuit();
osc.addNode('N1', 'NOT'); osc.addNode('N2', 'NOT'); osc.addNode('N3', 'NOT');
osc.connect('N1', 'N2', 0); osc.connect('N2', 'N3', 0); osc.connect('N3', 'N1', 0);
const resOsc = osc.simulate(32);
assert.strictEqual(resOsc.settled, false);
assert.deepStrictEqual(resOsc.oscillatingNodes.sort(), ['N1', 'N2', 'N3']);

// 2. Multi-driver bus contention resolves to 'X' and records contentionPins
const bus = new Circuit();
bus.addNode('I0', 'INPUT', 0, 0, 0); bus.addNode('I1', 'INPUT', 0, 0, 1);
bus.addNode('Y', 'OUTPUT');
bus.connect('I0', 'Y', 0); bus.connect('I1', 'Y', 0);
const resBus = bus.simulate();
assert.strictEqual(resBus.outputs.Y, 'X');
assert.strictEqual(resBus.contentionPins.length, 1);

// 3. DLATCH defaults to 0 when enable=0 after construction
const dl = new Circuit();
dl.addNode('D', 'INPUT', 0, 0, 0); dl.addNode('EN', 'INPUT', 0, 0, 0);
dl.addNode('L', 'DLATCH'); dl.addNode('Q', 'OUTPUT');
dl.connect('D', 'L', 0); dl.connect('EN', 'L', 1); dl.connect('L', 'Q', 0);
assert.strictEqual(dl.simulate().outputs.Q, 0);

console.log('P10 V2 logic_engine tests PASSED');

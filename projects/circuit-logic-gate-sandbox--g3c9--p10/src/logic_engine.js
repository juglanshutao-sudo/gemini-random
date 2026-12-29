// Digital Logic Circuit Simulator Engine (3-value logic: 0, 1, 'X' + bounded delta-cycle oscillation detection)
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.LogicEngine = factory();
  }
}(typeof self !== 'undefined' ? self : this, function () {
  function evalGate(type, inputs, prevState) {
    const a = inputs[0] === undefined ? 'X' : inputs[0];
    const b = inputs[1] === undefined ? 'X' : inputs[1];
    const c = inputs[2] === undefined ? 'X' : inputs[2];
    switch (type) {
      case 'INPUT': return prevState === 1 ? 1 : (prevState === 0 ? 0 : 0);
      case 'OUTPUT': return a;
      case 'NOT': return a === 'X' ? 'X' : (a ? 0 : 1);
      case 'AND':
        if (a === 0 || b === 0) return 0;
        if (a === 1 && b === 1) return 1;
        return 'X';
      case 'OR':
        if (a === 1 || b === 1) return 1;
        if (a === 0 && b === 0) return 0;
        return 'X';
      case 'NAND': {
        const v = evalGate('AND', [a, b]);
        return v === 'X' ? 'X' : (v ? 0 : 1);
      }
      case 'NOR': {
        const v = evalGate('OR', [a, b]);
        return v === 'X' ? 'X' : (v ? 0 : 1);
      }
      case 'XOR':
        if (a === 'X' || b === 'X') return 'X';
        return a !== b ? 1 : 0;
      case 'MUX2':
        // inputs: [d0, d1, sel]
        if (c === 0) return a;
        if (c === 1) return b;
        if (a === b) return a;
        return 'X';
      case 'DLATCH':
        // inputs: [d, enable]
        if (b === 1) return a;
        if (b === 0) return prevState === undefined ? 0 : prevState;
        return 'X';
      default:
        throw new Error('Unknown gate type: ' + type);
    }
  }

  class Circuit {
    constructor() {
      this.nodes = new Map(); // id -> {id, type, value, x, y}
      this.wires = []; // {from, to, pin}
    }
    addNode(id, type, x = 0, y = 0, initialValue = 0) {
      this.nodes.set(id, { id, type, value: type === 'INPUT' ? initialValue : 'X', x, y });
    }
    connect(fromId, toId, pin = 0) {
      this.wires.push({ from: fromId, to: toId, pin });
    }
    setInput(id, val) {
      const n = this.nodes.get(id);
      if (n && n.type === 'INPUT') n.value = val ? 1 : 0;
    }
    simulate(maxDelta = 64) {
      let delta = 0;
      let changed = true;
      const oscillating = new Set();
      while (changed && delta < maxDelta) {
        changed = false;
        delta++;
        const nextVals = new Map();
        for (const [id, node] of this.nodes.entries()) {
          if (node.type === 'INPUT') {
            nextVals.set(id, node.value);
            continue;
          }
          const inPins = [];
          for (const w of this.wires) {
            if (w.to === id) {
              const src = this.nodes.get(w.from);
              inPins[w.pin] = src ? src.value : 'X';
            }
          }
          const nv = evalGate(node.type, inPins, node.value);
          nextVals.set(id, nv);
          if (nv !== node.value) {
            changed = true;
            if (delta > maxDelta - 6) oscillating.add(id);
          }
        }
        for (const [id, nv] of nextVals.entries()) {
          this.nodes.get(id).value = nv;
        }
      }
      return {
        settled: !changed,
        deltas: delta,
        oscillatingNodes: Array.from(oscillating),
        outputs: Object.fromEntries(
          Array.from(this.nodes.values())
            .filter(n => n.type === 'OUTPUT')
            .map(n => [n.id, n.value])
        )
      };
    }
    verifyTruthTable(inputIds, outputIds, expectedFn) {
      const rows = 1 << inputIds.length;
      const failures = [];
      for (let mask = 0; mask < rows; mask++) {
        const vec = inputIds.map((_, i) => (mask >> (inputIds.length - 1 - i)) & 1);
        inputIds.forEach((id, i) => this.setInput(id, vec[i]));
        const res = this.simulate();
        const exp = expectedFn(vec);
        const got = outputIds.map(id => res.outputs[id]);
        if (!res.settled || exp.some((v, i) => v !== got[i])) {
          failures.push({ inputs: vec, expected: exp, got, settled: res.settled });
        }
      }
      return { passed: failures.length === 0, totalRows: rows, failures };
    }
  }

  const PUZZLES = [
    { id: 'not', title: '1. Signal Inverter', inputs: ['A'], outputs: ['Y'], fn: ([a]) => [a ? 0 : 1] },
    { id: 'xor_nand', title: '2. XOR from NANDs', inputs: ['A', 'B'], outputs: ['Y'], fn: ([a, b]) => [a ^ b] },
    { id: 'mux2', title: '3. 2:1 Multiplexer', inputs: ['D0', 'D1', 'S'], outputs: ['Y'], fn: ([d0, d1, s]) => [s ? d1 : d0] },
    { id: 'half_adder', title: '4. Half Adder', inputs: ['A', 'B'], outputs: ['SUM', 'CARRY'], fn: ([a, b]) => [a ^ b, a & b] },
    { id: 'majority3', title: '5. 3-Bit Majority Voter', inputs: ['A', 'B', 'C'], outputs: ['Y'], fn: ([a, b, c]) => [(a + b + c) >= 2 ? 1 : 0] },
  ];

  return { evalGate, Circuit, PUZZLES };
}));

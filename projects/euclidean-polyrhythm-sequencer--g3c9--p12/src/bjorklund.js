// Bjorklund Euclidean Rhythm Algorithm (V2) + Safe Iterative LCM
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.Bjorklund = factory();
  }
}(typeof self !== 'undefined' ? self : this, function () {
  function bjorklund(pulses, steps, rotation = 0) {
    const n = Math.max(1, Math.floor(Number.isFinite(steps) ? steps : 1));
    const k = Math.max(0, Math.min(n, Math.floor(Number.isFinite(pulses) ? pulses : 0)));
    let pattern;
    if (k === 0) pattern = Array(n).fill(0);
    else if (k === n) pattern = Array(n).fill(1);
    else {
      let groups = [];
      for (let i = 0; i < k; i++) groups.push([1]);
      for (let i = 0; i < n - k; i++) groups.push([0]);
      let numOnes = k, numZeros = n - k;
      while (numZeros > 1) {
        const minCount = Math.min(numOnes, numZeros);
        for (let i = 0; i < minCount; i++) groups[i] = groups[i].concat(groups.pop());
        if (numOnes > numZeros) { const rem = numOnes - numZeros; numOnes = numZeros; numZeros = rem; }
        else { numZeros = numZeros - numOnes; }
      }
      pattern = groups.flat();
    }
    const r = Number.isFinite(rotation) ? Math.floor(rotation) : 0;
    const rot = ((r % n) + n) % n;
    return rot === 0 ? pattern : pattern.map((_, i) => pattern[(i - rot + n) % n]);
  }

  function gcd(a, b) {
    let x = Math.abs(Math.floor(a)), y = Math.abs(Math.floor(b));
    while (y !== 0) { const t = y; y = x % y; x = t; }
    return x || 1;
  }
  function lcm(a, b) {
    const x = Math.max(1, Math.floor(Number.isFinite(a) ? a : 1));
    const y = Math.max(1, Math.floor(Number.isFinite(b) ? b : 1));
    return (x / gcd(x, y)) * y;
  }
  function polyrhythmCycle(stepCounts) {
    if (!Array.isArray(stepCounts) || stepCounts.length === 0) return 1;
    return stepCounts.reduce((acc, s) => lcm(acc, s), 1);
  }

  return { bjorklund, polyrhythmCycle };
}));

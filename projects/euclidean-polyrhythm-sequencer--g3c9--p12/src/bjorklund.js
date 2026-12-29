// Bjorklund Euclidean Rhythm Algorithm (Toussaint 2005) + Polyrhythm LCM helpers
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.Bjorklund = factory();
  }
}(typeof self !== 'undefined' ? self : this, function () {
  function bjorklund(pulses, steps, rotation = 0) {
    const n = Math.max(1, Math.floor(steps));
    const k = Math.max(0, Math.min(n, Math.floor(pulses)));
    let pattern;
    if (k === 0) {
      pattern = Array(n).fill(0);
    } else if (k === n) {
      pattern = Array(n).fill(1);
    } else {
      let groups = [];
      for (let i = 0; i < k; i++) groups.push([1]);
      for (let i = 0; i < n - k; i++) groups.push([0]);
      let numOnes = k;
      let numZeros = n - k;
      while (numZeros > 1) {
        const minCount = Math.min(numOnes, numZeros);
        for (let i = 0; i < minCount; i++) {
          groups[i] = groups[i].concat(groups.pop());
        }
        if (numOnes > numZeros) {
          const rem = numOnes - numZeros;
          numOnes = numZeros;
          numZeros = rem;
        } else {
          numZeros = numZeros - numOnes;
        }
      }
      pattern = groups.flat();
    }
    const rot = ((Math.floor(rotation) % n) + n) % n;
    if (rot === 0) return pattern;
    return pattern.map((_, i) => pattern[(i - rot + n) % n]);
  }

  function gcd(a, b) { return b === 0 ? a : gcd(b, a % b); }
  function lcm(a, b) { return Math.abs(a * b) / gcd(a, b); }
  function polyrhythmCycle(stepCounts) {
    return stepCounts.reduce((acc, s) => lcm(acc, Math.max(1, s)), 1);
  }

  return { bjorklund, polyrhythmCycle };
}));

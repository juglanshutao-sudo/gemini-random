// Deterministic Seeded PRNG + Kuramoto Coupled Phase Oscillator Engine
function mulberry32(seed) {
  let a = seed >>> 0;
  return function() {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function createLoom(n = 12, seed = 2026) {
  const rng = mulberry32(seed);
  const phases = [], omegas = [];
  for (let i = 0; i < n; i++) {
    phases.push(rng() * Math.PI * 2);
    omegas.push(1.4 + i * 0.14); // Polyrhythmic natural frequencies
  }
  return { n, seed, phases, omegas };
}

function stepKuramoto(loom, dt, K) {
  const { n, phases, omegas } = loom;
  const next = new Array(n);
  const crossed = [];
  for (let i = 0; i < n; i++) {
    let sumSin = 0;
    for (let j = 0; j < n; j++) sumSin += Math.sin(phases[j] - phases[i]);
    const dth = omegas[i] + (K / n) * sumSin;
    const prev = phases[i];
    const cur = prev + dth * dt;
    if (Math.floor(prev / (2 * Math.PI)) < Math.floor(cur / (2 * Math.PI))) crossed.push(i);
    next[i] = cur;
  }
  loom.phases = next;
  return crossed;
}

function orderParameterR(phases) {
  let cx = 0, cy = 0;
  for (const th of phases) { cx += Math.cos(th); cy += Math.sin(th); }
  return Math.hypot(cx, cy) / phases.length;
}

if (typeof module !== 'undefined') module.exports = { createLoom, stepKuramoto, orderParameterR };

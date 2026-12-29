// Deterministic Seeded PRNG + RK4 Kuramoto Coupled Phase Oscillator Engine (V3)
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
    omegas.push(1.4 + i * 0.14);
  }
  return { n, seed, phases, omegas };
}

function kuramotoDeriv(phases, omegas, K) {
  const n = phases.length;
  const d = new Array(n);
  for (let i = 0; i < n; i++) {
    let s = 0;
    for (let j = 0; j < n; j++) s += Math.sin(phases[j] - phases[i]);
    d[i] = omegas[i] + (K / n) * s;
  }
  return d;
}

function stepKuramoto(loom, dt, K) {
  const { n, phases, omegas } = loom;
  const k1 = kuramotoDeriv(phases, omegas, K);
  const p2 = phases.map((p, i) => p + 0.5 * dt * k1[i]);
  const k2 = kuramotoDeriv(p2, omegas, K);
  const p3 = phases.map((p, i) => p + 0.5 * dt * k2[i]);
  const k3 = kuramotoDeriv(p3, omegas, K);
  const p4 = phases.map((p, i) => p + dt * k3[i]);
  const k4 = kuramotoDeriv(p4, omegas, K);
  const TAU = Math.PI * 2;
  const crossed = [];
  for (let i = 0; i < n; i++) {
    const raw = phases[i] + (dt / 6) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]);
    if (raw >= TAU) crossed.push(i);
    phases[i] = ((raw % TAU) + TAU) % TAU;
  }
  return crossed;
}

function orderParameter(phases) {
  let cx = 0, cy = 0;
  for (const th of phases) { cx += Math.cos(th); cy += Math.sin(th); }
  return Math.hypot(cx, cy) / Math.max(phases.length, 1);
}

const orderParameterR = orderParameter;
if (typeof module !== "undefined") {
  module.exports = { mulberry32, createLoom, stepKuramoto, orderParameter, orderParameterR };
}

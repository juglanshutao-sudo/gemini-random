'use strict';

function cubicBezier(x1, y1, x2, y2) {
  const cx1 = Math.max(0, Math.min(1, x1));
  const cx2 = Math.max(0, Math.min(1, x2));
  const ax = 3 * cx1 - 3 * cx2 + 1, bx = 3 * cx2 - 6 * cx1, cx = 3 * cx1;
  const ay = 3 * y1 - 3 * y2 + 1, by = 3 * y2 - 6 * y1, cy = 3 * y1;
  const sampleX = t => ((ax * t + bx) * t + cx) * t;
  const sampleY = t => ((ay * t + by) * t + cy) * t;
  const slopeX = t => (3 * ax * t + 2 * bx) * t + cx;

  return function evalX(x) {
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    let t = x;
    for (let i = 0; i < 6; i++) {
      const sl = slopeX(t);
      if (Math.abs(sl) < 1e-6) break;
      t = Math.max(0, Math.min(1, t - (sampleX(t) - x) / sl));
    }
    if (Math.abs(sampleX(t) - x) > 1e-5) {
      let lo = 0, hi = 1;
      for (let i = 0; i < 24; i++) {
        t = 0.5 * (lo + hi);
        if (sampleX(t) < x) lo = t; else hi = t;
      }
    }
    return sampleY(t);
  };
}

function simulateSpring({ stiffness = 180, damping = 18, mass = 1, dt = 1 / 120, maxTime = 3.0, restEps = 1e-3 } = {}) {
  if (!Number.isFinite(stiffness) || stiffness <= 0) throw new RangeError('stiffness must be finite > 0');
  if (!Number.isFinite(damping) || damping < 0) throw new RangeError('damping must be finite >= 0');
  if (!Number.isFinite(mass) || mass <= 0) throw new RangeError('mass must be finite > 0');
  if (!Number.isFinite(dt) || dt <= 0) throw new RangeError('dt must be finite > 0');
  if (!Number.isFinite(maxTime) || maxTime < 0) throw new RangeError('maxTime must be finite >= 0');

  const points = [];
  let x = 0, v = 0, t = 0, maxVal = 0, settleTime = maxTime;
  const accel = (pos, vel) => (-stiffness * (pos - 1) - damping * vel) / mass;
  const maxSteps = Math.min(100000, Math.ceil(maxTime / dt) + 2);

  for (let step = 0; step < maxSteps && t <= maxTime + 1e-12; step++) {
    points.push({ t, x, v });
    if (x > maxVal) maxVal = x;
    if (t > 0.05 && Math.abs(x - 1) < restEps && Math.abs(v) < restEps) {
      settleTime = t;
      break;
    }
    const k1x = v, k1v = accel(x, v);
    const k2x = v + 0.5 * dt * k1v, k2v = accel(x + 0.5 * dt * k1x, v + 0.5 * dt * k1v);
    const k3x = v + 0.5 * dt * k2v, k3v = accel(x + 0.5 * dt * k2x, v + 0.5 * dt * k2v);
    const k4x = v + dt * k3v, k4v = accel(x + dt * k3x, v + dt * k3v);
    x += (dt / 6) * (k1x + 2 * k2x + 2 * k3x + k4x);
    v += (dt / 6) * (k1v + 2 * k2v + 2 * k3v + k4v);
    t += dt;
  }
  const zeta = damping / (2 * Math.sqrt(stiffness * mass));
  return { points, overshootPct: Math.max(0, (maxVal - 1) * 100), settleTime, dampingRatio: zeta };
}

if (typeof module !== 'undefined') {
  module.exports = { cubicBezier, simulateSpring };
}

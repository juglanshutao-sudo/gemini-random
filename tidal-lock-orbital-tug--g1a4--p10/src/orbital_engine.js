// RK4 Orbital Mechanics + Hohmann Transfer Predictor + Magnetic Tether Coupling
const MU = 180000;

function accel(x, y, mu = MU) {
  const r2 = x * x + y * y;
  const r = Math.sqrt(r2);
  const inv = -mu / (r2 * r + 1e-6);
  return [x * inv, y * inv];
}

function rk4Step(s, dt, mu = MU) {
  const deriv = ([x, y, vx, vy]) => { const [ax, ay] = accel(x, y, mu); return [vx, vy, ax, ay]; };
  const k1 = deriv(s);
  const k2 = deriv(s.map((v, i) => v + 0.5 * dt * k1[i]));
  const k3 = deriv(s.map((v, i) => v + 0.5 * dt * k2[i]));
  const k4 = deriv(s.map((v, i) => v + dt * k3[i]));
  return s.map((v, i) => v + (dt / 6) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]));
}

function orbitalElements(s, mu = MU) {
  const [x, y, vx, vy] = s;
  const r = Math.hypot(x, y);
  const v2 = vx * vx + vy * vy;
  const eps = 0.5 * v2 - mu / r;
  const h = x * vy - y * vx;
  const a = Math.abs(eps) < 1e-6 ? 1e9 : -mu / (2 * eps);
  const e = Math.sqrt(Math.max(0, 1 + (2 * eps * h * h) / (mu * mu)));
  return { r, v: Math.sqrt(v2), eps, h, a, e, rp: a * (1 - e), ra: a * (1 + e) };
}

function hohmannDeltaV(r1, r2, mu = MU) {
  const v1 = Math.sqrt(mu / r1);
  const vt1 = Math.sqrt(mu * (2 / r1 - 2 / (r1 + r2)));
  const vt2 = Math.sqrt(mu * (2 / r2 - 2 / (r1 + r2)));
  const v2 = Math.sqrt(mu / r2);
  return { dv1: Math.abs(vt1 - v1), dv2: Math.abs(v2 - vt2), total: Math.abs(vt1 - v1) + Math.abs(v2 - vt2) };
}

function predictArc(s, dt = 0.04, steps = 220, mu = MU) {
  let cur = s.slice();
  const pts = [[cur[0], cur[1]]];
  for (let i = 0; i < steps; i++) {
    cur = rk4Step(cur, dt, mu);
    if (Math.hypot(cur[0], cur[1]) < 42) break;
    pts.push([cur[0], cur[1]]);
  }
  return pts;
}

function tetherVelocityImpulse(tug, pay, alpha = 0.06, mTug = 1.0, mPay = 1.0) {
  const dvx = (pay[2] - tug[2]) * alpha;
  const dvy = (pay[3] - tug[3]) * alpha;
  const tot = mTug + mPay;
  tug[2] += dvx * (mPay / tot); tug[3] += dvy * (mPay / tot);
  pay[2] -= dvx * (mTug / tot); pay[3] -= dvy * (mTug / tot);
}

if (typeof module !== 'undefined') module.exports = { MU, rk4Step, orbitalElements, hohmannDeltaV, predictArc };

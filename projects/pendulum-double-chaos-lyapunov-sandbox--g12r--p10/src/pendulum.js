/**
 * Double Pendulum RK4 Integrator, Energy Conservation & Benettin Finite-Time Lyapunov Exponent.
 */
export function validateParams(params = {}) {
  const m1 = params.m1 ?? 1.0;
  const m2 = params.m2 ?? 1.0;
  const l1 = params.l1 ?? 1.0;
  const l2 = params.l2 ?? 1.0;
  const g = params.g ?? 9.81;
  if (!(m1 > 0 && m2 > 0 && l1 > 0 && l2 > 0 && g >= 0)) {
    throw new RangeError("Masses and lengths must be positive, gravity >= 0");
  }
  return { m1, m2, l1, l2, g };
}

export function derivatives(state, params = {}) {
  const { m1, m2, l1, l2, g } = validateParams(params);
  const [th1, w1, th2, w2] = state;
  const d = th1 - th2;
  const sinD = Math.sin(d);
  const cosD = Math.cos(d);
  const denom = 2 * m1 + m2 - m2 * Math.cos(2 * d);

  const a1 =
    (-g * (2 * m1 + m2) * Math.sin(th1) -
      m2 * g * Math.sin(th1 - 2 * th2) -
      2 * sinD * m2 * (w2 * w2 * l2 + w1 * w1 * l1 * cosD)) /
    (l1 * denom);

  const a2 =
    (2 *
      sinD *
      (w1 * w1 * l1 * (m1 + m2) +
        g * (m1 + m2) * Math.cos(th1) +
        w2 * w2 * l2 * m2 * cosD)) /
    (l2 * denom);

  return [w1, a1, w2, a2];
}

export function stepRK4(state, dt, params = {}) {
  if (!(dt > 0 && Number.isFinite(dt))) throw new RangeError("dt must be positive finite");
  const k1 = derivatives(state, params);
  const s2 = state.map((v, i) => v + 0.5 * dt * k1[i]);
  const k2 = derivatives(s2, params);
  const s3 = state.map((v, i) => v + 0.5 * dt * k2[i]);
  const k3 = derivatives(s3, params);
  const s4 = state.map((v, i) => v + dt * k3[i]);
  const k4 = derivatives(s4, params);
  return state.map((v, i) => v + (dt / 6) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]));
}

export function totalEnergy(state, params = {}) {
  const { m1, m2, l1, l2, g } = validateParams(params);
  const [th1, w1, th2, w2] = state;
  const T =
    0.5 * (m1 + m2) * l1 * l1 * w1 * w1 +
    0.5 * m2 * l2 * l2 * w2 * w2 +
    m2 * l1 * l2 * w1 * w2 * Math.cos(th1 - th2);
  const V = -(m1 + m2) * g * l1 * Math.cos(th1) - m2 * g * l2 * Math.cos(th2);
  return T + V;
}

function wrapAngle(a) {
  let x = (a + Math.PI) % (2 * Math.PI);
  if (x < 0) x += 2 * Math.PI;
  return x - Math.PI;
}

export function estimateLyapunov(initialState, dt = 0.005, steps = 2000, eps = 1e-6, params = {}, renormEvery = 20) {
  if (!(steps >= 10 && eps > 0 && renormEvery >= 1)) throw new RangeError("Invalid Lyapunov parameters");
  let s1 = [...initialState];
  let s2 = [initialState[0] + eps, initialState[1], initialState[2], initialState[3]];
  let sumLog = 0;
  let renormTime = 0;
  const effEvery = Math.min(renormEvery, steps);

  for (let i = 1; i <= steps; i++) {
    s1 = stepRK4(s1, dt, params);
    s2 = stepRK4(s2, dt, params);
    if (i % effEvery === 0 || i === steps) {
      const diff = [
        wrapAngle(s2[0] - s1[0]),
        s2[1] - s1[1],
        wrapAngle(s2[2] - s1[2]),
        s2[3] - s1[3],
      ];
      const dist = Math.hypot(...diff);
      if (dist > 0) {
        sumLog += Math.log(dist / eps);
        renormTime = i * dt;
        const scale = eps / dist;
        s2 = s1.map((v, idx) => v + diff[idx] * scale);
      }
    }
  }
  return renormTime > 0 ? sumLog / renormTime : 0;
}

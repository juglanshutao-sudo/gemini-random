// Double Pendulum Exact Lagrangian RK4 Integrator, Energy & Finite-Time Lyapunov Exponent
export function derivatives(state, params = {}) {
  const { m1 = 1, m2 = 1, l1 = 1, l2 = 1, g = 9.81 } = params;
  if (!(m1 > 0 && m2 > 0 && l1 > 0 && l2 > 0 && g >= 0)) {
    throw new RangeError("Physical parameters m1, m2, l1, l2 must be positive and g >= 0");
  }
  const [th1, w1, th2, w2] = state;
  const delta = th1 - th2;
  const sinD = Math.sin(delta);
  const cosD = Math.cos(delta);
  const denom = 2 * m1 + m2 - m2 * Math.cos(2 * delta);

  const dw1 = (
    -g * (2 * m1 + m2) * Math.sin(th1)
    - m2 * g * Math.sin(th1 - 2 * th2)
    - 2 * sinD * m2 * (w2 * w2 * l2 + w1 * w1 * l1 * cosD)
  ) / (l1 * denom);

  const dw2 = (
    2 * sinD * (
      w1 * w1 * l1 * (m1 + m2)
      + g * (m1 + m2) * Math.cos(th1)
      + w2 * w2 * l2 * m2 * cosD
    )
  ) / (l2 * denom);

  return [w1, dw1, w2, dw2];
}

export function stepRK4(state, dt, params = {}) {
  if (!(dt > 0)) throw new RangeError("dt must be positive");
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
  const { m1 = 1, m2 = 1, l1 = 1, l2 = 1, g = 9.81 } = params;
  const [th1, w1, th2, w2] = state;
  const T = 0.5 * (m1 + m2) * l1 * l1 * w1 * w1
    + 0.5 * m2 * l2 * l2 * w2 * w2
    + m2 * l1 * l2 * w1 * w2 * Math.cos(th1 - th2);
  const V = -(m1 + m2) * g * l1 * Math.cos(th1) - m2 * g * l2 * Math.cos(th2);
  return T + V;
}

export function estimateLyapunov(state0, dt = 0.005, steps = 1200, eps = 1e-6, params = {}) {
  if (!(eps > 0 && steps >= 10)) throw new RangeError("eps > 0 and steps >= 10 required");
  let a = state0.slice();
  let b = [state0[0] + eps, state0[1], state0[2], state0[3]];
  let sumLog = 0;
  const renormEvery = 20;
  let totalTime = 0;
  for (let i = 1; i <= steps; i++) {
    a = stepRK4(a, dt, params);
    b = stepRK4(b, dt, params);
    totalTime += dt;
    if (i % renormEvery === 0) {
      const diff = b.map((v, j) => v - a[j]);
      const dist = Math.hypot(...diff);
      if (dist > 0) {
        sumLog += Math.log(dist / eps);
        const scale = eps / dist;
        b = a.map((v, j) => v + diff[j] * scale);
      }
    }
  }
  return sumLog / totalTime;
}

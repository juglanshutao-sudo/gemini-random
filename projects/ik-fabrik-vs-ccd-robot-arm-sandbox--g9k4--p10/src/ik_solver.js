// 2D Multi-Joint Inverse Kinematics: FABRIK, CCD, and Damped Least Squares (Jacobian)

export function forwardKinematics(base, lengths, angles) {
  const pts = [{ x: base.x, y: base.y }];
  let accAngle = 0;
  let x = base.x, y = base.y;
  for (let i = 0; i < lengths.length; i++) {
    accAngle += angles[i];
    x += lengths[i] * Math.cos(accAngle);
    y += lengths[i] * Math.sin(accAngle);
    pts.push({ x, y });
  }
  return pts;
}

export function dist(a, b) {
  return Math.hypot(a.x - b.x, a.y - b.y);
}

export function solveFABRIK(base, lengths, target, maxIter = 25, tol = 1e-3) {
  if (!lengths.length || lengths.some(l => l <= 0 || !Number.isFinite(l))) {
    throw new Error("All link lengths must be finite positive numbers");
  }
  const n = lengths.length;
  const totalLen = lengths.reduce((a, b) => a + b, 0);
  // Initialize chain along +x
  const pts = [{ x: base.x, y: base.y }];
  for (let i = 0; i < n; i++) {
    pts.push({ x: pts[i].x + lengths[i], y: pts[i].y });
  }
  const dTarget = dist(base, target);
  if (dTarget >= totalLen) {
    const dirX = dTarget > 1e-12 ? (target.x - base.x) / dTarget : 1;
    const dirY = dTarget > 1e-12 ? (target.y - base.y) / dTarget : 0;
    for (let i = 0; i < n; i++) {
      pts[i + 1] = { x: pts[i].x + lengths[i] * dirX, y: pts[i].y + lengths[i] * dirY };
    }
    return { pts, iterations: 1, error: dist(pts[n], target) };
  }

  let iter = 0;
  while (iter < maxIter && dist(pts[n], target) > tol) {
    iter++;
    // Backward pass
    pts[n] = { x: target.x, y: target.y };
    for (let i = n - 1; i >= 0; i--) {
      const r = dist(pts[i + 1], pts[i]) || 1e-9;
      const lam = lengths[i] / r;
      pts[i] = {
        x: (1 - lam) * pts[i + 1].x + lam * pts[i].x,
        y: (1 - lam) * pts[i + 1].y + lam * pts[i].y,
      };
    }
    // Forward pass
    pts[0] = { x: base.x, y: base.y };
    for (let i = 0; i < n; i++) {
      const r = dist(pts[i + 1], pts[i]) || 1e-9;
      const lam = lengths[i] / r;
      pts[i + 1] = {
        x: (1 - lam) * pts[i].x + lam * pts[i + 1].x,
        y: (1 - lam) * pts[i].y + lam * pts[i + 1].y,
      };
    }
  }
  return { pts, iterations: iter, error: dist(pts[n], target) };
}

export function solveCCD(base, lengths, target, maxIter = 40, tol = 1e-3) {
  const n = lengths.length;
  const angles = new Array(n).fill(0.05);
  let pts = forwardKinematics(base, lengths, angles);
  let iter = 0;
  while (iter < maxIter && dist(pts[n], target) > tol) {
    iter++;
    for (let i = n - 1; i >= 0; i--) {
      pts = forwardKinematics(base, lengths, angles);
      const eff = pts[n];
      const joint = pts[i];
      const a1 = Math.atan2(eff.y - joint.y, eff.x - joint.x);
      const a2 = Math.atan2(target.y - joint.y, target.x - joint.x);
      let delta = a2 - a1;
      while (delta > Math.PI) delta -= 2 * Math.PI;
      while (delta < -Math.PI) delta += 2 * Math.PI;
      angles[i] += delta;
    }
    pts = forwardKinematics(base, lengths, angles);
  }
  return { pts, angles, iterations: iter, error: dist(pts[n], target) };
}

export function solveDLS(base, lengths, target, lambda = 0.25, maxIter = 60, tol = 1e-3) {
  const n = lengths.length;
  const angles = new Array(n).fill(0.1);
  let pts = forwardKinematics(base, lengths, angles);
  let iter = 0;
  while (iter < maxIter && dist(pts[n], target) > tol) {
    iter++;
    const eff = pts[n];
    const ex = target.x - eff.x;
    const ey = target.y - eff.y;
    // 2 x n Jacobian J
    const Jx = new Array(n), Jy = new Array(n);
    for (let i = 0; i < n; i++) {
      Jx[i] = -(eff.y - pts[i].y);
      Jy[i] = (eff.x - pts[i].x);
    }
    // Solve (J J^T + lambda^2 I) u = e  (2x2 system)
    let a = lambda * lambda, b = 0, d = lambda * lambda;
    for (let i = 0; i < n; i++) {
      a += Jx[i] * Jx[i];
      b += Jx[i] * Jy[i];
      d += Jy[i] * Jy[i];
    }
    const det = a * d - b * b;
    const ux = (d * ex - b * ey) / det;
    const uy = (-b * ex + a * ey) / det;
    for (let i = 0; i < n; i++) {
      const dTheta = Jx[i] * ux + Jy[i] * uy;
      angles[i] += Math.max(-0.5, Math.min(0.5, dTheta));
    }
    pts = forwardKinematics(base, lengths, angles);
  }
  return { pts, angles, iterations: iter, error: dist(pts[n], target) };
}

// 2D Multi-Joint Inverse Kinematics (V2): FABRIK, CCD, and Jacobian DLS

export function dist(a, b) {
  return Math.hypot(a.x - b.x, a.y - b.y);
}

function validateChain(base, lengths, target) {
  if (!base || !target || !Number.isFinite(base.x) || !Number.isFinite(base.y) || !Number.isFinite(target.x) || !Number.isFinite(target.y)) {
    throw new Error("base and target must have finite x, y");
  }
  if (!Array.isArray(lengths) || !lengths.length || lengths.some(l => !Number.isFinite(l) || l <= 0)) {
    throw new Error("All link lengths must be finite positive numbers");
  }
}

export function forwardKinematics(base, lengths, angles) {
  const pts = [{ x: base.x, y: base.y }];
  let accAngle = 0, x = base.x, y = base.y;
  for (let i = 0; i < lengths.length; i++) {
    accAngle += angles[i];
    x += lengths[i] * Math.cos(accAngle);
    y += lengths[i] * Math.sin(accAngle);
    pts.push({ x, y });
  }
  return pts;
}

function stepFrom(anchor, other, len, fallbackDir) {
  const dx = other.x - anchor.x, dy = other.y - anchor.y;
  const r = Math.hypot(dx, dy);
  if (r < 1e-9) {
    return { x: anchor.x + len * fallbackDir.x, y: anchor.y + len * fallbackDir.y };
  }
  const s = len / r;
  return { x: anchor.x + dx * s, y: anchor.y + dy * s };
}

export function solveFABRIK(base, lengths, target, maxIter = 30, tol = 1e-3) {
  validateChain(base, lengths, target);
  const n = lengths.length;
  const totalLen = lengths.reduce((a, b) => a + b, 0);
  const pts = [{ x: base.x, y: base.y }];
  for (let i = 0; i < n; i++) pts.push({ x: pts[i].x + lengths[i], y: pts[i].y });

  const dTarget = dist(base, target);
  if (dTarget >= totalLen) {
    const dirX = dTarget > 1e-12 ? (target.x - base.x) / dTarget : 1;
    const dirY = dTarget > 1e-12 ? (target.y - base.y) / dTarget : 0;
    for (let i = 0; i < n; i++) pts[i + 1] = { x: pts[i].x + lengths[i] * dirX, y: pts[i].y + lengths[i] * dirY };
    return { pts, iterations: 1, error: dist(pts[n], target) };
  }

  // Slight off-axis fallback prevents collinear fold collapse on -x targets
  const fb = { x: 0, y: 1 };
  let iter = 0;
  while (iter < maxIter && dist(pts[n], target) > tol) {
    iter++;
    pts[n] = { x: target.x, y: target.y };
    for (let i = n - 1; i >= 0; i--) pts[i] = stepFrom(pts[i + 1], pts[i], lengths[i], fb);
    pts[0] = { x: base.x, y: base.y };
    for (let i = 0; i < n; i++) pts[i + 1] = stepFrom(pts[i], pts[i + 1], lengths[i], fb);
  }
  return { pts, iterations: iter, error: dist(pts[n], target) };
}

export function solveCCD(base, lengths, target, maxIter = 40, tol = 1e-3) {
  validateChain(base, lengths, target);
  const n = lengths.length;
  const angles = new Array(n).fill(0.05);
  let pts = forwardKinematics(base, lengths, angles);
  let iter = 0;
  while (iter < maxIter && dist(pts[n], target) > tol) {
    iter++;
    for (let i = n - 1; i >= 0; i--) {
      pts = forwardKinematics(base, lengths, angles);
      const eff = pts[n], joint = pts[i];
      if (dist(eff, joint) < 1e-9 || dist(target, joint) < 1e-9) continue;
      let delta = Math.atan2(target.y - joint.y, target.x - joint.x) - Math.atan2(eff.y - joint.y, eff.x - joint.x);
      while (delta > Math.PI) delta -= 2 * Math.PI;
      while (delta < -Math.PI) delta += 2 * Math.PI;
      angles[i] += delta;
    }
    pts = forwardKinematics(base, lengths, angles);
  }
  return { pts, angles, iterations: iter, error: dist(pts[n], target) };
}

export function solveDLS(base, lengths, target, lambda = 0.25, maxIter = 60, tol = 1e-3) {
  validateChain(base, lengths, target);
  if (!Number.isFinite(lambda) || lambda <= 0) throw new Error("lambda must be finite positive");
  const n = lengths.length;
  const angles = new Array(n).fill(0.1);
  let pts = forwardKinematics(base, lengths, angles);
  let iter = 0;
  while (iter < maxIter && dist(pts[n], target) > tol) {
    iter++;
    const eff = pts[n];
    const ex = target.x - eff.x, ey = target.y - eff.y;
    const Jx = new Array(n), Jy = new Array(n);
    for (let i = 0; i < n; i++) {
      Jx[i] = -(eff.y - pts[i].y);
      Jy[i] = (eff.x - pts[i].x);
    }
    let a = lambda * lambda, b = 0, d = lambda * lambda;
    for (let i = 0; i < n; i++) {
      a += Jx[i] * Jx[i]; b += Jx[i] * Jy[i]; d += Jy[i] * Jy[i];
    }
    const det = a * d - b * b;
    if (Math.abs(det) < 1e-18) break;
    const ux = (d * ex - b * ey) / det, uy = (-b * ex + a * ey) / det;
    const dTheta = new Array(n);
    let maxAbs = 0;
    for (let i = 0; i < n; i++) {
      dTheta[i] = Jx[i] * ux + Jy[i] * uy;
      maxAbs = Math.max(maxAbs, Math.abs(dTheta[i]));
    }
    const scale = maxAbs > 0.5 ? 0.5 / maxAbs : 1.0; // Uniform direction-preserving scaling
    for (let i = 0; i < n; i++) angles[i] += dTheta[i] * scale;
    pts = forwardKinematics(base, lengths, angles);
  }
  return { pts, angles, iterations: iter, error: dist(pts[n], target) };
}

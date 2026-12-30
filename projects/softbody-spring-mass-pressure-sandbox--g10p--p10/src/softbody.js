/**
 * 2D Pressurized Soft-Body Physics Engine (Ideal Gas Law PV = nRT + Hooke Spring-Damper + Semi-Implicit Euler)
 */
export function createSoftRing({ cx = 300, cy = 200, radius = 70, n = 20, mass = 1.0 } = {}) {
  if (!Number.isInteger(n) || n < 3) throw new Error("n must be an integer >= 3");
  if (!(radius > 0) || !(mass > 0)) throw new Error("radius and mass must be positive");
  const pts = [];
  for (let i = 0; i < n; i++) {
    const a = (2 * Math.PI * i) / n;
    pts.push({ x: cx + radius * Math.cos(a), y: cy + radius * Math.sin(a), vx: 0, vy: 0, fx: 0, fy: 0, mass });
  }
  const restLen = 2 * radius * Math.sin(Math.PI / n);
  const restArea = computeSignedArea(pts);
  return { pts, restLen, restArea: Math.abs(restArea) };
}

export function computeSignedArea(pts) {
  let s = 0;
  const n = pts.length;
  for (let i = 0; i < n; i++) {
    const a = pts[i];
    const b = pts[(i + 1) % n];
    s += a.x * b.y - b.x * a.y;
  }
  return 0.5 * s;
}

export function stepSoftBody(body, {
  dt = 0.016,
  stiffness = 220,
  damping = 4.5,
  pressureK = 12000,
  gravity = 240,
  bounds = { minX: 10, maxX: 590, minY: 10, maxY: 390 },
} = {}) {
  const { pts, restLen } = body;
  const n = pts.length;
  for (const p of pts) {
    p.fx = 0;
    p.fy = gravity * p.mass;
  }
  // 1. Perimeter Hooke spring + damper forces
  for (let i = 0; i < n; i++) {
    const a = pts[i];
    const b = pts[(i + 1) % n];
    const dx = b.x - a.x;
    const dy = b.y - a.y;
    const dist = Math.hypot(dx, dy);
    if (dist < 1e-9) continue;
    const nx = dx / dist;
    const ny = dy / dist;
    const relV = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny;
    const fMag = stiffness * (dist - restLen) + damping * relV;
    a.fx += fMag * nx;
    a.fy += fMag * ny;
    b.fx -= fMag * nx;
    b.fy -= fMag * ny;
  }
  // 2. Ideal-gas internal pressure P = nRT / Area applied along outward edge normals
  const area = Math.max(Math.abs(computeSignedArea(pts)), 1.0);
  const sign = computeSignedArea(pts) >= 0 ? 1 : -1;
  const pressure = pressureK / area;
  for (let i = 0; i < n; i++) {
    const a = pts[i];
    const b = pts[(i + 1) % n];
    const ex = b.x - a.x;
    const ey = b.y - a.y;
    // Outward normal for CCW polygon (signedArea > 0): (ey, -ex)
    const fx = 0.5 * pressure * sign * ey;
    const fy = -0.5 * pressure * sign * ex;
    a.fx += fx;
    a.fy += fy;
    b.fx += fx;
    b.fy += fy;
  }
  // 3. Semi-implicit Euler integration + boundary bounce
  for (const p of pts) {
    p.vx += (p.fx / p.mass) * dt;
    p.vy += (p.fy / p.mass) * dt;
    p.x += p.vx * dt;
    p.y += p.vy * dt;
    if (p.x < bounds.minX) { p.x = bounds.minX; p.vx = Math.abs(p.vx) * 0.5; }
    if (p.x > bounds.maxX) { p.x = bounds.maxX; p.vx = -Math.abs(p.vx) * 0.5; }
    if (p.y < bounds.minY) { p.y = bounds.minY; p.vy = Math.abs(p.vy) * 0.5; }
    if (p.y > bounds.maxY) { p.y = bounds.maxY; p.vy = -Math.abs(p.vy) * 0.5; }
  }
  return { area: Math.abs(computeSignedArea(pts)), areaRatio: Math.abs(computeSignedArea(pts)) / body.restArea };
}

function sdSphere(px, py, pz, r) { return Math.hypot(px, py, pz) - r; }
function sdBox(px, py, pz, bx, by, bz) {
  const qx = Math.abs(px) - bx, qy = Math.abs(py) - by, qz = Math.abs(pz) - bz;
  return Math.hypot(Math.max(qx, 0), Math.max(qy, 0), Math.max(qz, 0)) + Math.min(Math.max(qx, Math.max(qy, qz)), 0);
}
function opUnion(a, b) { return Math.min(a, b); }
function opSubtract(a, b) { return Math.max(a, -b); }
function opSmoothMin(a, b, k = 0.25) {
  if (k <= 0) return Math.min(a, b);
  const h = Math.max(k - Math.abs(a - b), 0.0) / k;
  return Math.min(a, b) - h * h * k * 0.25;
}

function sceneSDF(x, y, z, k = 0.3) {
  const s = sdSphere(x - 0.55, y, z, 0.75);
  const b = sdBox(x + 0.55, y, z, 0.6, 0.6, 0.6);
  const plane = y + 1.1;
  return opUnion(opSmoothMin(s, b, k), plane);
}

function raymarch(ro, rd, maxSteps = 64, maxDist = 20.0, eps = 1e-3, k = 0.3) {
  if (maxSteps < 1 || maxDist <= 0 || eps <= 0) throw new RangeError("invalid raymarch parameters");
  const rdLen = Math.hypot(rd[0], rd[1], rd[2]);
  if (!Number.isFinite(rdLen) || rdLen < 1e-9) throw new RangeError("ray direction must be non-zero");
  const dx = rd[0] / rdLen, dy = rd[1] / rdLen, dz = rd[2] / rdLen;
  let t = 0.0;
  const d0 = sceneSDF(ro[0], ro[1], ro[2], k);
  if (d0 < -eps) return { hit: false, inside: true, dist: 0, steps: 0 };
  for (let i = 0; i < maxSteps; i++) {
    const d = sceneSDF(ro[0] + dx * t, ro[1] + dy * t, ro[2] + dz * t, k);
    if (Math.abs(d) < eps) return { hit: true, inside: false, dist: t, steps: i + 1 };
    t += d;
    if (t > maxDist) break;
  }
  return { hit: false, inside: false, dist: t, steps: maxSteps };
}

function estimateNormal(x, y, z, k = 0.3, e = 1e-3) {
  const nx = sceneSDF(x + e, y, z, k) - sceneSDF(x - e, y, z, k);
  const ny = sceneSDF(x, y + e, z, k) - sceneSDF(x, y - e, z, k);
  const nz = sceneSDF(x, y, z + e, k) - sceneSDF(x, y, z - e, k);
  const len = Math.hypot(nx, ny, nz) || 1;
  return [nx / len, ny / len, nz / len];
}

if (typeof module !== "undefined") module.exports = { sdSphere, sdBox, opUnion, opSubtract, opSmoothMin, sceneSDF, raymarch, estimateNormal };

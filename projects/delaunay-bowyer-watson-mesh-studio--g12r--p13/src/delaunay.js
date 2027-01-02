/**
 * Bowyer-Watson Delaunay Triangulation with Coordinate Normalization, Deduplication & Invariant Verifier.
 */
function circumcircle(a, b, c) {
  const d = 2 * (a.x * (b.y - c.y) + b.x * (c.y - a.y) + c.x * (a.y - b.y));
  if (Math.abs(d) < 1e-14) return null;
  const a2 = a.x * a.x + a.y * a.y;
  const b2 = b.x * b.x + b.y * b.y;
  const c2 = c.x * c.x + c.y * c.y;
  const ux = (a2 * (b.y - c.y) + b2 * (c.y - a.y) + c2 * (a.y - b.y)) / d;
  const uy = (a2 * (c.x - b.x) + b2 * (a.x - c.x) + c2 * (b.x - a.x)) / d;
  const r2 = (ux - a.x) ** 2 + (uy - a.y) ** 2;
  return { x: ux, y: uy, r2 };
}

export function bowyerWatson(points) {
  if (!Array.isArray(points) || points.length < 3) {
    throw new RangeError("At least 3 points required for triangulation");
  }
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (const p of points) {
    if (p.x < minX) minX = p.x;
    if (p.y < minY) minY = p.y;
    if (p.x > maxX) maxX = p.x;
    if (p.y > maxY) maxY = p.y;
  }
  const dmax = Math.max(maxX - minX, maxY - minY, 1e-12);
  const midX = (minX + maxX) / 2;
  const midY = (minY + maxY) / 2;

  // Normalize to [-1, 1] and deduplicate coincident points (scale-relative tolerance 1e-9)
  const normPts = [];
  const origIdx = [];
  let duplicatesRemoved = 0;
  for (let i = 0; i < points.length; i++) {
    const nx = (points[i].x - midX) / dmax;
    const ny = (points[i].y - midY) / dmax;
    let dup = false;
    for (let j = 0; j < normPts.length; j++) {
      if (Math.hypot(normPts[j].x - nx, normPts[j].y - ny) < 1e-9) {
        dup = true;
        duplicatesRemoved++;
        break;
      }
    }
    if (!dup) {
      normPts.push({ x: nx, y: ny });
      origIdx.push(i);
    }
  }
  if (normPts.length < 3) return { tris: [], duplicatesRemoved };

  const m = normPts.length;
  const st0 = { x: -20, y: -10 };
  const st1 = { x: 0, y: 20 };
  const st2 = { x: 20, y: -10 };
  const allPts = [...normPts, st0, st1, st2];
  let tris = [[m, m + 1, m + 2]];

  for (let pi = 0; pi < m; pi++) {
    const p = allPts[pi];
    const bad = [];
    for (const tri of tris) {
      const cc = circumcircle(allPts[tri[0]], allPts[tri[1]], allPts[tri[2]]);
      if (cc && (p.x - cc.x) ** 2 + (p.y - cc.y) ** 2 < cc.r2 * (1 - 1e-10)) {
        bad.push(tri);
      }
    }
    const edgeCount = new Map();
    for (const tri of bad) {
      for (const [u, v] of [[tri[0], tri[1]], [tri[1], tri[2]], [tri[2], tri[0]]]) {
        const key = u < v ? `${u},${v}` : `${v},${u}`;
        edgeCount.set(key, (edgeCount.get(key) || 0) + 1);
      }
    }
    const badSet = new Set(bad);
    tris = tris.filter((t) => !badSet.has(t));
    for (const [key, cnt] of edgeCount.entries()) {
      if (cnt === 1) {
        const [u, v] = key.split(",").map(Number);
        tris.push([u, v, pi]);
      }
    }
  }

  const finalTris = tris
    .filter(([a, b, c]) => a < m && b < m && c < m)
    .map(([a, b, c]) => [origIdx[a], origIdx[b], origIdx[c]]);
  return { tris: finalTris, duplicatesRemoved };
}

export function verifyDelaunayInvariant(points, tris) {
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (const p of points) {
    if (p.x < minX) minX = p.x; if (p.y < minY) minY = p.y;
    if (p.x > maxX) maxX = p.x; if (p.y > maxY) maxY = p.y;
  }
  const dmax = Math.max(maxX - minX, maxY - minY, 1e-12);
  const norm = points.map((p) => ({ x: (p.x - minX) / dmax, y: (p.y - minY) / dmax }));
  for (const [a, b, c] of tris) {
    const cc = circumcircle(norm[a], norm[b], norm[c]);
    if (!cc) return false;
    for (let i = 0; i < norm.length; i++) {
      if (i === a || i === b || i === c) continue;
      if ((norm[i].x - cc.x) ** 2 + (norm[i].y - cc.y) ** 2 < cc.r2 * (1 - 1e-7)) return false;
    }
  }
  return true;
}

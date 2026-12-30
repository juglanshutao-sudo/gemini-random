// Bowyer-Watson Incremental Delaunay Triangulation & Empty-Circumcircle Verifier
export function circumcircle(a, b, c) {
  const d = 2 * (a.x * (b.y - c.y) + b.x * (c.y - a.y) + c.x * (a.y - b.y));
  if (Math.abs(d) < 1e-12) return null;
  const a2 = a.x * a.x + a.y * a.y;
  const b2 = b.x * b.x + b.y * b.y;
  const c2 = c.x * c.x + c.y * c.y;
  const ux = (a2 * (b.y - c.y) + b2 * (c.y - a.y) + c2 * (a.y - b.y)) / d;
  const uy = (a2 * (c.x - b.x) + b2 * (a.x - c.x) + c2 * (b.x - a.x)) / d;
  const r2 = (ux - a.x) ** 2 + (uy - a.y) ** 2;
  return { x: ux, y: uy, r2 };
}

export function triangulate(points) {
  if (!Array.isArray(points) || points.length < 3) {
    throw new RangeError("At least 3 points are required for Delaunay triangulation");
  }
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (const p of points) {
    if (p.x < minX) minX = p.x;
    if (p.y < minY) minY = p.y;
    if (p.x > maxX) maxX = p.x;
    if (p.y > maxY) maxY = p.y;
  }
  const dx = maxX - minX || 1;
  const dy = maxY - minY || 1;
  const dmax = Math.max(dx, dy);
  const midX = 0.5 * (minX + maxX);
  const midY = 0.5 * (minY + maxY);

  const n = points.length;
  const all = points.concat([
    { x: midX - 20 * dmax, y: midY - dmax },
    { x: midX, y: midY + 20 * dmax },
    { x: midX + 20 * dmax, y: midY - dmax },
  ]);

  let tris = [[n, n + 1, n + 2]];

  for (let i = 0; i < n; i++) {
    const p = all[i];
    const bad = [];
    const good = [];
    for (const tri of tris) {
      const cc = circumcircle(all[tri[0]], all[tri[1]], all[tri[2]]);
      if (cc && ((p.x - cc.x) ** 2 + (p.y - cc.y) ** 2) < cc.r2 - 1e-10) {
        bad.push(tri);
      } else {
        good.push(tri);
      }
    }
    // Boundary edges of polygonal hole (edges appearing exactly once among bad triangles)
    const edgeCount = new Map();
    for (const tri of bad) {
      const edges = [[tri[0], tri[1]], [tri[1], tri[2]], [tri[2], tri[0]]];
      for (const [u, v] of edges) {
        const key = u < v ? `${u},${v}` : `${v},${u}`;
        edgeCount.set(key, (edgeCount.get(key) || 0) + 1);
      }
    }
    for (const [key, cnt] of edgeCount.entries()) {
      if (cnt === 1) {
        const [u, v] = key.split(",").map(Number);
        good.push([u, v, i]);
      }
    }
    tris = good;
  }

  return tris.filter((t) => t[0] < n && t[1] < n && t[2] < n);
}

export function verifyDelaunayInvariant(points, tris) {
  for (const [i, j, k] of tris) {
    const cc = circumcircle(points[i], points[j], points[k]);
    if (!cc) return false;
    for (let m = 0; m < points.length; m++) {
      if (m === i || m === j || m === k) continue;
      const d2 = (points[m].x - cc.x) ** 2 + (points[m].y - cc.y) ** 2;
      if (d2 < cc.r2 - 1e-7) return false;
    }
  }
  return true;
}

export function renderMeshSVG(points, tris, size = 500) {
  const polys = tris.map(([i, j, k]) => {
    const a = points[i], b = points[j], c = points[k];
    return `<polygon points="${a.x.toFixed(1)},${a.y.toFixed(1)} ${b.x.toFixed(1)},${b.y.toFixed(1)} ${c.x.toFixed(1)},${c.y.toFixed(1)}" fill="#1e293b" stroke="#38bdf8" stroke-width="1.2"/>`;
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 ${size} ${size}"><rect width="${size}" height="${size}" fill="#0f172a"/>${polys.join("")}</svg>`;
}

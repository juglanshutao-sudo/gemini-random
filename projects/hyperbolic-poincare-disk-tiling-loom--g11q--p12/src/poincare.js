// Hyperbolic Poincare Disk {p,q} Tessellation Engine (V2) with Exact Geodesic SVG Arcs
export function cAdd(a, b) { return { re: a.re + b.re, im: a.im + b.im }; }
export function cSub(a, b) { return { re: a.re - b.re, im: a.im - b.im }; }
export function cMul(a, b) { return { re: a.re * b.re - a.im * b.im, im: a.re * b.im + a.im * b.re }; }
export function cConj(a) { return { re: a.re, im: -a.im }; }
export function cAbs2(a) { return a.re * a.re + a.im * a.im; }
export function cDiv(a, b) {
  const d = cAbs2(b);
  if (d === 0) throw new RangeError("Complex division by zero");
  return { re: (a.re * b.re + a.im * b.im) / d, im: (a.im * b.re - a.re * b.im) / d };
}

export function mobiusTranslate(z, a) {
  return cDiv(cAdd(z, a), cAdd({ re: 1, im: 0 }, cMul(cConj(a), z)));
}

export function geodesicCircle(p1, p2) {
  const cross = p1.re * p2.im - p1.im * p2.re;
  if (Math.abs(cross) < 1e-8) return null; // Diameter through origin
  const r1 = cAbs2(p1) + 1;
  const r2 = cAbs2(p2) + 1;
  const det = 2 * cross;
  const cx = (r1 * p2.im - r2 * p1.im) / det;
  const cy = (p1.re * r2 - p2.re * r1) / det;
  const r2c = cx * cx + cy * cy - 1;
  if (r2c <= 0) return null;
  return { cx, cy, r: Math.sqrt(r2c), r2: r2c };
}

export function reflectAcrossGeodesic(z, p1, p2) {
  const circ = geodesicCircle(p1, p2);
  if (!circ) {
    const len = Math.hypot(p1.re - p2.re, p1.im - p2.im);
    const ux = (p2.re - p1.re) / len;
    const uy = (p2.im - p1.im) / len;
    const dot = z.re * ux + z.im * uy;
    return { re: 2 * dot * ux - z.re, im: 2 * dot * uy - z.im };
  }
  const dx = z.re - circ.cx;
  const dy = z.im - circ.cy;
  const scale = circ.r2 / (dx * dx + dy * dy);
  return { re: circ.cx + dx * scale, im: circ.cy + dy * scale };
}

export function centralPolygonRadius(p, q) {
  if (!Number.isInteger(p) || !Number.isInteger(q) || p < 3 || q < 3) {
    throw new RangeError(`p and q must be integers >= 3, got {${p},${q}}`);
  }
  if ((p - 2) * (q - 2) <= 4) {
    throw new RangeError(`{${p},${q}} is not hyperbolic (requires (p-2)(q-2) > 4)`);
  }
  const cosP = Math.cos(Math.PI / p);
  const sinQ = Math.sin(Math.PI / q);
  const coshR = cosP / sinQ;
  return Math.sqrt((coshR - 1) / (coshR + 1));
}

export function generateTessellation(p = 7, q = 3, maxDepth = 2) {
  if (!Number.isInteger(maxDepth) || maxDepth < 0) {
    throw new RangeError("maxDepth must be a non-negative integer");
  }
  const r0 = centralPolygonRadius(p, q);
  const rootVerts = [];
  for (let k = 0; k < p; k++) {
    const th = (2 * Math.PI * k) / p;
    rootVerts.push({ re: r0 * Math.cos(th), im: r0 * Math.sin(th) });
  }
  const keyOf = (verts) => {
    const cx = verts.reduce((s, v) => s + v.re, 0) / verts.length;
    const cy = verts.reduce((s, v) => s + v.im, 0) / verts.length;
    return `${Math.round(cx * 1e6)},${Math.round(cy * 1e6)}`;
  };
  const seen = new Set([keyOf(rootVerts)]);
  const tiles = [{ verts: rootVerts, depth: 0 }];
  let frontier = [rootVerts];

  for (let d = 1; d <= maxDepth; d++) {
    const next = [];
    for (const poly of frontier) {
      for (let i = 0; i < p; i++) {
        const a = poly[i];
        const b = poly[(i + 1) % p];
        const reflected = poly.map((v) => reflectAcrossGeodesic(v, a, b));
        const k = keyOf(reflected);
        if (!seen.has(k)) {
          seen.add(k);
          tiles.push({ verts: reflected, depth: d });
          next.push(reflected);
        }
      }
    }
    frontier = next;
  }
  return tiles;
}

export function renderTessellationSVG(tiles, size = 600) {
  const r = size * 0.46;
  const cx = size / 2;
  const cy = size / 2;
  const palette = ["#1e3a8a", "#2563eb", "#3b82f6", "#60a5fa", "#93c5fd"];
  const paths = tiles.map((t) => {
    const v = t.verts;
    const x0 = (cx + v[0].re * r).toFixed(2);
    const y0 = (cy + v[0].im * r).toFixed(2);
    let d = `M ${x0} ${y0}`;
    for (let i = 0; i < v.length; i++) {
      const p1 = v[i];
      const p2 = v[(i + 1) % v.length];
      const x2 = (cx + p2.re * r).toFixed(2);
      const y2 = (cy + p2.im * r).toFixed(2);
      const circ = geodesicCircle(p1, p2);
      if (!circ || circ.r > 1e4) {
        d += ` L ${x2} ${y2}`;
      } else {
        const rad = (circ.r * r).toFixed(2);
        // Orientation of minor arc from p1 to p2 around orthogonal circle center
        const cross = (p1.re - circ.cx) * (p2.im - circ.cy) - (p1.im - circ.cy) * (p2.re - circ.cx);
        const sweep = cross > 0 ? 1 : 0;
        d += ` A ${rad} ${rad} 0 0 ${sweep} ${x2} ${y2}`;
      }
    }
    d += " Z";
    const fill = palette[t.depth % palette.length];
    return `<path d="${d}" fill="${fill}" stroke="#0f172a" stroke-width="0.9" fill-opacity="0.85"/>`;
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 ${size} ${size}"><circle cx="${cx}" cy="${cy}" r="${r}" fill="#0f172a"/>${paths.join("")}</svg>`;
}

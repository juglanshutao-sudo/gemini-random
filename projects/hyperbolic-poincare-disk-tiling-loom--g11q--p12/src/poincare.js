// Hyperbolic Poincare Disk {p,q} Tessellation Engine using Mobius Isometries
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
  // Hyperbolic translation mapping 0 -> a: (z + a) / (1 + conj(a) * z)
  return cDiv(cAdd(z, a), cAdd({ re: 1, im: 0 }, cMul(cConj(a), z)));
}

export function reflectAcrossGeodesic(z, p1, p2) {
  // Circle inversion across the orthogonal geodesic passing through p1, p2
  const cross = p1.re * p2.im - p1.im * p2.re;
  if (Math.abs(cross) < 1e-10) {
    // Diameter through origin
    const len = Math.hypot(p1.re - p2.re, p1.im - p2.im);
    const ux = (p2.re - p1.re) / len;
    const uy = (p2.im - p1.im) / len;
    const dot = z.re * ux + z.im * uy;
    return { re: 2 * dot * ux - z.re, im: 2 * dot * uy - z.im };
  }
  // Orthogonal circle center c satisfies |c|^2 - 1 = r^2 and |p_i - c|^2 = r^2 -> 2 Re(p_i conj(c)) = |p_i|^2 + 1
  const r1 = cAbs2(p1) + 1;
  const r2 = cAbs2(p2) + 1;
  const det = 2 * cross;
  const cx = (r1 * p2.im - r2 * p1.im) / det;
  const cy = (p1.re * r2 - p2.re * r1) / det;
  const r2c = cx * cx + cy * cy - 1;
  const dx = z.re - cx;
  const dy = z.im - cy;
  const d2 = dx * dx + dy * dy;
  const scale = r2c / d2;
  return { re: cx + dx * scale, im: cy + dy * scale };
}

export function centralPolygonRadius(p, q) {
  if ((p - 2) * (q - 2) <= 4) {
    throw new RangeError(`{${p},${q}} is not hyperbolic (requires (p-2)(q-2) > 4)`);
  }
  const cosP = Math.cos(Math.PI / p);
  const sinQ = Math.sin(Math.PI / q);
  const coshR = cosP / sinQ;
  const tanhHalfR = Math.sqrt((coshR - 1) / (coshR + 1));
  return tanhHalfR;
}

export function generateTessellation(p = 7, q = 3, maxDepth = 2) {
  const r0 = centralPolygonRadius(p, q);
  const rootVerts = [];
  for (let k = 0; k < p; k++) {
    const th = (2 * Math.PI * k) / p;
    rootVerts.push({ re: r0 * Math.cos(th), im: r0 * Math.sin(th) });
  }
  const keyOf = (verts) => {
    const cx = verts.reduce((s, v) => s + v.re, 0) / verts.length;
    const cy = verts.reduce((s, v) => s + v.im, 0) / verts.length;
    return `${Math.round(cx * 1e4)},${Math.round(cy * 1e4)}`;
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
  const polys = tiles.map((t) => {
    const pts = t.verts.map((v) => `${(cx + v.re * r).toFixed(2)},${(cy + v.im * r).toFixed(2)}`).join(" ");
    const fill = palette[t.depth % palette.length];
    return `<polygon points="${pts}" fill="${fill}" stroke="#0f172a" stroke-width="0.9" fill-opacity="0.85"/>`;
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 ${size} ${size}"><circle cx="${cx}" cy="${cy}" r="${r}" fill="#0f172a"/>${polys.join("")}</svg>`;
}

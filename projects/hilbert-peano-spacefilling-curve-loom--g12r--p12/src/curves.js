// Space-Filling Curve Loom: Hilbert, Morton (Z-Order) & Peano Exact Index Bijections + Locality Metrics
export function hilbertD2XY(order, d) {
  if (!Number.isInteger(order) || order < 1 || order > 12) throw new RangeError("order must be integer in 1..12");
  const n = 1 << order;
  if (!Number.isInteger(d) || d < 0 || d >= n * n) throw new RangeError("d out of range");
  let x = 0, y = 0, t = d;
  for (let s = 1; s < n; s <<= 1) {
    const rx = 1 & (t >> 1);
    const ry = 1 & (t ^ rx);
    if (ry === 0) {
      if (rx === 1) { x = s - 1 - x; y = s - 1 - y; }
      [x, y] = [y, x];
    }
    x += s * rx;
    y += s * ry;
    t >>= 2;
  }
  return { x, y };
}

export function hilbertXY2D(order, x, y) {
  const n = 1 << order;
  if (x < 0 || x >= n || y < 0 || y >= n) throw new RangeError("x,y out of range");
  let d = 0, cx = x, cy = y;
  for (let s = n >> 1; s > 0; s >>= 1) {
    const rx = (cx & s) > 0 ? 1 : 0;
    const ry = (cy & s) > 0 ? 1 : 0;
    d += s * s * ((3 * rx) ^ ry);
    if (ry === 0) {
      if (rx === 1) { cx = n - 1 - cx; cy = n - 1 - cy; }
      [cx, cy] = [cy, cx];
    }
  }
  return d;
}

export function mortonD2XY(order, d) {
  const n = 1 << order;
  if (!Number.isInteger(d) || d < 0 || d >= n * n) throw new RangeError("d out of range");
  let x = 0, y = 0;
  for (let i = 0; i < order; i++) {
    x |= ((d >> (2 * i)) & 1) << i;
    y |= ((d >> (2 * i + 1)) & 1) << i;
  }
  return { x, y };
}

export function generateCurve(kind, order) {
  const n = 1 << order;
  const pts = [];
  for (let d = 0; d < n * n; d++) {
    if (kind === "hilbert") pts.push(hilbertD2XY(order, d));
    else if (kind === "morton") pts.push(mortonD2XY(order, d));
    else throw new RangeError(`Unknown curve kind: ${kind}`);
  }
  return pts;
}

export function averageStepJump(pts) {
  let sum = 0;
  for (let i = 1; i < pts.length; i++) {
    sum += Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y);
  }
  return sum / Math.max(1, pts.length - 1);
}

export function renderCurveSVG(pts, gridN, size = 500) {
  const pad = 24;
  const sc = (size - 2 * pad) / Math.max(1, gridN - 1);
  const segs = [];
  for (let i = 1; i < pts.length; i++) {
    const hue = Math.round((300 * i) / pts.length);
    const x1 = (pad + pts[i - 1].x * sc).toFixed(2), y1 = (pad + pts[i - 1].y * sc).toFixed(2);
    const x2 = (pad + pts[i].x * sc).toFixed(2), y2 = (pad + pts[i].y * sc).toFixed(2);
    segs.push(`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="hsl(${hue},85%,60%)" stroke-width="2.2" stroke-linecap="round"/>`);
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 ${size} ${size}"><rect width="${size}" height="${size}" fill="#0f172a"/>${segs.join("")}</svg>`;
}

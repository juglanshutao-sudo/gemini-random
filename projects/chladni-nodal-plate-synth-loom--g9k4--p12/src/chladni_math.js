// Chladni square-plate nodal contours via marching squares (V2)

export function chladniField(x, y, n, m, a = 1, b = -1) {
  return a * Math.cos(Math.PI * n * x) * Math.cos(Math.PI * m * y)
       + b * Math.cos(Math.PI * m * x) * Math.cos(Math.PI * n * y);
}

export function extractNodalSegments({ n = 3, m = 5, a = 1, b = -1, res = 48 } = {}) {
  if (!Number.isInteger(res) || res < 4) throw new Error("res must be an integer >= 4");
  if (![n, m, a, b].every(Number.isFinite)) throw new Error("n, m, a, b must be finite");
  // Tiny symmetry-breaking bias prevents degenerate exact-zero corners on f(x,x)=0
  const EPS = 1e-9;
  const evalF = (x, y) => {
    const v = chladniField(x, y, n, m, a, b);
    return Math.abs(v) < EPS ? EPS : v;
  };
  const grid = Array.from({ length: res + 1 }, (_, iy) =>
    Array.from({ length: res + 1 }, (_, ix) => evalF(ix / res, iy / res))
  );
  const segs = [];
  const interp = (v1, v2) => {
    const d = v2 - v1;
    return Math.abs(d) < 1e-12 ? 0.5 : Math.max(0, Math.min(1, -v1 / d));
  };
  const pushSeg = (p1, p2) => {
    const dx = p1[0] - p2[0], dy = p1[1] - p2[1];
    if (dx * dx + dy * dy > 1e-12) segs.push([p1[0] / res, p1[1] / res, p2[0] / res, p2[1] / res]);
  };
  for (let iy = 0; iy < res; iy++) {
    for (let ix = 0; ix < res; ix++) {
      const v00 = grid[iy][ix], v10 = grid[iy][ix + 1];
      const v11 = grid[iy + 1][ix + 1], v01 = grid[iy + 1][ix];
      const pts = [];
      if ((v00 < 0) !== (v10 < 0)) pts.push([ix + interp(v00, v10), iy]);
      if ((v10 < 0) !== (v11 < 0)) pts.push([ix + 1, iy + interp(v10, v11)]);
      if ((v11 < 0) !== (v01 < 0)) pts.push([ix + 1 - interp(v11, v01), iy + 1]);
      if ((v01 < 0) !== (v00 < 0)) pts.push([ix, iy + 1 - interp(v01, v00)]);
      if (pts.length === 2) {
        pushSeg(pts[0], pts[1]);
      } else if (pts.length === 4) {
        // V2 fix: when vc shares sign with v00/v11, isolate v10 (0-1) and v01 (2-3)
        const vc = evalF((ix + 0.5) / res, (iy + 0.5) / res);
        if ((vc < 0) === (v00 < 0)) {
          pushSeg(pts[0], pts[1]); pushSeg(pts[2], pts[3]);
        } else {
          pushSeg(pts[0], pts[3]); pushSeg(pts[1], pts[2]);
        }
      }
    }
  }
  return segs;
}

export function renderChladniSVG(opts = {}) {
  const size = opts.size ?? 400;
  if (!Number.isFinite(size) || size <= 0) throw new Error("size must be positive finite");
  const stroke = String(opts.stroke ?? "#38bdf8").replace(/[^#a-zA-Z0-9(),.% -]/g, "");
  const segs = extractNodalSegments(opts);
  const paths = segs.map(([x1, y1, x2, y2]) =>
    `M${(x1 * size).toFixed(2)},${(y1 * size).toFixed(2)}L${(x2 * size).toFixed(2)},${(y2 * size).toFixed(2)}`
  ).join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size} ${size}" width="${size}" height="${size}"><rect width="100%" height="100%" fill="#0b1020"/><path d="${paths}" stroke="${stroke}" stroke-width="1.4" fill="none"/></svg>`;
}

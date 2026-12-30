// Chladni square-plate nodal contours via marching squares with linear interpolation + SVG export

export function chladniField(x, y, n, m, a = 1, b = -1) {
  return a * Math.cos(Math.PI * n * x) * Math.cos(Math.PI * m * y)
       + b * Math.cos(Math.PI * m * x) * Math.cos(Math.PI * n * y);
}

export function extractNodalSegments({ n = 3, m = 5, a = 1, b = -1, res = 48 } = {}) {
  if (res < 4 || !Number.isInteger(res)) throw new Error("res must be an integer >= 4");
  const grid = Array.from({ length: res + 1 }, (_, iy) =>
    Array.from({ length: res + 1 }, (_, ix) => chladniField(ix / res, iy / res, n, m, a, b))
  );
  const segs = [];
  const interp = (v1, v2) => {
    const d = v2 - v1;
    return Math.abs(d) < 1e-12 ? 0.5 : Math.max(0, Math.min(1, -v1 / d));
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
        segs.push([pts[0][0] / res, pts[0][1] / res, pts[1][0] / res, pts[1][1] / res]);
      } else if (pts.length === 4) {
        // Center-value saddle disambiguation
        const vc = chladniField((ix + 0.5) / res, (iy + 0.5) / res, n, m, a, b);
        if ((vc < 0) === (v00 < 0)) {
          segs.push([pts[0][0] / res, pts[0][1] / res, pts[3][0] / res, pts[3][1] / res]);
          segs.push([pts[1][0] / res, pts[1][1] / res, pts[2][0] / res, pts[2][1] / res]);
        } else {
          segs.push([pts[0][0] / res, pts[0][1] / res, pts[1][0] / res, pts[1][1] / res]);
          segs.push([pts[2][0] / res, pts[2][1] / res, pts[3][0] / res, pts[3][1] / res]);
        }
      }
    }
  }
  return segs;
}

export function renderChladniSVG(opts = {}) {
  const size = opts.size ?? 400;
  const stroke = opts.stroke ?? "#38bdf8";
  const segs = extractNodalSegments(opts);
  const paths = segs.map(([x1, y1, x2, y2]) =>
    `M${(x1 * size).toFixed(2)},${(y1 * size).toFixed(2)}L${(x2 * size).toFixed(2)},${(y2 * size).toFixed(2)}`
  ).join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size} ${size}" width="${size}" height="${size}"><rect width="100%" height="100%" fill="#0b1020"/><path d="${paths}" stroke="${stroke}" stroke-width="1.4" fill="none"/></svg>`;
}

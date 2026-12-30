/**
 * Hilbert (2^k), Peano (3^k) & Morton/Z-Order (2^k) Exact Index Bijections & Locality Metrics.
 */
function _checkOrder(order, maxOrder = 12) {
  if (!Number.isInteger(order) || order < 1 || order > maxOrder) {
    throw new RangeError(`order must be an integer in [1, ${maxOrder}]`);
  }
}

export function hilbertD2XY(order, d) {
  _checkOrder(order, 12);
  const n = 1 << order;
  let rx, ry, t = d, x = 0, y = 0;
  for (let s = 1; s < n; s <<= 1) {
    rx = 1 & (t >> 1);
    ry = 1 & (t ^ rx);
    if (ry === 0) {
      if (rx === 1) { x = s - 1 - x; y = s - 1 - y; }
      [x, y] = [y, x];
    }
    x += s * rx;
    y += s * ry;
    t >>= 2;
  }
  return [x, y];
}

export function hilbertXY2D(order, x, y) {
  _checkOrder(order, 12);
  const n = 1 << order;
  let rx, ry, d = 0, cx = x, cy = y;
  for (let s = n >> 1; s > 0; s >>= 1) {
    rx = (cx & s) > 0 ? 1 : 0;
    ry = (cy & s) > 0 ? 1 : 0;
    d += s * s * ((3 * rx) ^ ry);
    if (ry === 0) {
      if (rx === 1) { cx = s - 1 - cx; cy = s - 1 - cy; }
      [cx, cy] = [cy, cx];
    }
  }
  return d;
}

export function mortonD2XY(order, d) {
  _checkOrder(order, 12);
  let x = 0, y = 0;
  for (let i = 0; i < order; i++) {
    x |= ((d >> (2 * i)) & 1) << i;
    y |= ((d >> (2 * i + 1)) & 1) << i;
  }
  return [x, y];
}

export function mortonXY2D(order, x, y) {
  _checkOrder(order, 12);
  let d = 0;
  for (let i = 0; i < order; i++) {
    d |= ((x >> i) & 1) << (2 * i);
    d |= ((y >> i) & 1) << (2 * i + 1);
  }
  return d;
}

/**
 * Peano curve exact bijection on 3^order x 3^order grid (every consecutive step has Manhattan distance = 1).
 */
export function peanoD2XY(order, d) {
  _checkOrder(order, 7);
  let x = 0, y = 0;
  let flipX = false, flipY = false;
  let rem = d;
  const pow9 = [];
  let p = 1;
  for (let i = 0; i < order; i++) { pow9.push(p); p *= 9; }
  let scale = Math.pow(3, order - 1);

  for (let level = order - 1; level >= 0; level--) {
    const digit = Math.floor(rem / pow9[level]);
    rem %= pow9[level];
    const col = Math.floor(digit / 3); // 0, 1, 2
    const rowInCol = digit % 3;
    const rawRow = col === 1 ? 2 - rowInCol : rowInCol;
    const effCol = flipX ? 2 - col : col;
    const effRow = flipY ? 2 - rawRow : rawRow;
    x += effCol * scale;
    y += effRow * scale;
    if (col === 1) flipY = !flipY;
    if (rowInCol === 1) flipX = !flipX;
    scale = Math.floor(scale / 3);
  }
  return [x, y];
}

export function peanoXY2D(order, x, y) {
  _checkOrder(order, 7);
  let d = 0;
  let flipX = false, flipY = false;
  let scale = Math.pow(3, order - 1);
  let rx = x, ry = y;

  for (let level = order - 1; level >= 0; level--) {
    const effCol = Math.floor(rx / scale);
    const effRow = Math.floor(ry / scale);
    rx %= scale;
    ry %= scale;
    const col = flipX ? 2 - effCol : effCol;
    const rawRow = flipY ? 2 - effRow : effRow;
    const rowInCol = col === 1 ? 2 - rawRow : rawRow;
    const digit = col * 3 + rowInCol;
    d = d * 9 + digit;
    if (col === 1) flipY = !flipY;
    if (rowInCol === 1) flipX = !flipX;
    scale = Math.floor(scale / 3);
  }
  return d;
}

export function generateCurve(kind, order) {
  if (kind === "peano") {
    _checkOrder(order, 7);
    const n = Math.pow(3, order);
    const pts = [];
    for (let d = 0; d < n * n; d++) pts.push(peanoD2XY(order, d));
    return { n, pts };
  }
  if (kind === "hilbert" || kind === "morton") {
    _checkOrder(order, 12);
    const n = 1 << order;
    const pts = [];
    for (let d = 0; d < n * n; d++) {
      pts.push(kind === "hilbert" ? hilbertD2XY(order, d) : mortonD2XY(order, d));
    }
    return { n, pts };
  }
  throw new RangeError(`Unknown curve kind: ${kind}`);
}

export function averageStepJump(pts) {
  let sum = 0;
  for (let i = 1; i < pts.length; i++) {
    sum += Math.abs(pts[i][0] - pts[i - 1][0]) + Math.abs(pts[i][1] - pts[i - 1][1]);
  }
  return sum / Math.max(1, pts.length - 1);
}

export function renderCurveSVG(kind, order, size = 480) {
  const { n, pts } = generateCurve(kind, order);
  const pad = 20, scale = (size - 2 * pad) / Math.max(1, n - 1);
  const poly = pts.map(([x, y]) => `${(pad + x * scale).toFixed(1)},${(pad + y * scale).toFixed(1)}`).join(" ");
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}"><rect width="100%" height="100%" fill="#0f172a"/><polyline fill="none" stroke="#38bdf8" stroke-width="2" points="${poly}"/></svg>`;
}

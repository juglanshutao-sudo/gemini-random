/**
 * Pixel-Art Exact Orthogonal Boundary Contour Tracer & Collinear Simplifier -> Clean SVG
 */
export function traceColorContours(grid, targetColor) {
  if (!Array.isArray(grid) || grid.length === 0 || !Array.isArray(grid[0])) {
    throw new Error("grid must be a non-empty 2D array");
  }
  const H = grid.length;
  const W = grid[0].length;
  // Directed boundary edges around pixels matching targetColor (CW around filled pixels)
  const edges = new Map();
  const addEdge = (x1, y1, x2, y2) => {
    const k = `${x1},${y1}`;
    if (!edges.has(k)) edges.set(k, []);
    edges.get(k).push([x2, y2]);
  };

  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      if (grid[y][x] !== targetColor) continue;
      if (y === 0 || grid[y - 1][x] !== targetColor) addEdge(x, y, x + 1, y);         // top
      if (x === W - 1 || grid[y][x + 1] !== targetColor) addEdge(x + 1, y, x + 1, y + 1); // right
      if (y === H - 1 || grid[y + 1][x] !== targetColor) addEdge(x + 1, y + 1, x, y + 1); // bottom
      if (x === 0 || grid[y][x - 1] !== targetColor) addEdge(x, y + 1, x, y);         // left
    }
  }

  const loops = [];
  while (edges.size > 0) {
    const [startKey] = edges.keys();
    const [sx, sy] = startKey.split(",").map(Number);
    const poly = [[sx, sy]];
    let cx = sx, cy = sy;
    while (true) {
      const k = `${cx},${cy}`;
      const list = edges.get(k);
      if (!list || list.length === 0) break;
      const [nx, ny] = list.pop();
      if (list.length === 0) edges.delete(k);
      if (nx === sx && ny === sy) break;
      poly.push([nx, ny]);
      cx = nx; cy = ny;
    }
    if (poly.length >= 3) loops.push(simplifyCollinear(poly));
  }
  return loops;
}

export function simplifyCollinear(poly) {
  const n = poly.length;
  if (n <= 3) return poly;
  const out = [];
  for (let i = 0; i < n; i++) {
    const p0 = poly[(i - 1 + n) % n];
    const p1 = poly[i];
    const p2 = poly[(i + 1) % n];
    const cross = (p1[0] - p0[0]) * (p2[1] - p1[1]) - (p1[1] - p0[1]) * (p2[0] - p1[0]);
    if (cross !== 0) out.push(p1);
  }
  return out.length >= 3 ? out : poly;
}

function sanitizeColor(c) {
  return /^#[0-9a-fA-F]{3,8}$/.test(String(c || "")) ? c : "#000000";
}

export function pixelGridToSvg(grid, { scale = 24, bg = null } = {}) {
  const H = grid.length;
  const W = grid[0].length;
  const colors = new Set();
  for (const row of grid) for (const c of row) if (c) colors.add(c);

  const parts = [];
  if (bg) parts.push(`<rect width="100%" height="100%" fill="${sanitizeColor(bg)}"/>`);
  for (const col of colors) {
    const loops = traceColorContours(grid, col);
    const d = loops.map((loop) =>
      "M " + loop.map(([x, y]) => `${x * scale} ${y * scale}`).join(" L ") + " Z"
    ).join(" ");
    if (d) parts.push(`<path d="${d}" fill="${sanitizeColor(col)}" fill-rule="evenodd"/>`);
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W * scale} ${H * scale}" width="${W * scale}" height="${H * scale}">${parts.join("")}</svg>`;
}

const canvas = document.getElementById("view");
const ctx = canvas.getContext("2d");

const SHAPES = {
  c_shape: [[[80, 60], [480, 60], [480, 140], [180, 140], [180, 300], [480, 300], [480, 380], [80, 380]]],
  ring: [[[70, 50], [490, 50], [490, 390], [70, 390]], [[210, 140], [350, 140], [350, 300], [210, 300]]],
  l_shape: [[[90, 50], [240, 50], [240, 260], [470, 260], [470, 390], [90, 390]]],
};

class MaxHeap {
  constructor() { this.a = []; }
  push(x) {
    this.a.push(x);
    let i = this.a.length - 1;
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (this.a[p].maxD >= this.a[i].maxD) break;
      [this.a[p], this.a[i]] = [this.a[i], this.a[p]];
      i = p;
    }
  }
  pop() {
    const top = this.a[0], last = this.a.pop();
    if (this.a.length) {
      this.a[0] = last;
      let i = 0;
      while (true) {
        let l = 2 * i + 1, r = 2 * i + 2, m = i;
        if (l < this.a.length && this.a[l].maxD > this.a[m].maxD) m = l;
        if (r < this.a.length && this.a[r].maxD > this.a[m].maxD) m = r;
        if (m === i) break;
        [this.a[i], this.a[m]] = [this.a[m], this.a[i]];
        i = m;
      }
    }
    return top;
  }
  get length() { return this.a.length; }
}

function segDistSq(px, py, ax, ay, bx, by) {
  let x = ax, y = ay, dx = bx - ax, dy = by - ay;
  if (dx !== 0 || dy !== 0) {
    const t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy);
    if (t > 1) { x = bx; y = by; } else if (t > 0) { x += dx * t; y += dy * t; }
  }
  return (px - x) ** 2 + (py - y) ** 2;
}

function polyDist(x, y, poly) {
  let inside = false, minD2 = Infinity;
  for (const ring of poly) {
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const [ax, ay] = ring[i], [bx, by] = ring[j];
      if ((ay > y) !== (by > y) && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) inside = !inside;
      const d2 = segDistSq(x, y, ax, ay, bx, by);
      if (d2 < minD2) minD2 = d2;
    }
  }
  return (inside ? 1 : -1) * Math.sqrt(minD2);
}

function centroid(ring) {
  let area = 0, cx = 0, cy = 0;
  for (let i = 0; i < ring.length; i++) {
    const [x0, y0] = ring[i], [x1, y1] = ring[(i + 1) % ring.length];
    const f = x0 * y1 - x1 * y0;
    area += f; cx += (x0 + x1) * f; cy += (y0 + y1) * f;
  }
  return area === 0 ? ring[0] : [cx / (3 * area), cy / (3 * area)];
}

function solvePolylabel(poly, precision = 1.0) {
  const outer = poly[0];
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (const [x, y] of outer) { minX = Math.min(minX, x); maxX = Math.max(maxX, x); minY = Math.min(minY, y); maxY = Math.max(maxY, y); }
  const w = maxX - minX, h = maxY - minY, cellSize = Math.min(w, h), half = cellSize / 2;
  const cells = [], heap = new MaxHeap();
  const push = (x, y, ch) => {
    const d = polyDist(x, y, poly);
    const c = { x, y, h: ch, d, maxD: d + ch * Math.SQRT2 };
    heap.push(c); cells.push(c);
  };
  for (let y = minY; y < maxY; y += cellSize) for (let x = minX; x < maxX; x += cellSize) push(x + half, y + half, half);
  const [cx, cy] = centroid(outer);
  const cDist = polyDist(cx, cy, poly);
  let best = { x: cx, y: cy, d: cDist };
  const bx = minX + w / 2, by = minY + h / 2, bd = polyDist(bx, by, poly);
  if (bd > best.d) best = { x: bx, y: by, d: bd };
  while (heap.length) {
    const c = heap.pop();
    if (c.d > best.d) best = c;
    if (c.maxD - best.d <= precision) break;
    const nh = c.h / 2;
    push(c.x - nh, c.y - nh, nh); push(c.x + nh, c.y - nh, nh);
    push(c.x - nh, c.y + nh, nh); push(c.x + nh, c.y + nh, nh);
  }
  return { best, cells, centroid: [cx, cy], cDist };
}

function render() {
  const poly = SHAPES[document.getElementById("shape").value];
  const showGrid = document.getElementById("showGrid").checked;
  const { best, cells, centroid: [cx, cy], cDist } = solvePolylabel(poly, 1.0);
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  ctx.fillStyle = "rgba(52, 211, 153, 0.16)";
  ctx.strokeStyle = "#34d399"; ctx.lineWidth = 2; ctx.beginPath();
  for (const ring of poly) {
    ring.forEach(([x, y], i) => { if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y); });
    ctx.closePath();
  }
  ctx.fill("evenodd"); ctx.stroke();

  if (showGrid) {
    ctx.strokeStyle = "rgba(148, 163, 184, 0.22)"; ctx.lineWidth = 0.8;
    for (const c of cells) ctx.strokeRect(c.x - c.h, c.y - c.h, c.h * 2, c.h * 2);
  }

  ctx.strokeStyle = "#facc15"; ctx.fillStyle = "rgba(250, 204, 21, 0.2)"; ctx.lineWidth = 2.2;
  ctx.beginPath(); ctx.arc(best.x, best.y, Math.max(0, best.d), 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  ctx.fillStyle = "#facc15"; ctx.beginPath(); ctx.arc(best.x, best.y, 4, 0, Math.PI * 2); ctx.fill();

  // Centroid marker (red)
  ctx.fillStyle = "#f43f5e"; ctx.beginPath(); ctx.arc(cx, cy, 4.5, 0, Math.PI * 2); ctx.fill();

  document.getElementById("stats").textContent =
    `Pole=(${best.x.toFixed(1)},${best.y.toFixed(1)}) R=${best.d.toFixed(1)}px | Centroid=(${cx.toFixed(1)},${cy.toFixed(1)}) d=${cDist.toFixed(1)}px | Probes=${cells.length}`;
}

document.getElementById("shape").onchange = render;
document.getElementById("showGrid").onchange = render;
render();

const canvas = document.getElementById("view");
const ctx = canvas.getContext("2d");

const SHAPES = {
  c_shape: [[[80, 60], [480, 60], [480, 140], [180, 140], [180, 300], [480, 300], [480, 380], [80, 380]]],
  ring: [[[70, 50], [490, 50], [490, 390], [70, 390]], [[210, 140], [350, 140], [350, 300], [210, 300]]],
  l_shape: [[[90, 50], [240, 50], [240, 260], [470, 260], [470, 390], [90, 390]]],
};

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

function solvePolylabel(poly, precision = 1.0) {
  const outer = poly[0];
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (const [x, y] of outer) { minX = Math.min(minX, x); maxX = Math.max(maxX, x); minY = Math.min(minY, y); maxY = Math.max(maxY, y); }
  const w = maxX - minX, h = maxY - minY, cellSize = Math.min(w, h), half = cellSize / 2;
  const cells = [];
  const queue = [];
  const push = (x, y, ch) => {
    const d = polyDist(x, y, poly);
    const maxD = d + ch * Math.SQRT2;
    const c = { x, y, h: ch, d, maxD };
    queue.push(c); cells.push(c);
  };
  for (let y = minY; y < maxY; y += cellSize) for (let x = minX; x < maxX; x += cellSize) push(x + half, y + half, half);
  let best = { x: minX + w / 2, y: minY + h / 2, d: polyDist(minX + w / 2, minY + h / 2, poly) };
  while (queue.length) {
    queue.sort((a, b) => b.maxD - a.maxD);
    const c = queue.shift();
    if (c.d > best.d) best = c;
    if (c.maxD - best.d <= precision) continue;
    const nh = c.h / 2;
    push(c.x - nh, c.y - nh, nh); push(c.x + nh, c.y - nh, nh);
    push(c.x - nh, c.y + nh, nh); push(c.x + nh, c.y + nh, nh);
  }
  return { best, cells };
}

function render() {
  const poly = SHAPES[document.getElementById("shape").value];
  const showGrid = document.getElementById("showGrid").checked;
  const { best, cells } = solvePolylabel(poly, 1.0);
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  // Fill polygon with evenodd rule for holes
  ctx.fillStyle = "rgba(52, 211, 153, 0.16)";
  ctx.strokeStyle = "#34d399";
  ctx.lineWidth = 2;
  ctx.beginPath();
  for (const ring of poly) {
    ring.forEach(([x, y], i) => { if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y); });
    ctx.closePath();
  }
  ctx.fill("evenodd");
  ctx.stroke();

  if (showGrid) {
    ctx.strokeStyle = "rgba(148, 163, 184, 0.22)";
    ctx.lineWidth = 0.8;
    for (const c of cells) ctx.strokeRect(c.x - c.h, c.y - c.h, c.h * 2, c.h * 2);
  }

  // Max inscribed circle
  ctx.strokeStyle = "#facc15";
  ctx.fillStyle = "rgba(250, 204, 21, 0.2)";
  ctx.lineWidth = 2.2;
  ctx.beginPath();
  ctx.arc(best.x, best.y, Math.max(0, best.d), 0, Math.PI * 2);
  ctx.fill(); ctx.stroke();

  ctx.fillStyle = "#facc15";
  ctx.beginPath(); ctx.arc(best.x, best.y, 4, 0, Math.PI * 2); ctx.fill();

  document.getElementById("stats").textContent =
    `Pole=(${best.x.toFixed(1)}, ${best.y.toFixed(1)}) | Max Inscribed Radius=${best.d.toFixed(2)}px | Quadtree Probes=${cells.length}`;
}

document.getElementById("shape").onchange = render;
document.getElementById("showGrid").onchange = render;
render();

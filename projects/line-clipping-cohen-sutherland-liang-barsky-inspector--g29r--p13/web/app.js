const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const rect = [150, 100, 450, 320];
let segs = [], dragStart = null;

function outcode(x, y, [xmin, ymin, xmax, ymax]) {
  let c = 0;
  if (x < xmin) c |= 1; else if (x > xmax) c |= 2;
  if (y < ymin) c |= 4; else if (y > ymax) c |= 8;
  return c;
}

function cohenSutherland(x0, y0, x1, y1, r) {
  const [xmin, ymin, xmax, ymax] = r;
  let c0 = outcode(x0, y0, r), c1 = outcode(x1, y1, r);
  for (let iter = 0; iter < 16; iter++) {
    if ((c0 | c1) === 0) return [x0, y0, x1, y1];
    if ((c0 & c1) !== 0) return null;
    const co = c0 || c1;
    let x, y;
    if (co & 8) { x = x0 + (x1 - x0) * (ymax - y0) / (y1 - y0); y = ymax; }
    else if (co & 4) { x = x0 + (x1 - x0) * (ymin - y0) / (y1 - y0); y = ymin; }
    else if (co & 2) { y = y0 + (y1 - y0) * (xmax - x0) / (x1 - x0); x = xmax; }
    else { y = y0 + (y1 - y0) * (xmin - x0) / (x1 - x0); x = xmin; }
    if (co === c0) { x0 = x; y0 = y; c0 = outcode(x, y, r); }
    else { x1 = x; y1 = y; c1 = outcode(x, y, r); }
  }
  return null;
}

function liangBarsky(x0, y0, x1, y1, [xmin, ymin, xmax, ymax]) {
  const dx = x1 - x0, dy = y1 - y0; let t0 = 0, t1 = 1;
  for (const [p, q] of [[-dx, x0 - xmin], [dx, xmax - x0], [-dy, y0 - ymin], [dy, ymax - y0]]) {
    if (p === 0) { if (q < 0) return null; }
    else {
      const r = q / p;
      if (p < 0) { if (r > t1) return null; if (r > t0) t0 = r; }
      else { if (r < t0) return null; if (r < t1) t1 = r; }
    }
  }
  return [x0 + t0 * dx, y0 + t0 * dy, x0 + t1 * dx, y0 + t1 * dy];
}

function draw() {
  const mode = document.getElementById("algo").value;
  ctx.clearRect(0, 0, cv.width, cv.height);
  const [xmin, ymin, xmax, ymax] = rect;
  // 9-region outcode guide lines
  ctx.strokeStyle = "#1e293b"; ctx.setLineDash([4, 4]); ctx.lineWidth = 1;
  [[xmin, 0, xmin, cv.height], [xmax, 0, xmax, cv.height], [0, ymin, cv.width, ymin], [0, ymax, cv.width, ymax]].forEach(([a, b, c, d]) => {
    ctx.beginPath(); ctx.moveTo(a, b); ctx.lineTo(c, d); ctx.stroke();
  });
  ctx.setLineDash([]);
  ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2;
  ctx.strokeRect(xmin, ymin, xmax - xmin, ymax - ymin);
  ctx.fillStyle = "#64748b"; ctx.font = "11px monospace";
  [["0101", 55, 50], ["0100", 285, 50], ["0110", 510, 50], ["0001", 55, 210], ["0000", 285, 210], ["0010", 510, 210], ["1001", 55, 375], ["1000", 285, 375], ["1010", 510, 375]].forEach(([t, x, y]) => ctx.fillText(t, x, y));

  let agreed = 0;
  segs.forEach(([x0, y0, x1, y1]) => {
    ctx.strokeStyle = "#334155"; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
    const cs = cohenSutherland(x0, y0, x1, y1, rect);
    const lb = liangBarsky(x0, y0, x1, y1, rect);
    const match = (cs === null && lb === null) || (cs && lb && cs.every((v, i) => Math.abs(v - lb[i]) < 1e-6));
    if (match) agreed++;
    const shown = mode === "cs" ? cs : lb;
    if (shown) {
      ctx.strokeStyle = mode === "cs" ? "#f59e0b" : "#22c55e";
      ctx.lineWidth = 2.6;
      ctx.beginPath(); ctx.moveTo(shown[0], shown[1]); ctx.lineTo(shown[2], shown[3]); ctx.stroke();
    }
  });
  document.getElementById("status").textContent = `Segments: ${segs.length} | CS==LB agreement: ${agreed}/${segs.length}`;
}

function regen() {
  segs = Array.from({ length: 24 }, () => [Math.random() * 600, Math.random() * 420, Math.random() * 600, Math.random() * 420]);
  draw();
}

cv.addEventListener("mousedown", e => {
  const r = cv.getBoundingClientRect();
  dragStart = [e.clientX - r.left, e.clientY - r.top];
});
cv.addEventListener("mouseup", e => {
  if (!dragStart) return;
  const r = cv.getBoundingClientRect();
  segs.push([dragStart[0], dragStart[1], e.clientX - r.left, e.clientY - r.top]);
  dragStart = null;
  draw();
});
document.getElementById("regen").onclick = regen;
document.getElementById("algo").onchange = draw;
regen();

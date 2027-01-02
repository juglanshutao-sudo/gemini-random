// Sutherland-Hodgman Polygon Clipping Inspector — Interactive Vertex & Clip-Rect Dragging
const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
const ctx = cv ? cv.getContext("2d") : null;
const W = 620, H = 440;

function makeShape(kind) {
  if (kind === "arrow") return [[120,220],[310,75],[310,160],[505,160],[505,280],[310,280],[310,365]];
  if (kind === "hex") return Array.from({ length: 6 }, (_, i) => [310 + 175 * Math.cos(i * Math.PI / 3 + 0.3), 220 + 150 * Math.sin(i * Math.PI / 3 + 0.3)]);
  return Array.from({ length: 10 }, (_, i) => {
    const r = i % 2 === 0 ? 185 : 82, a = (i * Math.PI) / 5 - Math.PI / 2;
    return [310 + r * Math.cos(a), 220 + r * Math.sin(a)];
  });
}

function clipRect(poly, rect) {
  const edges = [
    { inside: p => p[0] >= rect.x0, inter: (a, b) => [rect.x0, a[1] + (b[1] - a[1]) * ((rect.x0 - a[0]) / (b[0] - a[0]))] },
    { inside: p => p[0] <= rect.x1, inter: (a, b) => [rect.x1, a[1] + (b[1] - a[1]) * ((rect.x1 - a[0]) / (b[0] - a[0]))] },
    { inside: p => p[1] >= rect.y0, inter: (a, b) => [a[0] + (b[0] - a[0]) * ((rect.y0 - a[1]) / (b[1] - a[1])), rect.y0] },
    { inside: p => p[1] <= rect.y1, inter: (a, b) => [a[0] + (b[0] - a[0]) * ((rect.y1 - a[1]) / (b[1] - a[1])), rect.y1] }
  ];
  let out = poly;
  for (const e of edges) {
    const inp = out; out = [];
    if (!inp.length) break;
    let S = inp[inp.length - 1];
    for (const E of inp) {
      if (e.inside(E)) {
        if (!e.inside(S)) out.push(e.inter(S, E));
        out.push(E);
      } else if (e.inside(S)) {
        out.push(e.inter(S, E));
      }
      S = E;
    }
  }
  return out;
}

function polyArea(p) {
  let a = 0;
  for (let i = 0; i < p.length; i++) {
    const [x0, y0] = p[i], [x1, y1] = p[(i + 1) % p.length];
    a += x0 * y1 - x1 * y0;
  }
  return Math.abs(a) * 0.5;
}

let shapeKind = "star", subj = makeShape("star");
let rect = { x0: 190, y0: 115, x1: 450, y1: 335 };
let dragMode = null, dragV = -1, lastPtr = [0, 0];

function draw() {
  if (!ctx) return;
  ctx.fillStyle = "#fbfdff";
  ctx.fillRect(0, 0, W, H);
  // Original subject polygon (ghost)
  ctx.fillStyle = "rgba(15, 36, 62, 0.08)";
  ctx.strokeStyle = "rgba(15, 36, 62, 0.45)";
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  subj.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
  ctx.closePath(); ctx.fill(); ctx.stroke();

  // Clipped polygon
  const clipped = clipRect(subj, rect);
  if (clipped.length >= 3) {
    ctx.fillStyle = "rgba(15, 118, 110, 0.28)";
    ctx.strokeStyle = "#0f766e"; ctx.lineWidth = 2.6;
    ctx.beginPath();
    clipped.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
    ctx.closePath(); ctx.fill(); ctx.stroke();
  }

  // Clipping rectangle
  ctx.strokeStyle = "#0f243e"; ctx.lineWidth = 2; ctx.setLineDash([6, 4]);
  ctx.strokeRect(rect.x0, rect.y0, rect.x1 - rect.x0, rect.y1 - rect.y0);
  ctx.setLineDash([]);

  for (const [x, y] of subj) {
    ctx.fillStyle = "#0f243e"; ctx.beginPath(); ctx.arc(x, y, 6, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#fff"; ctx.lineWidth = 1.5; ctx.stroke();
  }

  const aIn = polyArea(subj), aOut = polyArea(clipped);
  document.getElementById("mIn").textContent = String(subj.length);
  document.getElementById("mOut").textContent = String(clipped.length);
  document.getElementById("mArea").textContent = `${aIn > 1 ? Math.round((aOut / aIn) * 100) : 0}%`;
}

if (cv) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = W * dpr; cv.height = H * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  const toPt = e => {
    const r = cv.getBoundingClientRect();
    return [Math.max(10, Math.min(W - 10, ((e.clientX - r.left) / r.width) * W)),
            Math.max(10, Math.min(H - 10, ((e.clientY - r.top) / r.height) * H))];
  };
  cv.addEventListener("pointerdown", e => {
    const [x, y] = toPt(e);
    dragV = subj.findIndex(p => Math.hypot(p[0] - x, p[1] - y) < 15);
    if (dragV >= 0) dragMode = "vertex";
    else if (x >= rect.x0 && x <= rect.x1 && y >= rect.y0 && y <= rect.y1) { dragMode = "rect"; lastPtr = [x, y]; }
    if (dragMode) cv.setPointerCapture(e.pointerId);
  });
  cv.addEventListener("pointermove", e => {
    if (!dragMode) return;
    const [x, y] = toPt(e);
    if (dragMode === "vertex") subj[dragV] = [x, y];
    else {
      const dx = x - lastPtr[0], dy = y - lastPtr[1];
      const w = rect.x1 - rect.x0, h = rect.y1 - rect.y0;
      rect.x0 = Math.max(10, Math.min(W - 10 - w, rect.x0 + dx));
      rect.y0 = Math.max(10, Math.min(H - 10 - h, rect.y0 + dy));
      rect.x1 = rect.x0 + w; rect.y1 = rect.y0 + h;
      lastPtr = [x, y];
    }
    draw();
  });
  cv.addEventListener("pointerup", () => { dragMode = null; dragV = -1; });
  cv.addEventListener("pointercancel", () => { dragMode = null; dragV = -1; });

  document.querySelectorAll("#shapeGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#shapeGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    shapeKind = btn.dataset.shape;
    subj = makeShape(shapeKind);
    draw();
  }));
  document.getElementById("btnReset").addEventListener("click", () => {
    rect = { x0: 190, y0: 115, x1: 450, y1: 335 };
    subj = makeShape(shapeKind);
    draw();
  });
  draw();
}

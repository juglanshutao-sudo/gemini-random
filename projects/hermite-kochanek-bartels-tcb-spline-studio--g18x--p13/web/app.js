// Kochanek-Bartels TCB Spline Studio — Draggable Control Knots + Exact Incoming/Outgoing Tangents
const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
const ctx = cv ? cv.getContext("2d") : null;
const W = 640, H = 420;
let pts = [[70, 310], [180, 110], [315, 290], [455, 95], [570, 260]];
let dragIdx = -1, showTan = true;

function computeTangents(P, T, C, B) {
  const n = P.length, dOut = [], dIn = [];
  for (let i = 0; i < n; i++) {
    const prev = P[Math.max(0, i - 1)], cur = P[i], next = P[Math.min(n - 1, i + 1)];
    const a1 = ((1 - T) * (1 + C) * (1 + B)) / 2, b1 = ((1 - T) * (1 - C) * (1 - B)) / 2;
    const a2 = ((1 - T) * (1 - C) * (1 + B)) / 2, b2 = ((1 - T) * (1 + C) * (1 - B)) / 2;
    dOut.push([a1 * (cur[0] - prev[0]) + b1 * (next[0] - cur[0]), a1 * (cur[1] - prev[1]) + b1 * (next[1] - cur[1])]);
    dIn.push([a2 * (cur[0] - prev[0]) + b2 * (next[0] - cur[0]), a2 * (cur[1] - prev[1]) + b2 * (next[1] - cur[1])]);
  }
  return { dOut, dIn };
}

function draw() {
  if (!ctx) return;
  const T = parseFloat(document.getElementById("t").value);
  const C = parseFloat(document.getElementById("c").value);
  const B = parseFloat(document.getElementById("b").value);
  document.getElementById("mT").textContent = T.toFixed(1);
  document.getElementById("mC").textContent = C.toFixed(1);
  document.getElementById("mB").textContent = B.toFixed(1);

  ctx.fillStyle = "#fcfbf8";
  ctx.fillRect(0, 0, W, H);
  ctx.strokeStyle = "rgba(30, 41, 59, 0.06)";
  ctx.lineWidth = 1;
  for (let x = 40; x < W; x += 40) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
  for (let y = 40; y < H; y += 40) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }

  // Control polygon
  ctx.strokeStyle = "rgba(30, 41, 59, 0.25)";
  ctx.setLineDash([5, 4]);
  ctx.beginPath();
  pts.forEach(([x, y], i) => (i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)));
  ctx.stroke();
  ctx.setLineDash([]);

  const { dOut, dIn } = computeTangents(pts, T, C, B);
  ctx.strokeStyle = "#b91c1c";
  ctx.lineWidth = 2.8;
  ctx.beginPath();
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[i], p1 = pts[i + 1], m0 = dOut[i], m1 = dIn[i + 1];
    for (let s = 0; s <= 32; s++) {
      const u = s / 32, u2 = u * u, u3 = u2 * u;
      const h00 = 2 * u3 - 3 * u2 + 1, h10 = u3 - 2 * u2 + u, h01 = -2 * u3 + 3 * u2, h11 = u3 - u2;
      const x = h00 * p0[0] + h10 * m0[0] + h01 * p1[0] + h11 * m1[0];
      const y = h00 * p0[1] + h10 * m0[1] + h01 * p1[1] + h11 * m1[1];
      if (i === 0 && s === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
  }
  ctx.stroke();

  if (showTan) {
    for (let i = 0; i < pts.length; i++) {
      const [x, y] = pts[i];
      ctx.strokeStyle = "#0f766e"; ctx.lineWidth = 1.4;
      ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + dOut[i][0] * 0.35, y + dOut[i][1] * 0.35); ctx.stroke();
      ctx.strokeStyle = "#2563eb";
      ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - dIn[i][0] * 0.35, y - dIn[i][1] * 0.35); ctx.stroke();
    }
  }

  pts.forEach(([x, y], i) => {
    ctx.fillStyle = "#1e293b";
    ctx.beginPath(); ctx.arc(x, y, 8, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 2; ctx.stroke();
    ctx.fillStyle = "#ffffff"; ctx.font = "bold 10px ui-monospace, monospace";
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText(String(i + 1), x, y + 0.5);
  });
}

if (cv) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = W * dpr; cv.height = H * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  const toCanvas = e => {
    const r = cv.getBoundingClientRect();
    return [Math.max(16, Math.min(W - 16, ((e.clientX - r.left) / r.width) * W)),
            Math.max(16, Math.min(H - 16, ((e.clientY - r.top) / r.height) * H))];
  };
  cv.addEventListener("pointerdown", e => {
    const [x, y] = toCanvas(e);
    dragIdx = pts.findIndex(p => Math.hypot(p[0] - x, p[1] - y) < 18);
    if (dragIdx >= 0) cv.setPointerCapture(e.pointerId);
  });
  cv.addEventListener("pointermove", e => {
    if (dragIdx < 0) return;
    pts[dragIdx] = toCanvas(e);
    draw();
  });
  cv.addEventListener("pointerup", () => { dragIdx = -1; });
  cv.addEventListener("pointercancel", () => { dragIdx = -1; });

  const clearBtns = () => document.querySelectorAll(".actions button").forEach(b => b.setAttribute("aria-pressed", "false"));
  ["t", "c", "b"].forEach(id => document.getElementById(id).addEventListener("input", () => { clearBtns(); draw(); }));
  document.querySelectorAll(".actions button").forEach(btn => btn.addEventListener("click", () => {
    clearBtns(); btn.setAttribute("aria-pressed", "true");
    document.getElementById("t").value = btn.dataset.t;
    document.getElementById("c").value = btn.dataset.c;
    document.getElementById("b").value = btn.dataset.b;
    draw();
  }));
  document.getElementById("chkTan").addEventListener("change", e => { showTan = e.target.checked; draw(); });
  draw();
}

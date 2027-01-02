const canvas = document.getElementById("view");
const ctx = canvas ? canvas.getContext("2d") : null;
let pts = [];

function genCoastline() {
  pts = [];
  for (let i = 0; i < 160; i++) {
    const x = 30 + (i / 159) * 700;
    const y = 230 + 95 * Math.sin(i * 0.08) + 35 * Math.cos(i * 0.31) + (Math.random() - 0.5) * 18;
    pts.push([x, y]);
  }
}

function ptSegDist(p, a, b) {
  const dx = b[0] - a[0], dy = b[1] - a[1];
  if (!dx && !dy) return Math.hypot(p[0] - a[0], p[1] - a[1]);
  const t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)));
  return Math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy));
}

function rdp(arr, eps) {
  if (arr.length <= 2) return arr;
  let maxD = -1, idx = 0;
  for (let i = 1; i < arr.length - 1; i++) {
    const d = ptSegDist(arr[i], arr[0], arr[arr.length - 1]);
    if (d > maxD) { maxD = d; idx = i; }
  }
  if (maxD > eps) return rdp(arr.slice(0, idx + 1), eps).slice(0, -1).concat(rdp(arr.slice(idx), eps));
  return [arr[0], arr[arr.length - 1]];
}

function triArea(a, b, c) {
  return 0.5 * Math.abs(a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]));
}

function vw(arr, minA) {
  const work = arr.slice();
  while (work.length > 2) {
    let bestA = Infinity, idx = -1;
    for (let i = 1; i < work.length - 1; i++) {
      const a = triArea(work[i - 1], work[i], work[i + 1]);
      if (a < bestA) { bestA = a; idx = i; }
    }
    if (bestA >= minA) break;
    work.splice(idx, 1);
  }
  return work;
}

function drawLine(arr, color, width) {
  ctx.strokeStyle = color; ctx.lineWidth = width; ctx.beginPath();
  arr.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
  ctx.stroke();
}

function render() {
  if (!ctx) return;
  const eps = Number(document.getElementById("eps").value);
  const area = Number(document.getElementById("area").value);
  const rPts = rdp(pts, eps);
  const vPts = vw(pts, area);
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  drawLine(pts, "#475569", 1.5);
  drawLine(rPts, "#38bdf8", 2.5);
  drawLine(vPts, "#34d399", 2.0);
  document.getElementById("stats").innerHTML =
    `Original: <b>${pts.length}</b> pts<br>` +
    `<span style="color:#38bdf8">RDP (ε=${eps}):</span> <b>${rPts.length}</b> pts<br>` +
    `<span style="color:#34d399">VW (A=${area}):</span> <b>${vPts.length}</b> pts`;
}

if (typeof document !== "undefined" && canvas) {
  document.getElementById("eps").addEventListener("input", render);
  document.getElementById("area").addEventListener("input", render);
  document.getElementById("regenBtn").addEventListener("click", () => { genCoastline(); render(); });
  genCoastline(); render();
}

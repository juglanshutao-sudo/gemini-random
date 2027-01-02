const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const ordEl = document.getElementById("ord");
const angEl = document.getElementById("ang");
const ordOut = document.getElementById("ordOut");
const angOut = document.getElementById("angOut");
const infoEl = document.getElementById("info");
const metricOrder = document.getElementById("metricOrder");
const metricSegs = document.getElementById("metricSegs");
const metricAngle = document.getElementById("metricAngle");
const metricDim = document.getElementById("metricDim");
const resetAngleBtn = document.getElementById("resetAngle");
const exportBtn = document.getElementById("exportSvg");

const LOGICAL_W = 840;
const LOGICAL_H = 620;
let lastPts = [];

function setupHiDPI() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = Math.round(LOGICAL_W * dpr);
  cv.height = Math.round(LOGICAL_H * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}

function expand(order) {
  let s = "A";
  for (let i = 0; i < order; i++) {
    let nxt = "";
    for (const ch of s) {
      nxt += ch === "A" ? "A-B--B+A++AA+B-" : (ch === "B" ? "+A-BB--B-A++A+B" : ch);
    }
    s = nxt;
  }
  return s;
}

function genPoints(order, deg) {
  const s = expand(order);
  const rad = deg * Math.PI / 180;
  let x = 0, y = 0, h = 0;
  const pts = [[0, 0]];
  for (const ch of s) {
    if (ch === "A" || ch === "B") {
      x += Math.cos(h);
      y += Math.sin(h);
      pts.push([x, y]);
    } else if (ch === "+") {
      h += rad;
    } else if (ch === "-") {
      h -= rad;
    }
  }
  return pts;
}

function drawHexLattice(w, h) {
  const r = 34;
  const dx = r * 1.5;
  const dy = r * Math.sqrt(3);
  ctx.save();
  ctx.strokeStyle = "rgba(217, 119, 6, 0.11)";
  ctx.lineWidth = 0.8;
  for (let col = -1; col < Math.ceil(w / dx) + 2; col++) {
    for (let row = -1; row < Math.ceil(h / dy) + 2; row++) {
      const cx = col * dx;
      const cy = row * dy + (col % 2 === 0 ? 0 : dy / 2);
      ctx.beginPath();
      for (let k = 0; k < 6; k++) {
        const a = (Math.PI / 3) * k;
        const px = cx + r * Math.cos(a);
        const py = cy + r * Math.sin(a);
        if (k === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.stroke();
    }
  }
  ctx.restore();
}

function goldFoilColor(t) {
  // Smooth burnished amber -> honeycomb gold -> pale foil highlight
  const r = Math.round(217 + (253 - 217) * t);
  const g = Math.round(119 + (230 - 119) * t);
  const b = Math.round(6 + (138 - 6) * t);
  return `rgb(${r}, ${g}, ${b})`;
}

function draw() {
  const ord = parseInt(ordEl.value, 10);
  const deg = parseFloat(angEl.value);
  lastPts = genPoints(ord, deg);

  ordOut.textContent = String(ord);
  angOut.textContent = `${deg.toFixed(deg % 1 === 0 ? 0 : 1)}°`;

  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (const [x, y] of lastPts) {
    if (x < minX) minX = x;
    if (x > maxX) maxX = x;
    if (y < minY) minY = y;
    if (y > maxY) maxY = y;
  }
  const spanX = Math.max(maxX - minX, 1e-9);
  const spanY = Math.max(maxY - minY, 1e-9);
  const pad = 38;
  const sc = Math.min((LOGICAL_W - 2 * pad) / spanX, (LOGICAL_H - 2 * pad) / spanY);
  const offX = (LOGICAL_W - (maxX - minX) * sc) / 2;
  const offY = (LOGICAL_H - (maxY - minY) * sc) / 2;

  ctx.fillStyle = "#14120d";
  ctx.fillRect(0, 0, LOGICAL_W, LOGICAL_H);
  drawHexLattice(LOGICAL_W, LOGICAL_H);

  const total = Math.max(lastPts.length - 1, 1);
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  const strokeW = ord >= 4 ? 1.15 : ord === 3 ? 1.65 : 2.3;
  for (let i = 1; i < lastPts.length; i++) {
    const t = (i - 1) / total;
    ctx.strokeStyle = goldFoilColor(t);
    ctx.lineWidth = strokeW;
    ctx.beginPath();
    ctx.moveTo(offX + (lastPts[i - 1][0] - minX) * sc, offY + (lastPts[i - 1][1] - minY) * sc);
    ctx.lineTo(offX + (lastPts[i][0] - minX) * sc, offY + (lastPts[i][1] - minY) * sc);
    ctx.stroke();
  }

  // Origin & terminal vertex anchors
  if (lastPts.length > 0) {
    const start = lastPts[0];
    const end = lastPts[lastPts.length - 1];
    ctx.beginPath();
    ctx.arc(offX + (start[0] - minX) * sc, offY + (start[1] - minY) * sc, 5, 0, Math.PI * 2);
    ctx.fillStyle = "#f6f1e5";
    ctx.fill();
    ctx.strokeStyle = "#f5b841";
    ctx.lineWidth = 2;
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(offX + (end[0] - minX) * sc, offY + (end[1] - minY) * sc, 5, 0, Math.PI * 2);
    ctx.fillStyle = "#d97706";
    ctx.fill();
    ctx.strokeStyle = "#fde68a";
    ctx.lineWidth = 1.5;
    ctx.stroke();
  }

  const segs = lastPts.length - 1;
  metricOrder.textContent = String(ord);
  metricSegs.textContent = String(segs);
  metricAngle.textContent = `${deg.toFixed(1)}°`;
  metricDim.textContent = Math.abs(deg - 60) < 0.01 ? "2.00" : "Deformed";
  infoEl.textContent = `Order=${ord} | Angle=${deg}° | Segments=${segs}`;
}

resetAngleBtn.addEventListener("click", () => {
  angEl.value = "60";
  draw();
});

exportBtn.addEventListener("click", () => {
  if (!lastPts.length) return;
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (const [x, y] of lastPts) {
    if (x < minX) minX = x;
    if (x > maxX) maxX = x;
    if (y < minY) minY = y;
    if (y > maxY) maxY = y;
  }
  const spanX = Math.max(maxX - minX, 1e-9);
  const spanY = Math.max(maxY - minY, 1e-9);
  const sc = Math.min(736 / spanX, 736 / spanY);
  const offX = (800 - (maxX - minX) * sc) / 2;
  const offY = (800 - (maxY - minY) * sc) / 2;
  const poly = lastPts
    .map(([x, y]) => `${(offX + (x - minX) * sc).toFixed(2)},${(offY + (y - minY) * sc).toFixed(2)}`)
    .join(" ");
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="800" height="800" viewBox="0 0 800 800"><rect width="100%" height="100%" fill="#14120d"/><polyline fill="none" stroke="#f5b841" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round" points="${poly}"/></svg>`;
  const blob = new Blob([svg], { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "gosper_flowsnake.svg";
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

ordEl.addEventListener("input", draw);
angEl.addEventListener("input", draw);

setupHiDPI();
draw();

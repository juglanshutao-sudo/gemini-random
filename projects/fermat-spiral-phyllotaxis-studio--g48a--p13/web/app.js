const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const angEl = document.getElementById("ang");
const cntEl = document.getElementById("cnt");
const aVal = document.getElementById("aVal");
const cVal = document.getElementById("cVal");
const statsEl = document.getElementById("stats");
const GOLDEN = 360 * (1 - 1 / ((1 + Math.sqrt(5)) / 2));

const LOGICAL_W = 600;
const LOGICAL_H = 520;

function resizeHiDPI() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = LOGICAL_W * dpr;
  cv.height = LOGICAL_H * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}

function seedColor(t) {
  if (t < 0.45) {
    const u = t / 0.45;
    const r = Math.round(92 + (202 - 92) * u);
    const g = Math.round(61 + (138 - 61) * u);
    const b = Math.round(12 + (4 - 12) * u);
    return `rgb(${r}, ${g}, ${b})`;
  }
  const u = (t - 0.45) / 0.55;
  const r = Math.round(202 + (47 - 202) * u);
  const g = Math.round(138 + (107 - 138) * u);
  const b = Math.round(4 + (72 - 4) * u);
  return `rgb(${r}, ${g}, ${b})`;
}

function drawCompass(cx, cy, maxR) {
  ctx.save();
  ctx.strokeStyle = "rgba(143, 137, 116, 0.28)";
  ctx.lineWidth = 0.85;
  for (const frac of [0.33, 0.66, 1.0]) {
    ctx.beginPath();
    ctx.arc(cx, cy, maxR * frac, 0, 2 * Math.PI);
    ctx.stroke();
  }
  ctx.setLineDash([3, 5]);
  ctx.beginPath();
  ctx.moveTo(cx - maxR - 14, cy);
  ctx.lineTo(cx + maxR + 14, cy);
  ctx.moveTo(cx, cy - maxR - 14);
  ctx.lineTo(cx, cy + maxR + 14);
  ctx.stroke();
  ctx.restore();
}

function draw() {
  ctx.fillStyle = "#FBF9F3";
  ctx.fillRect(0, 0, LOGICAL_W, LOGICAL_H);

  const cx = LOGICAL_W / 2;
  const cy = LOGICAL_H / 2;
  const maxR = 235;
  drawCompass(cx, cy, maxR);

  const deg = parseFloat(angEl.value);
  const n = parseInt(cntEl.value, 10);
  aVal.textContent = deg.toFixed(3);
  cVal.textContent = String(n);

  const rad = (deg * Math.PI) / 180;
  const scale = maxR / Math.sqrt(n);

  for (let i = 0; i < n; i++) {
    const t = i / n;
    const r = scale * Math.sqrt(i);
    const th = i * rad;
    const x = cx + r * Math.cos(th);
    const y = cy + r * Math.sin(th);
    const radius = 2.1 + 2.0 * t;

    ctx.fillStyle = seedColor(t);
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, 2 * Math.PI);
    ctx.fill();

    ctx.strokeStyle = "rgba(26, 46, 34, 0.28)";
    ctx.lineWidth = 0.6;
    ctx.stroke();
  }

  // Meristem center dot
  ctx.fillStyle = "#1A2E22";
  ctx.beginPath();
  ctx.arc(cx, cy, 2.2, 0, 2 * Math.PI);
  ctx.fill();

  const delta = Math.abs(deg - GOLDEN);
  const note = delta < 0.05
    ? "Optimal Fibonacci packing achieved."
    : deg < GOLDEN
      ? "Sub-golden drift: spiral spokes curve clockwise."
      : "Super-golden drift: spiral spokes curve counter-clockwise.";

  statsEl.textContent =
    `Divergence Angle: ${deg.toFixed(4)}°\n` +
    `Δ from φ-angle:   ${delta.toFixed(4)}°\n` +
    `Floret Count:     ${n}\n` +
    `Parastichy Mode:  ${delta < 0.05 && n >= 200 ? 'Fibonacci (13 · 21 · 34 · 55)' : 'Off-golden drift (skewed spirals)'}\n\n` +
    `${note}`;
}

document.getElementById("goldBtn").onclick = () => {
  angEl.value = GOLDEN.toFixed(3);
  draw();
};
angEl.oninput = draw;
cntEl.oninput = draw;
window.addEventListener("resize", () => {
  resizeHiDPI();
  draw();
});
resizeHiDPI();
draw();

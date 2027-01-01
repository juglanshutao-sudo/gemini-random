const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const angEl = document.getElementById("ang");
const cntEl = document.getElementById("cnt");
const aVal = document.getElementById("aVal");
const cVal = document.getElementById("cVal");
const statsEl = document.getElementById("stats");
const GOLDEN = 360 * (1 - 1 / ((1 + Math.sqrt(5)) / 2));

function resizeHiDPI() {
  const dpr = window.devicePixelRatio || 1;
  cv.style.width = "600px"; cv.style.height = "520px";
  cv.width = 600 * dpr; cv.height = 520 * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}

function draw() {
  ctx.clearRect(0, 0, 600, 520);
  const deg = parseFloat(angEl.value);
  const n = parseInt(cntEl.value, 10);
  aVal.textContent = deg.toFixed(2);
  cVal.textContent = String(n);
  const rad = (deg * Math.PI) / 180;
  const scale = 235 / Math.sqrt(n);
  for (let i = 0; i < n; i++) {
    const r = scale * Math.sqrt(i);
    const th = i * rad;
    const x = 300 + r * Math.cos(th);
    const y = 260 + r * Math.sin(th);
    ctx.fillStyle = `hsl(${(i * 0.45 + 35) % 360}, 85%, 62%)`;
    ctx.beginPath(); ctx.arc(x, y, 2.2 + 1.8 * (i / n), 0, 2 * Math.PI); ctx.fill();
  }
  const delta = Math.abs(deg - GOLDEN);
  statsEl.textContent = `Divergence Angle: ${deg.toFixed(4)}° (Δ from φ-angle: ${delta.toFixed(4)}°)
Fibonacci Parastichies prominent near 137.5078° (13, 21, 34, 55)`;
}

document.getElementById("goldBtn").onclick = () => { angEl.value = GOLDEN.toFixed(2); draw(); };
angEl.oninput = draw;
cntEl.oninput = draw;
window.addEventListener("resize", () => { resizeHiDPI(); draw(); });
resizeHiDPI();
draw();

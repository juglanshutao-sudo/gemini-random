const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const fxEl = document.getElementById("fx"), fyEl = document.getElementById("fy");
const phEl = document.getElementById("ph"), dmEl = document.getElementById("dm");
const presetEl = document.getElementById("preset"), statusEl = document.getElementById("status");
let lastDpr = 0;

function syncHiDPI() {
  const dpr = window.devicePixelRatio || 1;
  if (dpr !== lastDpr) {
    lastDpr = dpr;
    cv.width = Math.round(640 * dpr);
    cv.height = Math.round(480 * dpr);
    cv.style.width = "640px";
    cv.style.height = "480px";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
}

function draw() {
  syncHiDPI();
  const fx = parseFloat(fxEl.value), fy = parseFloat(fyEl.value);
  const ph = parseFloat(phEl.value), dm = parseFloat(dmEl.value);
  ctx.fillStyle = "#020617";
  ctx.fillRect(0, 0, 640, 480);
  ctx.beginPath();
  const steps = 2400, tMax = 55;
  for (let i = 0; i <= steps; i++) {
    const t = (i / steps) * tMax;
    const amp = Math.exp(-dm * t);
    const x = 320 + 220 * Math.sin(fx * t + ph) * amp;
    const y = 240 + 190 * Math.sin(fy * t) * amp;
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  }
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 1.4;
  ctx.stroke();
  statusEl.textContent = `fx=${fx.toFixed(2)}, fy=${fy.toFixed(2)}, phase=${ph.toFixed(2)} rad, damping=${dm.toFixed(3)}`;
}

presetEl.addEventListener("change", () => {
  const [a, b] = presetEl.value.split(",");
  fxEl.value = a; fyEl.value = b; draw();
});
[fxEl, fyEl, phEl, dmEl].forEach(el => el.addEventListener("input", draw));
window.addEventListener("resize", draw);
draw();

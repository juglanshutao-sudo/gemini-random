const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const modeEl = document.getElementById("mode");
const REl = document.getElementById("R");
const rEl = document.getElementById("r");
const dEl = document.getElementById("d");
const RVal = document.getElementById("RVal");
const rVal = document.getElementById("rVal");
const dVal = document.getElementById("dVal");
const statsEl = document.getElementById("stats");
const ratioValue = document.getElementById("ratioValue");
const toggleBtn = document.getElementById("toggleBtn");
const resetBtn = document.getElementById("resetBtn");

const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
let running = !reducedMotion;
let phase = 0;
let rafId = null;

function gcd(a, b) {
  let x = Math.abs(a);
  let y = Math.abs(b);
  while (y) {
    const t = x % y;
    x = y;
    y = t;
  }
  return x || 1;
}

function pointAt(R, r, d, mode, t) {
  if (mode === "epitrochoid") {
    const k = (R + r) / r;
    return [
      (R + r) * Math.cos(t) - d * Math.cos(k * t),
      (R + r) * Math.sin(t) - d * Math.sin(k * t),
    ];
  }
  const k = (R - r) / r;
  return [
    (R - r) * Math.cos(t) + d * Math.cos(k * t),
    (R - r) * Math.sin(t) - d * Math.sin(k * t),
  ];
}

function stopLoop() {
  if (rafId !== null) {
    cancelAnimationFrame(rafId);
    rafId = null;
  }
}

function startLoop() {
  stopLoop();
  if (running) {
    rafId = requestAnimationFrame(tick);
  }
}

function syncToggleLabel() {
  toggleBtn.textContent = running ? "Pause Animation" : "Resume Animation";
  toggleBtn.setAttribute("aria-pressed", String(!running));
}

function resize() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const rect = cv.getBoundingClientRect();
  const w = Math.max(240, Math.floor(rect.width));
  const h = Math.max(240, Math.floor(rect.height));
  cv.width = Math.floor(w * dpr);
  cv.height = Math.floor(h * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  render();
}

function render() {
  const rect = cv.getBoundingClientRect();
  const w = Math.max(240, rect.width);
  const h = Math.max(240, rect.height);
  const cx = w / 2;
  const cy = h / 2;

  const R = parseInt(REl.value, 10);
  const r = parseInt(rEl.value, 10);
  const d = parseFloat(dEl.value);
  const mode = modeEl.value;

  RVal.textContent = String(R);
  rVal.textContent = String(r);
  dVal.textContent = d.toFixed(1);

  const g = gcd(R, r);
  const revs = r / g;
  const lobes = R / g;
  ratioValue.textContent = `${lobes} : ${revs}`;

  const maxRad = (mode === "epitrochoid" ? R + r : Math.abs(R - r)) + d;
  const scale = (Math.min(w, h) * 0.42) / Math.max(1, maxRad);

  ctx.clearRect(0, 0, w, h);

  // Machined watchmaker drafting plate background
  ctx.fillStyle = "#F8F9FB";
  ctx.fillRect(0, 0, w, h);

  // Subtle concentric datum rings & crosshairs
  const plateR = Math.min(w, h) * 0.46;
  ctx.strokeStyle = "rgba(142, 155, 174, 0.25)";
  ctx.lineWidth = 0.8;
  ctx.beginPath();
  ctx.moveTo(cx - plateR, cy);
  ctx.lineTo(cx + plateR, cy);
  ctx.moveTo(cx, cy - plateR);
  ctx.lineTo(cx, cy + plateR);
  ctx.stroke();

  ctx.beginPath();
  ctx.arc(cx, cy, plateR, 0, Math.PI * 2);
  ctx.stroke();

  // Outer dial ticks
  for (let deg = 0; deg < 360; deg += 15) {
    const a = (deg * Math.PI) / 180;
    const major = deg % 90 === 0;
    const r0 = plateR - (major ? 7 : 3.5);
    ctx.strokeStyle = major ? "rgba(24, 28, 36, 0.35)" : "rgba(142, 155, 174, 0.38)";
    ctx.beginPath();
    ctx.moveTo(cx + r0 * Math.cos(a), cy + r0 * Math.sin(a));
    ctx.lineTo(cx + plateR * Math.cos(a), cy + plateR * Math.sin(a));
    ctx.stroke();
  }

  // Fixed sun pitch circle
  ctx.strokeStyle = "rgba(142, 155, 174, 0.85)";
  ctx.lineWidth = 1.4;
  ctx.setLineDash([5, 4]);
  ctx.beginPath();
  ctx.arc(cx, cy, R * scale, 0, Math.PI * 2);
  ctx.stroke();
  ctx.setLineDash([]);

  // Full blued-steel trochoid curve
  const steps = Math.max(240, revs * 240);
  let arcLen = 0;
  ctx.strokeStyle = "#1E40AF";
  ctx.lineWidth = 2.1;
  ctx.beginPath();
  let prev = null;
  for (let i = 0; i <= steps; i++) {
    const t = (Math.PI * 2 * revs * i) / steps;
    const [x, y] = pointAt(R, r, d, mode, t);
    if (prev) arcLen += Math.hypot(x - prev[0], y - prev[1]);
    prev = [x, y];
    const px = cx + x * scale;
    const py = cy - y * scale;
    if (i === 0) ctx.moveTo(px, py);
    else ctx.lineTo(px, py);
  }
  ctx.stroke();

  // Animated planet gear & brass carrier arm
  const tCur = phase % (Math.PI * 2 * revs);
  const centerRad = mode === "epitrochoid" ? R + r : R - r;
  const gx = cx + centerRad * Math.cos(tCur) * scale;
  const gy = cy - centerRad * Math.sin(tCur) * scale;
  const [tx, ty] = pointAt(R, r, d, mode, tCur);
  const px = cx + tx * scale;
  const py = cy - ty * scale;

  ctx.strokeStyle = "rgba(143, 98, 20, 0.85)";
  ctx.lineWidth = 1.4;
  ctx.beginPath();
  ctx.arc(gx, gy, r * scale, 0, Math.PI * 2);
  ctx.stroke();

  // Center pivot cap
  ctx.fillStyle = "#181C24";
  ctx.beginPath();
  ctx.arc(gx, gy, 3, 0, Math.PI * 2);
  ctx.fill();

  // Tracing arm
  ctx.strokeStyle = "#181C24";
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.moveTo(gx, gy);
  ctx.lineTo(px, py);
  ctx.stroke();

  // Ruby-jewel tracing stylus bearing
  ctx.fillStyle = "#BE123C";
  ctx.beginPath();
  ctx.arc(px, py, 5.5, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#FFFFFF";
  ctx.beginPath();
  ctx.arc(px, py, 1.8, 0, Math.PI * 2);
  ctx.fill();

  statsEl.innerHTML =
    `<div class="stat-line"><span class="stat-key">Symmetry Lobes</span><span class="stat-val">${lobes}</span></div>` +
    `<div class="stat-line"><span class="stat-key">Closure Revolutions</span><span class="stat-val">${revs}</span></div>` +
    `<div class="stat-line"><span class="stat-key">Arc Length</span><span class="stat-val">${arcLen.toFixed(2)}</span></div>` +
    `<div class="stat-line"><span class="stat-key">Max Envelope R</span><span class="stat-val">${maxRad.toFixed(2)}</span></div>` +
    `<div class="stat-line"><span class="stat-key">GCD (R, r)</span><span class="stat-val">${g}</span></div>`;
}

function tick() {
  if (!running) {
    rafId = null;
    return;
  }
  phase += 0.024;
  render();
  rafId = requestAnimationFrame(tick);
}

toggleBtn.addEventListener("click", () => {
  running = !running;
  syncToggleLabel();
  if (running) startLoop();
  else stopLoop();
});

resetBtn.addEventListener("click", () => {
  phase = 0;
  render();
});

[modeEl, REl, rEl, dEl].forEach((el) => {
  el.addEventListener("input", render);
});

document.querySelectorAll(".btn-preset").forEach((btn) => {
  btn.addEventListener("click", () => {
    modeEl.value = btn.dataset.mode;
    REl.value = btn.dataset.rSun;
    rEl.value = btn.dataset.rPlanet;
    dEl.value = btn.dataset.d;
    phase = 0;
    render();
  });
});

document.getElementById("exportPng").addEventListener("click", () => {
  cv.toBlob((blob) => {
    if (!blob) return;
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `epitrochoid-${modeEl.value}-R${REl.value}-r${rEl.value}.png`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }, "image/png");
});

window.addEventListener("resize", resize);
syncToggleLabel();
resize();
startLoop();

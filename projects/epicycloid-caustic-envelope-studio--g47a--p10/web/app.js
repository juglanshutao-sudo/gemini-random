const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const kSlider = document.getElementById("kSlider");
const raySlider = document.getElementById("raySlider");
const mSlider = document.getElementById("mSlider");
const kVal = document.getElementById("kVal");
const rayVal = document.getElementById("rayVal");
const mVal = document.getElementById("mVal");
const statsEl = document.getElementById("stats");
const ratioBadge = document.getElementById("ratioBadge");
const toggleAnimBtn = document.getElementById("toggleAnim");

const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
let anim = !reducedMotion;
let phase = 0;
let rafId = null;

const NAMES = {
  1: "Cardioid",
  2: "Nephroid",
  3: "Ranunculoid",
  4: "Trefoil-4",
  5: "Pentacuspid",
  6: "Hexacuspid",
  7: "Heptacuspid",
  8: "Octacuspid",
};

function stopLoop() {
  if (rafId !== null) {
    cancelAnimationFrame(rafId);
    rafId = null;
  }
}

function startLoop() {
  stopLoop();
  if (anim) {
    rafId = requestAnimationFrame(tick);
  }
}

function syncToggleLabel() {
  toggleAnimBtn.textContent = anim ? "Pause Rolling" : "Resume Rolling";
  toggleAnimBtn.setAttribute("aria-pressed", String(!anim));
}

function resize() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const rect = cv.getBoundingClientRect();
  const w = Math.max(240, Math.floor(rect.width));
  const h = Math.max(240, Math.floor(rect.height));
  cv.width = Math.floor(w * dpr);
  cv.height = Math.floor(h * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  renderFrame();
}

function renderFrame() {
  const rect = cv.getBoundingClientRect();
  const w = Math.max(240, rect.width);
  const h = Math.max(240, rect.height);
  const cx = w / 2;
  const cy = h / 2;
  const k = parseInt(kSlider.value, 10);
  const rays = parseInt(raySlider.value, 10);
  const mult = parseFloat(mSlider.value);

  kVal.textContent = String(k);
  rayVal.textContent = String(rays);
  mVal.textContent = mult.toFixed(1);
  const label = NAMES[k] || `${k}-cusp`;
  ratioBadge.textContent = `k = ${k} \u00b7 ${label}`;

  ctx.clearRect(0, 0, w, h);

  // Warm espresso backdrop with subtle optical vignette
  const bgGrad = ctx.createRadialGradient(cx, cy, 8, cx, cy, Math.max(w, h) * 0.58);
  bgGrad.addColorStop(0, "#1D1712");
  bgGrad.addColorStop(0.7, "#110E0B");
  bgGrad.addColorStop(1, "#0C0A09");
  ctx.fillStyle = bgGrad;
  ctx.fillRect(0, 0, w, h);

  const maxR = Math.min(w, h) * 0.43;
  const r = maxR / (k + 2);
  const R = k * r;

  // Calibrated brass degree bezel around the coffee-cup rim
  ctx.strokeStyle = "rgba(184, 152, 92, 0.34)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.arc(cx, cy, maxR, 0, 2 * Math.PI);
  ctx.stroke();

  for (let deg = 0; deg < 360; deg += 15) {
    const a = (deg * Math.PI) / 180;
    const major = deg % 45 === 0;
    const inner = maxR - (major ? 8 : 4);
    ctx.strokeStyle = major ? "rgba(245, 196, 81, 0.42)" : "rgba(184, 152, 92, 0.22)";
    ctx.lineWidth = major ? 1.2 : 0.8;
    ctx.beginPath();
    ctx.moveTo(cx + inner * Math.cos(a), cy + inner * Math.sin(a));
    ctx.lineTo(cx + maxR * Math.cos(a), cy + maxR * Math.sin(a));
    ctx.stroke();
  }

  // Optical caustic chords (reflective amber rays)
  ctx.strokeStyle = "rgba(217, 119, 6, 0.34)";
  ctx.lineWidth = 0.95;
  ctx.beginPath();
  for (let i = 0; i < rays; i++) {
    const a1 = (2 * Math.PI * i) / rays;
    const a2 = mult * a1;
    ctx.moveTo(cx + maxR * Math.cos(a1), cy + maxR * Math.sin(a1));
    ctx.lineTo(cx + maxR * Math.cos(a2), cy + maxR * Math.sin(a2));
  }
  ctx.stroke();

  // Fixed inner reference circle
  ctx.strokeStyle = "rgba(184, 171, 160, 0.4)";
  ctx.lineWidth = 1.2;
  ctx.setLineDash([4, 4]);
  ctx.beginPath();
  ctx.arc(cx, cy, R, 0, 2 * Math.PI);
  ctx.stroke();
  ctx.setLineDash([]);

  // Epicycloid golden caustic envelope
  ctx.strokeStyle = "#F5C451";
  ctx.lineWidth = 2.4;
  ctx.beginPath();
  const steps = 720;
  for (let i = 0; i <= steps; i++) {
    const t = (2 * Math.PI * i) / steps;
    const x = cx + (R + r) * Math.cos(t) - r * Math.cos(((R + r) / r) * t);
    const y = cy + (R + r) * Math.sin(t) - r * Math.sin(((R + r) / r) * t);
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.stroke();

  // Rolling circle and copper focal stylus
  const rcX = cx + (R + r) * Math.cos(phase);
  const rcY = cy + (R + r) * Math.sin(phase);
  const ptX = rcX - r * Math.cos(((R + r) / r) * phase);
  const ptY = rcY - r * Math.sin(((R + r) / r) * phase);

  ctx.strokeStyle = "rgba(212, 132, 90, 0.85)";
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.arc(rcX, rcY, r, 0, 2 * Math.PI);
  ctx.stroke();

  ctx.beginPath();
  ctx.moveTo(rcX, rcY);
  ctx.lineTo(ptX, ptY);
  ctx.stroke();

  ctx.fillStyle = "#F5EFE6";
  ctx.beginPath();
  ctx.arc(ptX, ptY, 4.5, 0, 2 * Math.PI);
  ctx.fill();
  ctx.strokeStyle = "#D4845A";
  ctx.lineWidth = 2;
  ctx.stroke();

  const arcLen = 8 * (k + 1);
  const area = Math.PI * (k + 1) * (k + 2);
  statsEl.textContent =
    `Curve:       ${label} (k = ${k})\n` +
    `Arc Length:  ${arcLen.toFixed(2)} * r\n` +
    `Area:        ${area.toFixed(2)} * r^2\n` +
    `Envelope m:  ${mult.toFixed(1)} (${rays} rays)\n` +
    `Phase:       ${((phase * 180) / Math.PI).toFixed(0)} deg`;
}

function tick() {
  if (!anim) {
    rafId = null;
    return;
  }
  phase = (phase + 0.014) % (2 * Math.PI);
  renderFrame();
  rafId = requestAnimationFrame(tick);
}

[kSlider, raySlider, mSlider].forEach((el) => {
  el.addEventListener("input", renderFrame);
});

toggleAnimBtn.addEventListener("click", () => {
  anim = !anim;
  syncToggleLabel();
  if (anim) startLoop();
  else stopLoop();
});

document.getElementById("presetCardioid").addEventListener("click", () => {
  kSlider.value = "1";
  mSlider.value = "2";
  renderFrame();
});

document.getElementById("presetNephroid").addEventListener("click", () => {
  kSlider.value = "2";
  mSlider.value = "3";
  renderFrame();
});

document.getElementById("presetRanunculoid").addEventListener("click", () => {
  kSlider.value = "3";
  mSlider.value = "4";
  renderFrame();
});

document.getElementById("exportPng").addEventListener("click", () => {
  cv.toBlob((blob) => {
    if (!blob) return;
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `epicycloid-caustic-k${kSlider.value}-m${mSlider.value}.png`;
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

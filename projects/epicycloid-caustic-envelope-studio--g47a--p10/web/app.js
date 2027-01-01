const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const kSlider = document.getElementById("kSlider");
const raySlider = document.getElementById("raySlider");
const mSlider = document.getElementById("mSlider");
const statsEl = document.getElementById("stats");
let anim = true;
let phase = 0;
let rafId = null;

function resize() {
  const dpr = window.devicePixelRatio || 1;
  const rect = cv.getBoundingClientRect();
  cv.width = Math.max(300, Math.floor(rect.width * dpr));
  cv.height = Math.max(300, Math.floor(rect.height * dpr));
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  renderFrame();
}

function renderFrame() {
  const rect = cv.getBoundingClientRect();
  const w = rect.width, h = rect.height;
  const cx = w / 2, cy = h / 2;
  const k = parseInt(kSlider.value, 10);
  const rays = parseInt(raySlider.value, 10);
  const mult = parseFloat(mSlider.value);
  document.getElementById("kVal").textContent = String(k);
  document.getElementById("rayVal").textContent = String(rays);
  document.getElementById("mVal").textContent = mult.toFixed(1);

  ctx.clearRect(0, 0, w, h);
  const maxR = Math.min(w, h) * 0.43;
  const r = maxR / (k + 2);
  const R = k * r;

  ctx.strokeStyle = "rgba(251, 191, 36, 0.28)";
  ctx.lineWidth = 1;
  for (let i = 0; i < rays; i++) {
    const a1 = (2 * Math.PI * i) / rays;
    const a2 = mult * a1;
    ctx.beginPath();
    ctx.moveTo(cx + maxR * Math.cos(a1), cy + maxR * Math.sin(a1));
    ctx.lineTo(cx + maxR * Math.cos(a2), cy + maxR * Math.sin(a2));
    ctx.stroke();
  }

  ctx.strokeStyle = "rgba(148, 163, 184, 0.45)";
  ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.arc(cx, cy, R, 0, 2 * Math.PI); ctx.stroke();

  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 2.4;
  ctx.beginPath();
  const steps = 720;
  for (let i = 0; i <= steps; i++) {
    const t = (2 * Math.PI * i) / steps;
    const x = cx + (R + r) * Math.cos(t) - r * Math.cos(((R + r) / r) * t);
    const y = cy + (R + r) * Math.sin(t) - r * Math.sin(((R + r) / r) * t);
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  }
  ctx.stroke();

  const rcX = cx + (R + r) * Math.cos(phase);
  const rcY = cy + (R + r) * Math.sin(phase);
  const ptX = rcX - r * Math.cos(((R + r) / r) * phase);
  const ptY = rcY - r * Math.sin(((R + r) / r) * phase);
  ctx.strokeStyle = "#f472b6";
  ctx.beginPath(); ctx.arc(rcX, rcY, r, 0, 2 * Math.PI); ctx.stroke();
  ctx.fillStyle = "#f472b6";
  ctx.beginPath(); ctx.arc(ptX, ptY, 4.5, 0, 2 * Math.PI); ctx.fill();

  const arcLen = 8 * (k + 1);
  const area = Math.PI * (k + 1) * (k + 2);
  statsEl.textContent = `Cusps k=${k} | Arc Length = ${arcLen.toFixed(2)}*r\nArea = ${area.toFixed(2)}*r^2 | Envelope m=${mult.toFixed(1)}`;
}

function tick() {
  if (!anim) { rafId = null; return; }
  phase = (phase + 0.015) % (2 * Math.PI);
  renderFrame();
  rafId = requestAnimationFrame(tick);
}

[kSlider, raySlider, mSlider].forEach((el) => el.addEventListener("input", renderFrame));
document.getElementById("toggleAnim").addEventListener("click", (e) => {
  anim = !anim;
  e.target.textContent = anim ? "Pause Rolling" : "Resume Rolling";
  if (anim && rafId === null) rafId = requestAnimationFrame(tick);
});
document.getElementById("presetNephroid").addEventListener("click", () => { kSlider.value = "2"; mSlider.value = "3"; renderFrame(); });
document.getElementById("presetCardioid").addEventListener("click", () => { kSlider.value = "1"; mSlider.value = "2"; renderFrame(); });
window.addEventListener("resize", resize);
resize();
rafId = requestAnimationFrame(tick);

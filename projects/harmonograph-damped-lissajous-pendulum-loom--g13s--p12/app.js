const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");

const presetEl = document.getElementById("preset");
const inkStyleEl = document.getElementById("inkStyle");
const f1El = document.getElementById("f1");
const f3El = document.getElementById("f3");
const p1El = document.getElementById("p1");
const p3El = document.getElementById("p3");
const rotEl = document.getElementById("rot");
const detEl = document.getElementById("det");
const dampEl = document.getElementById("damp");
const ratioReadoutEl = document.getElementById("ratioReadout");
const statusTextEl = document.getElementById("statusText");

const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

let pts = [];
let animIdx = 0;
let animHandle = null;

function stopAnim() {
  if (animHandle !== null) {
    cancelAnimationFrame(animHandle);
    animHandle = null;
  }
}

function getInkHex() {
  return inkStyleEl ? inkStyleEl.value : "#1E3A5F";
}

function hexToRgba(hex, alpha) {
  const clean = hex.replace("#", "");
  const r = parseInt(clean.slice(0, 2), 16);
  const g = parseInt(clean.slice(2, 4), 16);
  const b = parseInt(clean.slice(4, 6), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

function computePoints() {
  const f1 = parseFloat(f1El.value);
  const f3 = parseFloat(f3El.value);
  const p1 = parseFloat(p1El.value);
  const p3 = parseFloat(p3El.value);
  const rot = parseFloat(rotEl.value);
  const det = parseFloat(detEl.value);
  const d = parseFloat(dampEl.value);

  document.getElementById("vF1").textContent = f1.toFixed(2);
  document.getElementById("vF3").textContent = f3.toFixed(2);
  document.getElementById("vP1").textContent = p1.toFixed(2);
  document.getElementById("vP3").textContent = p3.toFixed(2);
  document.getElementById("vRot").textContent = rot.toFixed(2);
  document.getElementById("vDet").textContent = det.toFixed(3);
  document.getElementById("vDamp").textContent = d.toFixed(3);
  ratioReadoutEl.textContent = `${f1.toFixed(2)} : ${f3.toFixed(2)}`;

  const raw = [];
  const steps = 6000;
  const dt = 60 / steps;
  let maxR = 1e-6;

  for (let i = 0; i <= steps; i++) {
    const t = i * dt;
    const e = Math.exp(-d * t);
    const x = e * (Math.sin(f1 * t + p1) + 0.8 * Math.sin((f3 + det) * t + Math.PI / 2) + rot * Math.cos(0.45 * t));
    const y = e * (Math.sin((f1 + det) * t + p3) + 0.8 * Math.sin(f3 * t) + rot * Math.sin(0.45 * t));
    maxR = Math.max(maxR, Math.abs(x), Math.abs(y));
    raw.push([x, y]);
  }

  const sc = 328 / maxR;
  pts = raw.map(([x, y]) => [380 + x * sc, 380 + y * sc]);
}

function drawPlateBackground() {
  ctx.fillStyle = "#FFFDF8";
  ctx.fillRect(0, 0, cv.width, cv.height);

  // Subtle brass engraving calibration hairline & registration ticks
  ctx.strokeStyle = "rgba(161, 98, 7, 0.22)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.arc(380, 380, 352, 0, Math.PI * 2);
  ctx.stroke();

  ctx.strokeStyle = "rgba(161, 98, 7, 0.14)";
  ctx.beginPath();
  ctx.moveTo(380, 18);
  ctx.lineTo(380, 38);
  ctx.moveTo(380, 722);
  ctx.lineTo(380, 742);
  ctx.moveTo(18, 380);
  ctx.lineTo(38, 380);
  ctx.moveTo(722, 380);
  ctx.lineTo(742, 380);
  ctx.stroke();

  // Soft hairline crosshairs
  ctx.strokeStyle = "rgba(35, 29, 24, 0.06)";
  ctx.beginPath();
  ctx.moveTo(380, 38);
  ctx.lineTo(380, 722);
  ctx.moveTo(38, 380);
  ctx.lineTo(722, 380);
  ctx.stroke();
}

function drawInstant() {
  stopAnim();
  computePoints();
  drawPlateBackground();

  ctx.strokeStyle = hexToRgba(getInkHex(), 0.62);
  ctx.lineWidth = 0.85;
  ctx.beginPath();
  for (let i = 0; i < pts.length; i++) {
    if (i === 0) ctx.moveTo(pts[i][0], pts[i][1]);
    else ctx.lineTo(pts[i][0], pts[i][1]);
  }
  ctx.stroke();
  statusTextEl.textContent = "6,000 samples · Plate complete";
}

function drawAnimated() {
  stopAnim();
  if (reducedMotion) {
    drawInstant();
    return;
  }
  computePoints();
  drawPlateBackground();
  animIdx = 1;
  const strokeColor = hexToRgba(getInkHex(), 0.62);
  statusTextEl.textContent = "Engraving in progress…";

  function step() {
    ctx.strokeStyle = strokeColor;
    ctx.lineWidth = 0.85;
    ctx.beginPath();
    ctx.moveTo(pts[animIdx - 1][0], pts[animIdx - 1][1]);
    const end = Math.min(pts.length, animIdx + 55);
    for (let i = animIdx; i < end; i++) {
      ctx.lineTo(pts[i][0], pts[i][1]);
    }
    ctx.stroke();
    animIdx = end;

    if (animIdx < pts.length) {
      statusTextEl.textContent = `Engraving ${Math.round((animIdx / pts.length) * 100)}%…`;
      animHandle = requestAnimationFrame(step);
    } else {
      animHandle = null;
      statusTextEl.textContent = "6,000 samples · Plate complete";
    }
  }
  animHandle = requestAnimationFrame(step);
}

presetEl.addEventListener("change", (e) => {
  const map = { fifth: [2, 3], fourth: [3, 4], third: [4, 5], octave: [2, 4] };
  const [a, b] = map[e.target.value];
  f1El.value = a;
  f3El.value = b;
  drawInstant();
});

inkStyleEl.addEventListener("change", drawInstant);
[f1El, f3El, p1El, p3El, rotEl, detEl, dampEl].forEach((el) => {
  el.addEventListener("input", drawInstant);
});

document.getElementById("animBtn").addEventListener("click", drawAnimated);
document.getElementById("instantBtn").addEventListener("click", drawInstant);
document.getElementById("exportSvg").addEventListener("click", () => {
  const ink = getInkHex();
  const path = pts.map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1)).join(" ");
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 760"><rect width="100%" height="100%" fill="#FFFDF8"/><circle cx="380" cy="380" r="352" fill="none" stroke="#A16207" stroke-opacity="0.25" stroke-width="1"/><path d="${path}" fill="none" stroke="${ink}" stroke-width="0.7"/></svg>`;
  const url = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = "harmonograph.svg";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

drawInstant();

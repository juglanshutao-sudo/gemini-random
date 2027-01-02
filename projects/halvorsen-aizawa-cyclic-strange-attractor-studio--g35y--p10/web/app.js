const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");

const sysEl = document.getElementById("sys");
const aEl = document.getElementById("paramA");
const aValEl = document.getElementById("paramAVal");
const stepsEl = document.getElementById("steps");
const stepsValEl = document.getElementById("stepsVal");
const yawEl = document.getElementById("yaw");
const yawValEl = document.getElementById("yawVal");
const pitchEl = document.getElementById("pitch");
const pitchValEl = document.getElementById("pitchVal");
const zoomEl = document.getElementById("zoom");
const zoomValEl = document.getElementById("zoomVal");
const twinToggleEl = document.getElementById("twinToggle");
const orbitToggleEl = document.getElementById("orbitToggle");
const statsEl = document.getElementById("stats");
const mSpeedEl = document.getElementById("mSpeed");
const mRadiusEl = document.getElementById("mRadius");
const mDeltaEl = document.getElementById("mDelta");
const mStatusEl = document.getElementById("mStatus");

const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
if (reducedMotion) {
  orbitToggleEl.checked = false;
}

let cachedPts = [];
let cachedTwin = [];
let cachedSpeeds = [];
let cachedMeta = { sys: "halvorsen", a: 1.4, diverged: false, maxSpeed: 0, maxRadius: 0, finalDelta: 0 };
let rafId = null;
let lastFrameTime = 0;

function syncBounds() {
  if (sysEl.value === "halvorsen") {
    aEl.min = "1.2";
    aEl.max = "1.9";
    aEl.step = "0.02";
    aEl.value = "1.4";
  } else {
    aEl.min = "0.8";
    aEl.max = "1.1";
    aEl.step = "0.01";
    aEl.value = "0.95";
  }
}

function deriv(sys, x, y, z, a) {
  if (sys === "halvorsen") {
    return [
      -a * x - 4 * y - 4 * z - y * y,
      -a * y - 4 * z - 4 * x - z * z,
      -a * z - 4 * x - 4 * y - x * x
    ];
  }
  const b = 0.7;
  const c = 0.6;
  const d = 3.5;
  const e = 0.25;
  const f = 0.1;
  return [
    (z - b) * x - d * y,
    d * x + (z - b) * y,
    c + a * z - (z * z * z) / 3 - (x * x + y * y) * (1 + e * z) + f * z * x * x * x
  ];
}

function stepRK4(sys, s, dt, a) {
  const k1 = deriv(sys, s[0], s[1], s[2], a);
  const k2 = deriv(sys, s[0] + 0.5 * dt * k1[0], s[1] + 0.5 * dt * k1[1], s[2] + 0.5 * dt * k1[2], a);
  const k3 = deriv(sys, s[0] + 0.5 * dt * k2[0], s[1] + 0.5 * dt * k2[1], s[2] + 0.5 * dt * k2[2], a);
  const k4 = deriv(sys, s[0] + dt * k3[0], s[1] + dt * k3[1], s[2] + dt * k3[2], a);
  return [
    s[0] + (dt / 6) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]),
    s[1] + (dt / 6) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]),
    s[2] + (dt / 6) * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2])
  ];
}

function integrate() {
  const sys = sysEl.value;
  const a = parseFloat(aEl.value);
  const N = parseInt(stepsEl.value, 10);
  const dt = 0.005;

  let s = sys === "halvorsen" ? [-1.48, -1.51, 2.04] : [0.1, 0, 0];
  let sTwin = [s[0] + 0.001, s[1], s[2]];

  const pts = [s];
  const twin = [sTwin];
  const speeds = [0];
  let diverged = false;
  let maxSpeed = 0;
  let maxRadius = Math.hypot(s[0], s[1], s[2]);

  for (let i = 0; i < N; i++) {
    const next = stepRK4(sys, s, dt, a);
    const nextTwin = stepRK4(sys, sTwin, dt, a);

    if (
      !Number.isFinite(next[0]) ||
      !Number.isFinite(next[1]) ||
      !Number.isFinite(next[2]) ||
      Math.abs(next[0]) > 1e4
    ) {
      diverged = true;
      break;
    }

    const spd = Math.hypot(next[0] - s[0], next[1] - s[1], next[2] - s[2]) / dt;
    const rad = Math.hypot(next[0], next[1], next[2]);
    if (spd > maxSpeed) maxSpeed = spd;
    if (rad > maxRadius) maxRadius = rad;

    pts.push(next);
    speeds.push(spd);
    s = next;

    if (Number.isFinite(nextTwin[0]) && Number.isFinite(nextTwin[1]) && Number.isFinite(nextTwin[2])) {
      twin.push(nextTwin);
      sTwin = nextTwin;
    }
  }

  const lastP = pts[pts.length - 1];
  const lastT = twin[twin.length - 1];
  const finalDelta = Math.hypot(lastP[0] - lastT[0], lastP[1] - lastT[1], lastP[2] - lastT[2]);

  cachedPts = pts;
  cachedTwin = twin;
  cachedSpeeds = speeds;
  cachedMeta = { sys, a, diverged, maxSpeed, maxRadius, finalDelta };
}

function project(p, cy, sy, cp, sp, scale, cx, cyCenter) {
  const rx = p[0] * cy - p[1] * sy;
  const ry = p[0] * sy + p[1] * cy;
  const rz = p[2] * cp - ry * sp;
  const depth = p[2] * sp + ry * cp;
  const persp = 1 / (1 + depth * (cachedMeta.sys === "halvorsen" ? 0.018 : 0.14));
  return [cx + rx * scale * persp, cyCenter - rz * scale * persp];
}

function velocityColor(norm) {
  const t = Math.max(0, Math.min(1, norm));
  // Cyan (#38BDF8: 56,189,248) -> Solar Amber (#F59E0B: 245,158,11)
  const r = Math.round(56 + (245 - 56) * t);
  const g = Math.round(189 + (158 - 189) * t);
  const b = Math.round(248 + (11 - 248) * t);
  return `rgb(${r},${g},${b})`;
}

function updateLabels() {
  aValEl.textContent = parseFloat(aEl.value).toFixed(2);
  stepsValEl.textContent = stepsEl.value;
  yawValEl.textContent = parseFloat(yawEl.value).toFixed(2);
  pitchValEl.textContent = parseFloat(pitchEl.value).toFixed(2);
  zoomValEl.textContent = `${parseFloat(zoomEl.value).toFixed(2)}×`;
}

function updateTelemetry() {
  const { sys, a, diverged, maxSpeed, maxRadius, finalDelta } = cachedMeta;
  statsEl.textContent = `System=${sys} | a=${a.toFixed(2)} | pts=${cachedPts.length}${diverged ? " (diverged)" : ""}`;
  mSpeedEl.textContent = maxSpeed.toFixed(2);
  mRadiusEl.textContent = maxRadius.toFixed(2);
  mDeltaEl.textContent = twinToggleEl.checked ? finalDelta.toFixed(3) : "Off";
  mStatusEl.textContent = diverged ? "Diverged" : "Bounded";
  mStatusEl.className = `mono ${diverged ? "is-warn" : "is-ok"}`;
}

function drawScene() {
  updateLabels();
  const w = cv.width;
  const h = cv.height;
  const cx = w / 2;
  const cyCenter = h / 2;

  ctx.fillStyle = "#090C14";
  ctx.fillRect(0, 0, w, h);

  // Subtle observatory reticle
  ctx.strokeStyle = "rgba(148, 163, 184, 0.12)";
  ctx.lineWidth = 1;
  [120, 220].forEach((radius) => {
    ctx.beginPath();
    ctx.arc(cx, cyCenter, radius, 0, Math.PI * 2);
    ctx.stroke();
  });
  ctx.beginPath();
  ctx.moveTo(cx - 240, cyCenter);
  ctx.lineTo(cx + 240, cyCenter);
  ctx.moveTo(cx, cyCenter - 240);
  ctx.lineTo(cx, cyCenter + 240);
  ctx.stroke();

  const yaw = parseFloat(yawEl.value);
  const pitch = parseFloat(pitchEl.value);
  const zoom = parseFloat(zoomEl.value);
  const cy = Math.cos(yaw);
  const sy = Math.sin(yaw);
  const cp = Math.cos(pitch);
  const sp = Math.sin(pitch);
  const baseScale = cachedMeta.sys === "halvorsen" ? 26 : 165;
  const scale = baseScale * zoom;

  // Axis triad in corner
  const ox = 56;
  const oy = h - 56;
  const triadLen = 28;
  const axes = [
    { v: [1, 0, 0], label: "X", color: "#F59E0B" },
    { v: [0, 1, 0], label: "Y", color: "#38BDF8" },
    { v: [0, 0, 1], label: "Z", color: "#94A3B8" }
  ];
  ctx.font = '11px ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace';
  axes.forEach((ax) => {
    const [ex, ey] = project(ax.v, cy, sy, cp, sp, triadLen, ox, oy);
    ctx.strokeStyle = ax.color;
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(ox, oy);
    ctx.lineTo(ex, ey);
    ctx.stroke();
    ctx.fillStyle = ax.color;
    ctx.fillText(ax.label, ex + 4, ey + 3);
  });

  // Twin perturbed trajectory (if enabled)
  if (twinToggleEl.checked && cachedTwin.length > 1) {
    ctx.strokeStyle = "rgba(56, 189, 248, 0.34)";
    ctx.lineWidth = 0.9;
    ctx.beginPath();
    for (let i = 0; i < cachedTwin.length; i++) {
      const [px, py] = project(cachedTwin[i], cy, sy, cp, sp, scale, cx, cyCenter);
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.stroke();
  }

  // Primary velocity-colored trajectory batched in short segments for crisp performance
  const maxSpd = Math.max(cachedMeta.maxSpeed, 1e-6);
  const chunk = 16;
  ctx.lineWidth = 1.25;
  for (let i = 1; i < cachedPts.length; i += chunk) {
    const end = Math.min(cachedPts.length, i + chunk);
    ctx.strokeStyle = velocityColor(cachedSpeeds[i] / maxSpd);
    ctx.beginPath();
    const [sx0, sy0] = project(cachedPts[i - 1], cy, sy, cp, sp, scale, cx, cyCenter);
    ctx.moveTo(sx0, sy0);
    for (let j = i; j < end; j++) {
      const [px, py] = project(cachedPts[j], cy, sy, cp, sp, scale, cx, cyCenter);
      ctx.lineTo(px, py);
    }
    ctx.stroke();
  }

  // Highlight initial and current tip markers
  if (cachedPts.length > 0) {
    const [hx, hy] = project(cachedPts[cachedPts.length - 1], cy, sy, cp, sp, scale, cx, cyCenter);
    ctx.fillStyle = "#F59E0B";
    ctx.beginPath();
    ctx.arc(hx, hy, 3.2, 0, Math.PI * 2);
    ctx.fill();
  }

  updateTelemetry();
}

function render() {
  integrate();
  drawScene();
}

function stopOrbitLoop() {
  if (rafId !== null) {
    cancelAnimationFrame(rafId);
    rafId = null;
  }
}

function startOrbitLoop() {
  stopOrbitLoop();
  if (!orbitToggleEl.checked) return;
  lastFrameTime = performance.now();
  function tick(now) {
    if (!orbitToggleEl.checked) {
      rafId = null;
      return;
    }
    const dtSec = Math.min(0.1, (now - lastFrameTime) / 1000);
    lastFrameTime = now;
    const nextYaw = (parseFloat(yawEl.value) + dtSec * 0.35) % (Math.PI * 2);
    yawEl.value = nextYaw.toFixed(2);
    drawScene();
    rafId = requestAnimationFrame(tick);
  }
  rafId = requestAnimationFrame(tick);
}

// Pointer drag orbit + wheel zoom
let dragging = false;
let lastX = 0;
let lastY = 0;
cv.addEventListener("pointerdown", (e) => {
  dragging = true;
  lastX = e.clientX;
  lastY = e.clientY;
  cv.setPointerCapture(e.pointerId);
});
cv.addEventListener("pointermove", (e) => {
  if (!dragging) return;
  const dx = e.clientX - lastX;
  const dy = e.clientY - lastY;
  lastX = e.clientX;
  lastY = e.clientY;
  let yaw = (parseFloat(yawEl.value) + dx * 0.01) % (Math.PI * 2);
  if (yaw < 0) yaw += Math.PI * 2;
  const pitch = Math.max(-1.2, Math.min(1.2, parseFloat(pitchEl.value) + dy * 0.008));
  yawEl.value = yaw.toFixed(2);
  pitchEl.value = pitch.toFixed(2);
  drawScene();
});
function endDrag() {
  dragging = false;
}
cv.addEventListener("pointerup", endDrag);
cv.addEventListener("pointercancel", endDrag);
cv.addEventListener("wheel", (e) => {
  e.preventDefault();
  const nextZoom = Math.max(0.5, Math.min(2.2, parseFloat(zoomEl.value) - e.deltaY * 0.001));
  zoomEl.value = nextZoom.toFixed(2);
  drawScene();
}, { passive: false });

function triggerDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

document.getElementById("exportPng").addEventListener("click", () => {
  cv.toBlob((blob) => {
    if (blob) triggerDownload(blob, `${cachedMeta.sys}-attractor.png`);
  }, "image/png");
});

document.getElementById("exportSvg").addEventListener("click", () => {
  const w = cv.width;
  const h = cv.height;
  const yaw = parseFloat(yawEl.value);
  const pitch = parseFloat(pitchEl.value);
  const zoom = parseFloat(zoomEl.value);
  const cy = Math.cos(yaw);
  const sy = Math.sin(yaw);
  const cp = Math.cos(pitch);
  const sp = Math.sin(pitch);
  const scale = (cachedMeta.sys === "halvorsen" ? 26 : 165) * zoom;
  const pathData = cachedPts
    .map((p, i) => {
      const [px, py] = project(p, cy, sy, cp, sp, scale, w / 2, h / 2);
      return `${i === 0 ? "M" : "L"}${px.toFixed(1)} ${py.toFixed(1)}`;
    })
    .join(" ");
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}"><rect width="100%" height="100%" fill="#090C14"/><path d="${pathData}" fill="none" stroke="#F59E0B" stroke-width="1.1"/></svg>`;
  triggerDownload(new Blob([svg], { type: "image/svg+xml" }), `${cachedMeta.sys}-attractor.svg`);
});

sysEl.addEventListener("change", () => {
  syncBounds();
  render();
});
aEl.addEventListener("input", render);
stepsEl.addEventListener("input", render);
yawEl.addEventListener("input", drawScene);
pitchEl.addEventListener("input", drawScene);
zoomEl.addEventListener("input", drawScene);
twinToggleEl.addEventListener("change", drawScene);
orbitToggleEl.addEventListener("change", startOrbitLoop);
document.getElementById("rerender").addEventListener("click", render);
document.getElementById("resetCam").addEventListener("click", () => {
  yawEl.value = "0.7";
  pitchEl.value = "0.35";
  zoomEl.value = "1.0";
  drawScene();
});

syncBounds();
render();

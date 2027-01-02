const phaseC = document.getElementById("phase3d");
const traceC = document.getElementById("timeseries");
const pCtx = phaseC.getContext("2d");
const tCtx = traceC.getContext("2d");

const iSlider = document.getElementById("iext");
const rSlider = document.getElementById("rval");
const yawSlider = document.getElementById("yaw");
const iVal = document.getElementById("iextVal");
const rVal = document.getElementById("rValText");
const yawVal = document.getElementById("yawVal");

const toggleBtn = document.getElementById("toggleBtn");
const resetBtn = document.getElementById("resetBtn");
const autoRotateBtn = document.getElementById("autoRotateBtn");
const exportBtn = document.getElementById("exportBtn");
const statusBadge = document.getElementById("statusBadge");
const statusText = document.getElementById("statusText");

const valX = document.getElementById("valX");
const valZ = document.getElementById("valZ");
const valSpikes = document.getElementById("valSpikes");
const valIsi = document.getElementById("valIsi");
const valTime = document.getElementById("valTime");
const presetButtons = Array.from(document.querySelectorAll(".btn-chip"));

const COLORS = {
  scopeBg: "#090D12",
  graticule: "rgba(148, 163, 184, 0.14)",
  axisText: "#94A3B8",
  spike: "#F59E0B",
  adapt: "#34D399",
  burst: "#FB7185",
};

const prefersReducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

let x = -1.2;
let y = -6.0;
let z = 2.0;
let I = parseFloat(iSlider.value);
let r = parseFloat(rSlider.value);
let yaw = parseFloat(yawSlider.value);
let pitch = 0.25;
let running = true;
let diverged = false;
let autoRotate = !prefersReducedMotion;

let pts = [];
let xHist = [];
let zHist = [];
let spikeIdx = [];
let spikeTimes = [];
let simTime = 0;
let armed = true;

const DT = 0.02;
const MAX_PTS = 2400;
const MAX_HIST = 600;
let lastFrame = performance.now();
let accum = 0;
let rafId = null;

let isDragging = false;
let dragStartX = 0;
let dragStartY = 0;
let dragStartYaw = 0;
let dragStartPitch = 0;

function updateStatus() {
  statusBadge.classList.remove("status-running", "status-paused", "status-diverged");
  if (diverged) {
    statusBadge.classList.add("status-diverged");
    statusText.textContent = "DIVERGED";
    toggleBtn.textContent = "Paused";
    toggleBtn.setAttribute("aria-pressed", "false");
  } else if (running) {
    statusBadge.classList.add("status-running");
    statusText.textContent = "RUNNING";
    toggleBtn.textContent = "Pause";
    toggleBtn.setAttribute("aria-pressed", "true");
  } else {
    statusBadge.classList.add("status-paused");
    statusText.textContent = "PAUSED";
    toggleBtn.textContent = "Resume";
    toggleBtn.setAttribute("aria-pressed", "false");
  }
}

function updateAutoRotateLabel() {
  autoRotateBtn.textContent = autoRotate ? "Auto-Orbit: On" : "Auto-Orbit: Off";
  autoRotateBtn.setAttribute("aria-pressed", String(autoRotate));
}

function reset() {
  x = -1.2;
  y = -6.0;
  z = 2.0;
  pts = [];
  xHist = [];
  zHist = [];
  spikeIdx = [];
  spikeTimes = [];
  simTime = 0;
  armed = true;
  diverged = false;
  running = true;
  accum = 0;
  lastFrame = performance.now();
  updateStatus();
}

function rhs(vx, vy, vz) {
  return [
    vy - vx * vx * vx + 3 * vx * vx - vz + I,
    1 - 5 * vx * vx - vy,
    r * (4 * (vx + 1.6) - vz),
  ];
}

function stepRK4(dt) {
  const k1 = rhs(x, y, z);
  const k2 = rhs(x + 0.5 * dt * k1[0], y + 0.5 * dt * k1[1], z + 0.5 * dt * k1[2]);
  const k3 = rhs(x + 0.5 * dt * k2[0], y + 0.5 * dt * k2[1], z + 0.5 * dt * k2[2]);
  const k4 = rhs(x + dt * k3[0], y + dt * k3[1], z + dt * k3[2]);
  const xn = x + (dt / 6) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]);
  const yn = y + (dt / 6) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]);
  const zn = z + (dt / 6) * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]);

  if (!Number.isFinite(xn) || !Number.isFinite(yn) || !Number.isFinite(zn) || Math.abs(xn) > 1e4) {
    diverged = true;
    running = false;
    updateStatus();
    return;
  }

  x = xn;
  y = yn;
  z = zn;
  simTime += dt;

  let isSpike = false;
  if (armed && x >= 0.5) {
    spikeTimes.push(simTime);
    armed = false;
    isSpike = true;
    if (spikeTimes.length > 200) spikeTimes.shift();
  } else if (!armed && x <= -0.2) {
    armed = true;
  }

  pts.push([x, y, z]);
  xHist.push(x);
  zHist.push(z);
  spikeIdx.push(isSpike);

  if (pts.length > MAX_PTS) pts.shift();
  if (xHist.length > MAX_HIST) {
    xHist.shift();
    zHist.shift();
    spikeIdx.shift();
  }
}

function drawPhase() {
  const w = phaseC.width;
  const h = phaseC.height;
  pCtx.fillStyle = COLORS.scopeBg;
  pCtx.fillRect(0, 0, w, h);

  // Subtle graticule grid
  pCtx.strokeStyle = COLORS.graticule;
  pCtx.lineWidth = 1;
  for (let gx = 1; gx < 6; gx++) {
    const px = (gx / 6) * w;
    pCtx.beginPath();
    pCtx.moveTo(px, 0);
    pCtx.lineTo(px, h);
    pCtx.stroke();
  }
  for (let gy = 1; gy < 5; gy++) {
    const py = (gy / 5) * h;
    pCtx.beginPath();
    pCtx.moveTo(0, py);
    pCtx.lineTo(w, py);
    pCtx.stroke();
  }

  const cx = w / 2;
  const cy = h / 2 + 12;
  const cosY = Math.cos(yaw);
  const sinY = Math.sin(yaw);
  const cosP = Math.cos(pitch);
  const sinP = Math.sin(pitch);

  const project = (px, py, pz) => {
    const rx = px * cosY + (pz - 2.6) * sinY;
    const rz = -px * sinY + (pz - 2.6) * cosY;
    const ry = py * 0.145 + 0.52;
    const py2 = ry * cosP - rz * 0.22 * sinP;
    return [cx + rx * 98, cy - py2 * 98];
  };

  // Faint 3D reference axes
  const axes = [
    { a: [-2.2, -4, 2.6], b: [2.2, -4, 2.6], label: "x", color: COLORS.spike },
    { a: [0, -14, 2.6], b: [0, 2, 2.6], label: "y", color: COLORS.axisText },
    { a: [0, -4, 0.4], b: [0, -4, 4.8], label: "z", color: COLORS.adapt },
  ];
  pCtx.font = "11px ui-monospace, SFMono-Regular, monospace";
  for (const ax of axes) {
    const [x1, y1] = project(ax.a[0], ax.a[1], ax.a[2]);
    const [x2, y2] = project(ax.b[0], ax.b[1], ax.b[2]);
    pCtx.strokeStyle = "rgba(148, 163, 184, 0.26)";
    pCtx.lineWidth = 1;
    pCtx.beginPath();
    pCtx.moveTo(x1, y1);
    pCtx.lineTo(x2, y2);
    pCtx.stroke();
    pCtx.fillStyle = ax.color;
    pCtx.fillText(ax.label, x2 + 4, y2 + 3);
  }

  // Trajectory segments split into burst spikes vs baseline
  if (pts.length > 1) {
    pCtx.lineWidth = 1.45;
    pCtx.beginPath();
    for (let i = 0; i < pts.length; i++) {
      const [sx, sy] = project(pts[i][0], pts[i][1], pts[i][2]);
      if (i === 0) pCtx.moveTo(sx, sy);
      else pCtx.lineTo(sx, sy);
    }
    pCtx.strokeStyle = "rgba(245, 158, 11, 0.78)";
    pCtx.stroke();

    // Highlight recent burst-spike segments (x >= 0.5)
    pCtx.beginPath();
    let drawingBurst = false;
    for (let i = 1; i < pts.length; i++) {
      if (pts[i][0] >= 0.5) {
        const [sx0, sy0] = project(pts[i - 1][0], pts[i - 1][1], pts[i - 1][2]);
        const [sx1, sy1] = project(pts[i][0], pts[i][1], pts[i][2]);
        if (!drawingBurst) {
          pCtx.moveTo(sx0, sy0);
          drawingBurst = true;
        }
        pCtx.lineTo(sx1, sy1);
      } else {
        drawingBurst = false;
      }
    }
    pCtx.strokeStyle = COLORS.burst;
    pCtx.lineWidth = 1.75;
    pCtx.stroke();

    // Current state head marker
    const last = pts[pts.length - 1];
    const [hx, hy] = project(last[0], last[1], last[2]);
    pCtx.beginPath();
    pCtx.arc(hx, hy, 4.5, 0, Math.PI * 2);
    pCtx.fillStyle = COLORS.adapt;
    pCtx.fill();
    pCtx.strokeStyle = COLORS.scopeBg;
    pCtx.lineWidth = 1.5;
    pCtx.stroke();
  }

  if (diverged) {
    pCtx.fillStyle = COLORS.burst;
    pCtx.font = "bold 14px system-ui, sans-serif";
    pCtx.fillText("Integration diverged — click Reset", 18, 28);
  }
}

function drawTrace() {
  const w = traceC.width;
  const h = traceC.height;
  tCtx.fillStyle = COLORS.scopeBg;
  tCtx.fillRect(0, 0, w, h);

  // Graticule lines
  tCtx.strokeStyle = COLORS.graticule;
  tCtx.lineWidth = 1;
  for (let gx = 1; gx < 6; gx++) {
    const px = (gx / 6) * w;
    tCtx.beginPath();
    tCtx.moveTo(px, 0);
    tCtx.lineTo(px, h);
    tCtx.stroke();
  }
  for (let gy = 1; gy < 6; gy++) {
    const py = (gy / 6) * h;
    tCtx.beginPath();
    tCtx.moveTo(0, py);
    tCtx.lineTo(w, py);
    tCtx.stroke();
  }

  // Spike threshold line (x = 0.5)
  const xToY = (vx) => h * 0.54 - vx * 66;
  const zToY = (vz) => h * 0.90 - (vz - 1.0) * 52;
  const threshY = xToY(0.5);
  tCtx.save();
  tCtx.setLineDash([4, 4]);
  tCtx.strokeStyle = "rgba(251, 113, 133, 0.42)";
  tCtx.beginPath();
  tCtx.moveTo(0, threshY);
  tCtx.lineTo(w, threshY);
  tCtx.stroke();
  tCtx.restore();

  tCtx.fillStyle = COLORS.burst;
  tCtx.font = "11px ui-monospace, SFMono-Regular, monospace";
  tCtx.fillText("thr = 0.5", 10, threshY - 6);

  // Slow adaptation variable z(t)
  if (zHist.length > 1) {
    tCtx.beginPath();
    for (let i = 0; i < zHist.length; i++) {
      const tx = (i / (MAX_HIST - 1)) * w;
      const ty = zToY(zHist[i]);
      if (i === 0) tCtx.moveTo(tx, ty);
      else tCtx.lineTo(tx, ty);
    }
    tCtx.strokeStyle = COLORS.adapt;
    tCtx.lineWidth = 1.6;
    tCtx.stroke();
  }

  // Membrane potential x(t)
  if (xHist.length > 1) {
    tCtx.beginPath();
    for (let i = 0; i < xHist.length; i++) {
      const tx = (i / (MAX_HIST - 1)) * w;
      const ty = xToY(xHist[i]);
      if (i === 0) tCtx.moveTo(tx, ty);
      else tCtx.lineTo(tx, ty);
    }
    tCtx.strokeStyle = COLORS.spike;
    tCtx.lineWidth = 1.85;
    tCtx.stroke();

    // Coral spike ticks
    tCtx.fillStyle = COLORS.burst;
    for (let i = 0; i < spikeIdx.length; i++) {
      if (spikeIdx[i]) {
        const tx = (i / (MAX_HIST - 1)) * w;
        const ty = xToY(xHist[i]);
        tCtx.beginPath();
        tCtx.arc(tx, Math.max(12, ty - 7), 2.8, 0, Math.PI * 2);
        tCtx.fill();
      }
    }
  }

  // Scale labels
  tCtx.fillStyle = COLORS.axisText;
  tCtx.font = "11px ui-monospace, SFMono-Regular, monospace";
  tCtx.fillText("x(t) [+2 to -2]", 10, 18);
  tCtx.fillStyle = COLORS.adapt;
  tCtx.fillText("z(t) slow adapt", 10, h - 10);
}

function updateTelemetry() {
  let meanIsi = 0;
  if (spikeTimes.length >= 2) {
    let sum = 0;
    for (let i = 1; i < spikeTimes.length; i++) {
      sum += spikeTimes[i] - spikeTimes[i - 1];
    }
    meanIsi = sum / (spikeTimes.length - 1);
  }
  valX.textContent = x.toFixed(2);
  valZ.textContent = z.toFixed(2);
  valSpikes.textContent = String(spikeTimes.length);
  valIsi.textContent = meanIsi.toFixed(2);
  valTime.textContent = simTime.toFixed(1);
}

function loop(now) {
  const elapsed = Math.min(0.05, Math.max(0, (now - lastFrame) / 1000));
  lastFrame = now;

  if (running && !diverged) {
    accum += elapsed * 8.0;
    let guard = 0;
    while (accum >= DT && guard < 16) {
      stepRK4(DT);
      accum -= DT;
      guard++;
    }
    if (autoRotate && !isDragging) {
      yaw = (yaw + elapsed * 0.22) % (Math.PI * 2);
      yawSlider.value = yaw.toFixed(2);
      yawVal.textContent = yaw.toFixed(2);
    }
  }

  drawPhase();
  drawTrace();
  updateTelemetry();
  rafId = requestAnimationFrame(loop);
}

function markActivePreset(iTarget, rTarget) {
  presetButtons.forEach((btn) => {
    const bi = parseFloat(btn.dataset.i);
    const br = parseFloat(btn.dataset.r);
    const match = Math.abs(bi - iTarget) < 0.005 && Math.abs(br - rTarget) < 0.0005;
    btn.classList.toggle("is-active", match);
  });
}

iSlider.addEventListener("input", () => {
  I = parseFloat(iSlider.value);
  iVal.textContent = I.toFixed(2);
  markActivePreset(I, r);
});

rSlider.addEventListener("input", () => {
  r = parseFloat(rSlider.value);
  rVal.textContent = r.toFixed(3);
  markActivePreset(I, r);
});

yawSlider.addEventListener("input", () => {
  yaw = parseFloat(yawSlider.value);
  yawVal.textContent = yaw.toFixed(2);
});

presetButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    I = parseFloat(btn.dataset.i);
    r = parseFloat(btn.dataset.r);
    iSlider.value = I.toFixed(2);
    rSlider.value = r.toFixed(3);
    iVal.textContent = I.toFixed(2);
    rVal.textContent = r.toFixed(3);
    markActivePreset(I, r);
    reset();
  });
});

toggleBtn.addEventListener("click", () => {
  if (!diverged) {
    running = !running;
    lastFrame = performance.now();
    updateStatus();
  }
});

resetBtn.addEventListener("click", reset);

autoRotateBtn.addEventListener("click", () => {
  autoRotate = !autoRotate;
  updateAutoRotateLabel();
});

exportBtn.addEventListener("click", () => {
  const rows = ["sample,x,y,z"];
  for (let i = 0; i < pts.length; i++) {
    rows.push(`${i},${pts[i][0].toFixed(5)},${pts[i][1].toFixed(5)},${pts[i][2].toFixed(5)}`);
  }
  const blob = new Blob([rows.join("\n")], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `hindmarsh_rose_I${I.toFixed(2)}_r${r.toFixed(3)}.csv`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 100);
});

// Pointer drag-to-orbit on 3D phase portrait
phaseC.addEventListener("pointerdown", (e) => {
  isDragging = true;
  dragStartX = e.clientX;
  dragStartY = e.clientY;
  dragStartYaw = yaw;
  dragStartPitch = pitch;
  phaseC.setPointerCapture(e.pointerId);
});

phaseC.addEventListener("pointermove", (e) => {
  if (!isDragging) return;
  const dx = e.clientX - dragStartX;
  const dy = e.clientY - dragStartY;
  yaw = ((dragStartYaw + dx * 0.01) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2);
  pitch = Math.max(-1.1, Math.min(1.1, dragStartPitch + dy * 0.008));
  yawSlider.value = yaw.toFixed(2);
  yawVal.textContent = yaw.toFixed(2);
});

const stopDrag = () => {
  isDragging = false;
};
phaseC.addEventListener("pointerup", stopDrag);
phaseC.addEventListener("pointercancel", stopDrag);

// Clean up rAF on page unload
window.addEventListener("beforeunload", () => {
  if (rafId !== null) cancelAnimationFrame(rafId);
});

updateAutoRotateLabel();
updateStatus();
// Pre-warm a few ticks so the initial frame shows immediate dynamics
for (let i = 0; i < 80; i++) stepRK4(DT);
rafId = requestAnimationFrame(loop);

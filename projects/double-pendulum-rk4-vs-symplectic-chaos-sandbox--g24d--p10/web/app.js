const G = 9.81;
const canvas = document.getElementById("simCanvas");
const ctx = canvas ? canvas.getContext("2d") : null;
const driftCanvas = document.getElementById("driftCanvas");
const dctx = driftCanvas ? driftCanvas.getContext("2d") : null;

const COLORS = {
  dialBg: "#0D0F12",
  tickMajor: "rgba(217, 164, 65, 0.34)",
  tickMinor: "rgba(243, 239, 230, 0.12)",
  ring: "rgba(217, 164, 65, 0.18)",
  rk: "#D9A441",
  brass: "#D9A441",
  rkTrail: "rgba(217, 164, 65, 0.38)",
  sym: "#5EC2E6",
  symTrail: "rgba(94, 194, 230, 0.34)",
  ghost: "#D18488",
  ivory: "#F3EFE6",
  grid: "rgba(163, 171, 182, 0.14)",
};

function energy(s) {
  const [t1, t2, w1, w2] = s;
  return w1 * w1 + 0.5 * w2 * w2 + w1 * w2 * Math.cos(t1 - t2) - 2 * G * Math.cos(t1) - G * Math.cos(t2);
}

function deriv(s) {
  const [t1, t2, w1, w2] = s;
  const d = t1 - t2, sd = Math.sin(d), cd = Math.cos(d);
  const den1 = 2 - cd * cd;
  const a1 = (-w1 * w1 * sd * cd + G * Math.sin(t2) * cd - w2 * w2 * sd - 2 * G * Math.sin(t1)) / den1;
  const a2 = (w2 * w2 * sd * cd + 2 * (G * Math.sin(t1) * cd + w1 * w1 * sd - G * Math.sin(t2))) / den1;
  return [w1, w2, a1, a2];
}

function stepRK4(s, dt) {
  const k1 = deriv(s);
  const k2 = deriv(s.map((v, i) => v + 0.5 * dt * k1[i]));
  const k3 = deriv(s.map((v, i) => v + 0.5 * dt * k2[i]));
  const k4 = deriv(s.map((v, i) => v + dt * k3[i]));
  return s.map((v, i) => v + (dt / 6) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]));
}

function stepSymplectic(s, dt) {
  let [t1, t2, w1, w2] = s;
  const c0 = Math.cos(t1 - t2);
  let p1 = 2 * w1 + w2 * c0, p2 = w2 + w1 * c0;
  function hGrad(q1, q2, P1, P2) {
    const dq = q1 - q2, c = Math.cos(dq), sn = Math.sin(dq), den = 1 + sn * sn;
    const dq1 = (P1 - P2 * c) / den;
    const dq2 = (2 * P2 - P1 * c) / den;
    const c1 = (P1 * P2 * sn) / den;
    const c2 = ((P1 * P1 + 2 * P2 * P2 - 2 * P1 * P2 * c) * sn * c) / (den * den);
    return [dq1, dq2, -2 * G * Math.sin(q1) - c1 + c2, -G * Math.sin(q2) + c1 - c2];
  }
  let mq1 = t1, mq2 = t2, mP1 = p1, mP2 = p2;
  for (let i = 0; i < 5; i++) {
    const g = hGrad(mq1, mq2, mP1, mP2);
    mq1 = t1 + 0.5 * dt * g[0]; mq2 = t2 + 0.5 * dt * g[1];
    mP1 = p1 + 0.5 * dt * g[2]; mP2 = p2 + 0.5 * dt * g[3];
  }
  const g = hGrad(mq1, mq2, mP1, mP2);
  const nt1 = t1 + dt * g[0], nt2 = t2 + dt * g[1];
  const np1 = p1 + dt * g[2], np2 = p2 + dt * g[3];
  const c = Math.cos(nt1 - nt2), sn = Math.sin(nt1 - nt2), den = 1 + sn * sn;
  return [nt1, nt2, (np1 - np2 * c) / den, (2 * np2 - np1 * c) / den];
}

let running = true;
let sRK, sSym, sGhost, e0;
let trailRK = [], trailSym = [];
let driftHistRK = [], driftHistSym = [];
const MAX_TRAIL = 180;
const MAX_DRIFT = 260;

function updateOutputs() {
  const t1Out = document.getElementById("theta1Out");
  const t2Out = document.getElementById("theta2Out");
  const dtOut = document.getElementById("dtOut");
  if (t1Out) t1Out.textContent = `${document.getElementById("theta1").value}\u00B0`;
  if (t2Out) t2Out.textContent = `${document.getElementById("theta2").value}\u00B0`;
  if (dtOut) dtOut.textContent = `${Number(document.getElementById("dtSlider").value).toFixed(3)} s`;
}

function reset() {
  if (!canvas) return;
  const t1 = (Number(document.getElementById("theta1").value) * Math.PI) / 180;
  const t2 = (Number(document.getElementById("theta2").value) * Math.PI) / 180;
  const eps = Number(document.getElementById("perturb").value);
  sRK = [t1, t2, 0, 0];
  sSym = [t1, t2, 0, 0];
  sGhost = [t1 + eps, t2, 0, 0];
  e0 = energy(sRK);
  trailRK = [];
  trailSym = [];
  driftHistRK = [0];
  driftHistSym = [0];
  updateOutputs();
  drawDriftChart();
}

function drawDialBackground() {
  const ox = canvas.width / 2;
  const oy = 185;
  const outerR = 232;

  ctx.fillStyle = COLORS.dialBg;
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  ctx.save();
  ctx.strokeStyle = COLORS.ring;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.arc(ox, oy, outerR, 0, Math.PI * 2);
  ctx.stroke();

  ctx.beginPath();
  ctx.arc(ox, oy, outerR - 110, 0, Math.PI * 2);
  ctx.stroke();

  for (let deg = 0; deg < 360; deg += 5) {
    const a = (deg * Math.PI) / 180;
    const isMajor = deg % 30 === 0;
    const r0 = outerR - (isMajor ? 10 : 4);
    ctx.strokeStyle = isMajor ? COLORS.tickMajor : COLORS.tickMinor;
    ctx.lineWidth = isMajor ? 1.3 : 0.8;
    ctx.beginPath();
    ctx.moveTo(ox + r0 * Math.sin(a), oy + r0 * Math.cos(a));
    ctx.lineTo(ox + outerR * Math.sin(a), oy + outerR * Math.cos(a));
    ctx.stroke();
  }

  ctx.strokeStyle = "rgba(163, 171, 182, 0.08)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(ox - outerR - 12, oy);
  ctx.lineTo(ox + outerR + 12, oy);
  ctx.moveTo(ox, oy - 165);
  ctx.lineTo(ox, oy + outerR + 12);
  ctx.stroke();
  ctx.restore();
}

function drawArm(s, color, alpha = 1.0, lineWidth = 2.6) {
  const ox = canvas.width / 2, oy = 185, L = 118;
  const x1 = ox + L * Math.sin(s[0]), y1 = oy + L * Math.cos(s[0]);
  const x2 = x1 + L * Math.sin(s[1]), y2 = y1 + L * Math.cos(s[1]);
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.strokeStyle = color;
  ctx.lineWidth = lineWidth;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.beginPath();
  ctx.moveTo(ox, oy);
  ctx.lineTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();

  ctx.fillStyle = COLORS.dialBg;
  ctx.strokeStyle = color;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(x1, y1, 5.2, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(x2, y2, 7.2, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = COLORS.dialBg;
  ctx.lineWidth = 1.4;
  ctx.stroke();
  ctx.restore();
  return [x2, y2];
}

function drawPivotCap() {
  const ox = canvas.width / 2, oy = 185;
  ctx.save();
  ctx.fillStyle = COLORS.brass;
  ctx.beginPath();
  ctx.arc(ox, oy, 5.5, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = COLORS.ivory;
  ctx.beginPath();
  ctx.arc(ox, oy, 2.1, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

function drawDriftChart() {
  if (!dctx || !driftCanvas) return;
  const w = driftCanvas.width;
  const h = driftCanvas.height;
  const padY = 12;
  dctx.fillStyle = COLORS.dialBg;
  dctx.fillRect(0, 0, w, h);

  dctx.strokeStyle = COLORS.grid;
  dctx.lineWidth = 1;
  for (let i = 1; i <= 3; i++) {
    const gy = padY + ((h - 2 * padY) * i) / 4;
    dctx.beginPath();
    dctx.moveTo(0, gy);
    dctx.lineTo(w, gy);
    dctx.stroke();
  }

  let peak = 1e-5;
  for (const v of driftHistRK) if (v > peak) peak = v;
  for (const v of driftHistSym) if (v > peak) peak = v;
  const peakEl = document.getElementById("driftPeak");
  if (peakEl) peakEl.textContent = `Peak: ${peak.toFixed(5)} J`;

  const plotSeries = (arr, color) => {
    if (arr.length < 2) return;
    dctx.strokeStyle = color;
    dctx.lineWidth = 1.8;
    dctx.beginPath();
    arr.forEach((val, idx) => {
      const px = (idx / Math.max(1, MAX_DRIFT - 1)) * w;
      const py = h - padY - (val / peak) * (h - 2 * padY);
      if (idx === 0) dctx.moveTo(px, py);
      else dctx.lineTo(px, py);
    });
    dctx.stroke();
  };

  plotSeries(driftHistRK, COLORS.rk);
  plotSeries(driftHistSym, COLORS.sym);
}

function setRunning(next) {
  running = next;
  const btn = document.getElementById("toggleBtn");
  const pill = document.getElementById("runState");
  if (btn) btn.textContent = running ? "Pause" : "Resume";
  if (pill) {
    pill.textContent = running ? "Running" : "Paused";
    pill.classList.toggle("paused", !running);
  }
}

function tick() {
  if (!canvas) return;
  if (running) {
    const dt = Number(document.getElementById("dtSlider").value);
    sRK = stepRK4(sRK, dt);
    sSym = stepSymplectic(sSym, dt);
    sGhost = stepRK4(sGhost, dt);
  }

  const dRK = Math.abs(energy(sRK) - e0);
  const dSym = Math.abs(energy(sSym) - e0);

  drawDialBackground();

  drawArm(sGhost, COLORS.ghost, 0.55, 1.8);
  const pSym = drawArm(sSym, COLORS.sym, 0.88, 2.4);
  const pRK = drawArm(sRK, COLORS.rk, 0.98, 2.8);
  drawPivotCap();

  if (running) {
    trailRK.push(pRK);
    if (trailRK.length > MAX_TRAIL) trailRK.shift();
    trailSym.push(pSym);
    if (trailSym.length > MAX_TRAIL) trailSym.shift();
    driftHistRK.push(dRK);
    if (driftHistRK.length > MAX_DRIFT) driftHistRK.shift();
    driftHistSym.push(dSym);
    if (driftHistSym.length > MAX_DRIFT) driftHistSym.shift();
  }

  for (const [tr, col] of [[trailRK, COLORS.rkTrail], [trailSym, COLORS.symTrail]]) {
    if (tr.length < 2) continue;
    ctx.strokeStyle = col;
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    tr.forEach((pt, i) => (i === 0 ? ctx.moveTo(pt[0], pt[1]) : ctx.lineTo(pt[0], pt[1])));
    ctx.stroke();
  }

  drawDriftChart();

  document.getElementById("rkDrift").textContent = dRK.toFixed(5);
  document.getElementById("symDrift").textContent = dSym.toFixed(5);
  const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
  document.getElementById("divVal").textContent = Math.hypot(wrap(sRK[0] - sGhost[0]), wrap(sRK[1] - sGhost[1])).toFixed(4);
  requestAnimationFrame(tick);
}

if (typeof document !== "undefined" && canvas) {
  document.getElementById("toggleBtn").addEventListener("click", () => setRunning(!running));
  document.getElementById("resetBtn").addEventListener("click", reset);
  ["theta1", "theta2"].forEach((id) => {
    document.getElementById(id).addEventListener("input", updateOutputs);
    document.getElementById(id).addEventListener("change", reset);
  });
  document.getElementById("dtSlider").addEventListener("input", updateOutputs);
  document.getElementById("perturb").addEventListener("change", reset);
  document.addEventListener("keydown", (e) => {
    if (e.target && ["INPUT", "SELECT", "TEXTAREA"].includes(e.target.tagName)) return;
    if (e.code === "Space") {
      e.preventDefault();
      setRunning(!running);
    } else if (e.key === "r" || e.key === "R") {
      reset();
    }
  });
  reset();
  requestAnimationFrame(tick);
}

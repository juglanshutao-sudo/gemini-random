const G = 9.81;
const canvas = document.getElementById("simCanvas");
const ctx = canvas ? canvas.getContext("2d") : null;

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

let running = true, sRK, sSym, sGhost, e0, trailRK = [], trailSym = [];

function reset() {
  if (!canvas) return;
  const t1 = (Number(document.getElementById("theta1").value) * Math.PI) / 180;
  const t2 = (Number(document.getElementById("theta2").value) * Math.PI) / 180;
  const eps = Number(document.getElementById("perturb").value);
  sRK = [t1, t2, 0, 0];
  sSym = [t1, t2, 0, 0];
  sGhost = [t1 + eps, t2, 0, 0];
  e0 = energy(sRK);
  trailRK = []; trailSym = [];
}

function drawArm(s, color, alpha = 1.0) {
  const ox = canvas.width / 2, oy = 180, L = 125;
  const x1 = ox + L * Math.sin(s[0]), y1 = oy + L * Math.cos(s[0]);
  const x2 = x1 + L * Math.sin(s[1]), y2 = y1 + L * Math.cos(s[1]);
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.strokeStyle = color; ctx.lineWidth = 2.5;
  ctx.beginPath(); ctx.moveTo(ox, oy); ctx.lineTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
  ctx.fillStyle = color;
  ctx.beginPath(); ctx.arc(x1, y1, 5, 0, Math.PI * 2); ctx.fill();
  ctx.beginPath(); ctx.arc(x2, y2, 7, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
  return [x2, y2];
}

function tick() {
  if (!canvas) return;
  if (running) {
    const dt = Number(document.getElementById("dtSlider").value);
    sRK = stepRK4(sRK, dt);
    sSym = stepSymplectic(sSym, dt);
    sGhost = stepRK4(sGhost, dt);
  }
  ctx.fillStyle = "#020617";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  const pRK = drawArm(sRK, "#38bdf8", 0.95);
  const pSym = drawArm(sSym, "#34d399", 0.8);
  drawArm(sGhost, "#f472b6", 0.55);
  trailRK.push(pRK); if (trailRK.length > 180) trailRK.shift();
  trailSym.push(pSym); if (trailSym.length > 180) trailSym.shift();
  for (const [tr, col] of [[trailRK, "rgba(56,189,248,0.35)"], [trailSym, "rgba(52,211,153,0.3)"]]) {
    ctx.strokeStyle = col; ctx.lineWidth = 1.5; ctx.beginPath();
    tr.forEach((pt, i) => (i === 0 ? ctx.moveTo(pt[0], pt[1]) : ctx.lineTo(pt[0], pt[1])));
    ctx.stroke();
  }
  document.getElementById("rkDrift").textContent = Math.abs(energy(sRK) - e0).toFixed(5);
  document.getElementById("symDrift").textContent = Math.abs(energy(sSym) - e0).toFixed(5);
  const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
  document.getElementById("divVal").textContent = Math.hypot(wrap(sRK[0] - sGhost[0]), wrap(sRK[1] - sGhost[1])).toFixed(4);
  requestAnimationFrame(tick);
}

if (typeof document !== "undefined" && canvas) {
  document.getElementById("toggleBtn").addEventListener("click", (e) => {
    running = !running; e.target.textContent = running ? "Pause" : "Resume";
  });
  document.getElementById("resetBtn").addEventListener("click", reset);
  ["theta1", "theta2", "perturb"].forEach((id) => document.getElementById(id).addEventListener("change", reset));
  reset();
  requestAnimationFrame(tick);
}

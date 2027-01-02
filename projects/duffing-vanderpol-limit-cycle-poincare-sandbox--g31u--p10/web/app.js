function rk4(f, x0, v0, dt, steps) {
  let t = 0, x = x0, v = v0;
  const out = [[t, x, v]];
  for (let i = 0; i < steps; i++) {
    const [k1x, k1v] = f(t, x, v);
    const [k2x, k2v] = f(t + 0.5 * dt, x + 0.5 * dt * k1x, v + 0.5 * dt * k1v);
    const [k3x, k3v] = f(t + 0.5 * dt, x + 0.5 * dt * k2x, v + 0.5 * dt * k2v);
    const [k4x, k4v] = f(t + dt, x + dt * k3x, v + dt * k3v);
    x += (dt / 6) * (k1x + 2 * k2x + 2 * k3x + k4x);
    v += (dt / 6) * (k1v + 2 * k2v + 2 * k3v + k4v);
    t += dt;
    out.push([t, x, v]);
  }
  return out;
}

const SCOPE = {
  bg: "#101216",
  grid: "rgba(154, 164, 178, 0.14)",
  axis: "rgba(236, 239, 244, 0.28)",
  label: "#9AA4B2",
  limitCycle: "#F28C28",
  poincare: "#34D399",
  wave: "#34D399",
};

function drawGraticule(ctx, w, h, xLabel, yLabel) {
  ctx.fillStyle = SCOPE.bg;
  ctx.fillRect(0, 0, w, h);

  ctx.strokeStyle = SCOPE.grid;
  ctx.lineWidth = 1;
  const cols = 8;
  const rows = 6;
  for (let i = 1; i < cols; i++) {
    const x = (i / cols) * w;
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, h);
    ctx.stroke();
  }
  for (let j = 1; j < rows; j++) {
    const y = (j / rows) * h;
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(w, y);
    ctx.stroke();
  }

  ctx.strokeStyle = SCOPE.axis;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(0, h / 2);
  ctx.lineTo(w, h / 2);
  ctx.moveTo(w / 2, 0);
  ctx.lineTo(w / 2, h);
  ctx.stroke();

  ctx.fillStyle = SCOPE.label;
  ctx.font = '11px ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace';
  ctx.textAlign = "right";
  ctx.textBaseline = "bottom";
  ctx.fillText(xLabel, w - 10, h - 8);
  ctx.textAlign = "left";
  ctx.textBaseline = "top";
  ctx.fillText(yLabel, 10, 8);
}

function render() {
  const sys = document.getElementById("sys").value;
  const p1 = parseFloat(document.getElementById("p1").value);
  const delta = parseFloat(document.getElementById("p2").value);
  const omega = parseFloat(document.getElementById("p3").value);
  document.getElementById("p1v").textContent = p1.toFixed(2);
  document.getElementById("p2v").textContent = delta.toFixed(2);
  document.getElementById("p3v").textContent = omega.toFixed(2);

  const f = sys === "duffing"
    ? (t, x, v) => [v, -delta * v + x - x * x * x + p1 * Math.cos(omega * t)]
    : (t, x, v) => [v, p1 * (1 - x * x) * v - x];
  const traj = rk4(f, 0.2, 0.0, 0.02, 4000);

  // V2 fix (R5 #3): compute interpolated Poincaré stroboscopic points at exact t = k * T
  const poincare = [];
  if (sys === "duffing") {
    const T = (2 * Math.PI) / omega;
    let nextK = 1;
    for (let i = 1; i < traj.length; i++) {
      const [tp, xp, vp] = traj[i - 1];
      const [tc, xc, vc] = traj[i];
      while (nextK * T <= tc + 1e-12) {
        const frac = Math.min(1, Math.max(0, (nextK * T - tp) / Math.max(1e-12, tc - tp)));
        poincare.push([xp + frac * (xc - xp), vp + frac * (vc - vp)]);
        nextK++;
      }
    }
  }

  const phaseCanvas = document.getElementById("phase");
  const pc = phaseCanvas.getContext("2d");
  drawGraticule(pc, phaseCanvas.width, phaseCanvas.height, "x", "v = dx/dt");

  pc.strokeStyle = SCOPE.limitCycle;
  pc.lineWidth = 1.45;
  pc.lineJoin = "round";
  pc.beginPath();
  for (let i = 400; i < traj.length; i++) {
    const px = 260 + traj[i][1] * 80;
    const py = 190 - traj[i][2] * 55;
    if (i === 400) pc.moveTo(px, py);
    else pc.lineTo(px, py);
  }
  pc.stroke();

  // Render Poincaré section points in seafoam
  pc.fillStyle = SCOPE.poincare;
  for (const [pxv, pvv] of poincare) {
    pc.beginPath();
    pc.arc(260 + pxv * 80, 190 - pvv * 55, 3.6, 0, Math.PI * 2);
    pc.fill();
  }

  const waveCanvas = document.getElementById("wave");
  const wc = waveCanvas.getContext("2d");
  drawGraticule(wc, waveCanvas.width, waveCanvas.height, "t (0..24s)", "x(t)");

  wc.strokeStyle = SCOPE.wave;
  wc.lineWidth = 1.6;
  wc.lineJoin = "round";
  wc.beginPath();
  for (let i = 0; i < 1200; i++) {
    const px = (i / 1200) * 520;
    const py = 190 - traj[i][1] * 60;
    if (i === 0) wc.moveTo(px, py);
    else wc.lineTo(px, py);
  }
  wc.stroke();

  const st = document.getElementById("status");
  if (st) {
    st.textContent = sys === "duffing"
      ? `Poincar\u00E9 points (exact t = k\u00B7T): ${poincare.length}`
      : `Van der Pol limit cycle (\u03BC = ${p1.toFixed(2)})`;
  }
}

document.getElementById("run").addEventListener("click", render);
["sys", "p1", "p2", "p3"].forEach((id) => document.getElementById(id).addEventListener("input", render));
render();

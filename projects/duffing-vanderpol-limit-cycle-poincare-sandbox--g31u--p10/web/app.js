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

  const pc = document.getElementById("phase").getContext("2d");
  pc.fillStyle = "#0b1220"; pc.fillRect(0, 0, 520, 380);
  pc.strokeStyle = "#38bdf8"; pc.lineWidth = 1.2; pc.beginPath();
  for (let i = 400; i < traj.length; i++) {
    const px = 260 + traj[i][1] * 80;
    const py = 190 - traj[i][2] * 55;
    if (i === 400) pc.moveTo(px, py); else pc.lineTo(px, py);
  }
  pc.stroke();

  // Render Poincaré section points in amber
  pc.fillStyle = "#fbbf24";
  for (const [pxv, pvv] of poincare) {
    pc.beginPath();
    pc.arc(260 + pxv * 80, 190 - pvv * 55, 3.5, 0, Math.PI * 2);
    pc.fill();
  }

  const wc = document.getElementById("wave").getContext("2d");
  wc.fillStyle = "#0b1220"; wc.fillRect(0, 0, 520, 380);
  wc.strokeStyle = "#34d399"; wc.lineWidth = 1.5; wc.beginPath();
  for (let i = 0; i < 1200; i++) {
    const px = (i / 1200) * 520;
    const py = 190 - traj[i][1] * 60;
    if (i === 0) wc.moveTo(px, py); else wc.lineTo(px, py);
  }
  wc.stroke();
  const st = document.getElementById("status");
  if (st) st.textContent = sys === "duffing" ? `Poincaré points (exact t = k·T): ${poincare.length}` : `Van der Pol limit cycle (μ=${p1.toFixed(2)})`;
}

document.getElementById("run").addEventListener("click", render);
["sys", "p1", "p2", "p3"].forEach((id) => document.getElementById(id).addEventListener("input", render));
render();

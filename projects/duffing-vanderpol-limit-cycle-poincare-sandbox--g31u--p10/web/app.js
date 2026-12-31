function rk4(deriv, x0, v0, dt, steps) {
  let t = 0, x = x0, v = v0;
  const pts = [[t, x, v]];
  for (let i = 0; i < steps; i++) {
    const [k1x, k1v] = deriv(t, x, v);
    const [k2x, k2v] = deriv(t + 0.5 * dt, x + 0.5 * dt * k1x, v + 0.5 * dt * k1v);
    const [k3x, k3v] = deriv(t + 0.5 * dt, x + 0.5 * dt * k2x, v + 0.5 * dt * k2v);
    const [k4x, k4v] = deriv(t + dt, x + dt * k3x, v + dt * k3v);
    x += (dt / 6) * (k1x + 2 * k2x + 2 * k3x + k4x);
    v += (dt / 6) * (k1v + 2 * k2v + 2 * k3v + k4v);
    t += dt;
    pts.push([t, x, v]);
  }
  return pts;
}

function draw() {
  const mode = document.getElementById("mode").value;
  const p = parseFloat(document.getElementById("param").value);
  document.getElementById("pval").textContent = p.toFixed(2);
  const dt = 0.015;
  const deriv = mode === "duffing"
    ? (t, x, v) => [v, -0.25 * v + x - x * x * x + p * Math.cos(1.2 * t)]
    : (t, x, v) => [v, p * (1 - x * x) * v - x];
  const pts = rk4(deriv, 0.2, 0.0, dt, 3500);

  const pc = document.getElementById("phase");
  const ctx = pc.getContext("2d");
  ctx.clearRect(0, 0, pc.width, pc.height);
  const xs = pts.map(q => q[1]), vs = pts.map(q => q[2]);
  const maxX = Math.max(2.2, ...xs.map(Math.abs));
  const maxV = Math.max(2.2, ...vs.map(Math.abs));
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 1.3;
  ctx.beginPath();
  pts.forEach(([, x, v], i) => {
    const sx = pc.width * (0.5 + 0.42 * x / maxX);
    const sy = pc.height * (0.5 - 0.42 * v / maxV);
    if (i === 0) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
  });
  ctx.stroke();

  const wc = document.getElementById("wave");
  const wctx = wc.getContext("2d");
  wctx.clearRect(0, 0, wc.width, wc.height);
  wctx.strokeStyle = "#34d399";
  wctx.lineWidth = 1.4;
  wctx.beginPath();
  const tail = pts.slice(-1200);
  tail.forEach(([, x], i) => {
    const sx = (i / (tail.length - 1)) * wc.width;
    const sy = wc.height * (0.5 - 0.4 * x / maxX);
    if (i === 0) wctx.moveTo(sx, sy); else wctx.lineTo(sx, sy);
  });
  wctx.stroke();
}

if (typeof document !== "undefined") {
  document.getElementById("runBtn").addEventListener("click", draw);
  document.getElementById("param").addEventListener("input", draw);
  document.getElementById("mode").addEventListener("change", draw);
  draw();
}

const pC = document.getElementById("phase"), sC = document.getElementById("series");
const pCtx = pC.getContext("2d"), sCtx = sC.getContext("2d");
const ids = ["alpha", "beta", "delta", "gamma"];
let x0 = 10, y0 = 2;

function params() {
  const A = +document.getElementById("alpha").value;
  const B = +document.getElementById("beta").value;
  const D = +document.getElementById("delta").value;
  const G = +document.getElementById("gamma").value;
  document.getElementById("va").textContent = A.toFixed(1);
  document.getElementById("vb").textContent = B.toFixed(2);
  document.getElementById("vd").textContent = D.toFixed(2);
  document.getElementById("vg").textContent = G.toFixed(2);
  return { A, B, D, G };
}

function rk4(ix, iy, p, dt = 0.02, steps = 650) {
  const out = [];
  let x = Math.max(0.2, ix), y = Math.max(0.2, iy);
  const f = (px, py) => [p.A * px - p.B * px * py, p.D * px * py - p.G * py];
  for (let i = 0; i < steps; i++) {
    out.push([x, y]);
    const [k1x, k1y] = f(x, y);
    const [k2x, k2y] = f(x + 0.5 * dt * k1x, y + 0.5 * dt * k1y);
    const [k3x, k3y] = f(x + 0.5 * dt * k2x, y + 0.5 * dt * k2y);
    const [k4x, k4y] = f(x + dt * k3x, y + dt * k3y);
    const nx = x + (dt / 6) * (k1x + 2 * k2x + 2 * k3x + k4x);
    const ny = y + (dt / 6) * (k1y + 2 * k2y + 2 * k3y + k4y);
    if (!Number.isFinite(nx) || !Number.isFinite(ny) || nx <= 1e-6 || ny <= 1e-6) break;
    x = nx; y = ny;
  }
  return out;
}

function draw() {
  const p = params();
  const tr = rk4(x0, y0, p);
  const maxX = Math.max(12, ...tr.map(pt => pt[0])) * 1.1;
  const maxY = Math.max(8, ...tr.map(pt => pt[1])) * 1.1;
  const pad = 36;

  pCtx.clearRect(0, 0, pC.width, pC.height);
  pCtx.strokeStyle = "#1e293b";
  pCtx.strokeRect(pad, 16, pC.width - pad - 16, pC.height - pad - 16);
  const mapX = v => pad + (v / maxX) * (pC.width - pad - 16);
  const mapY = v => (pC.height - pad) - (v / maxY) * (pC.height - pad - 16);

  // Equilibrium point
  const eqX = p.G / p.D, eqY = p.A / p.B;
  pCtx.fillStyle = "#f59e0b";
  pCtx.beginPath(); pCtx.arc(mapX(eqX), mapY(eqY), 4, 0, Math.PI * 2); pCtx.fill();

  pCtx.strokeStyle = "#38bdf8"; pCtx.lineWidth = 2; pCtx.beginPath();
  tr.forEach((pt, i) => { i ? pCtx.lineTo(mapX(pt[0]), mapY(pt[1])) : pCtx.moveTo(mapX(pt[0]), mapY(pt[1])); });
  pCtx.stroke();
  pCtx.fillStyle = "#94a3b8"; pCtx.font = "11px sans-serif";
  pCtx.fillText("Prey x", pC.width / 2 - 15, pC.height - 10);
  pCtx.fillText("Predator y", 6, 14);

  sCtx.clearRect(0, 0, sC.width, sC.height);
  sCtx.strokeStyle = "#1e293b";
  sCtx.strokeRect(pad, 16, sC.width - pad - 16, sC.height - pad - 16);
  const maxAll = Math.max(maxX, maxY);
  [[0, "#38bdf8", "Prey x(t)"], [1, "#f43f5e", "Predator y(t)"]].forEach(([idx, col, lbl], li) => {
    sCtx.strokeStyle = col; sCtx.lineWidth = 2; sCtx.beginPath();
    tr.forEach((pt, i) => {
      const sx = pad + (i / Math.max(1, tr.length - 1)) * (sC.width - pad - 16);
      const sy = (sC.height - pad) - (pt[idx] / maxAll) * (sC.height - pad - 16);
      i ? sCtx.lineTo(sx, sy) : sCtx.moveTo(sx, sy);
    });
    sCtx.stroke();
    sCtx.fillStyle = col; sCtx.fillText(lbl, pad + 8 + li * 95, 30);
  });
  const H = p.D * x0 - p.G * Math.log(x0) + p.B * y0 - p.A * Math.log(y0);
  document.getElementById("readout").textContent = `x0=${x0.toFixed(1)}, y0=${y0.toFixed(1)} | H=${H.toFixed(3)} | eq=(${eqX.toFixed(1)}, ${eqY.toFixed(1)})`;
}

pC.addEventListener("click", (e) => {
  const r = pC.getBoundingClientRect();
  x0 = Math.max(0.5, ((e.clientX - r.left - 36) / (pC.width - 52)) * 18);
  y0 = Math.max(0.5, ((pC.height - 36 - (e.clientY - r.top)) / (pC.height - 52)) * 12);
  draw();
});
ids.forEach(id => document.getElementById(id).addEventListener("input", draw));
document.getElementById("reset").addEventListener("click", () => {
  document.getElementById("alpha").value = 1.1; document.getElementById("beta").value = 0.4;
  document.getElementById("delta").value = 0.1; document.getElementById("gamma").value = 0.4;
  x0 = 10; y0 = 2; draw();
});
draw();

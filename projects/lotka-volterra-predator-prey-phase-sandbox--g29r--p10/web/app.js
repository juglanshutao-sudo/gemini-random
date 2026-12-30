const pC = document.getElementById("phase"), pctx = pC.getContext("2d");
const tC = document.getElementById("time"), tctx = tC.getContext("2d");
const statsEl = document.getElementById("stats");
const A = 1.1, B = 0.4, D = 0.1, G = 0.4;
let x = 10, y = 2, hist = [], running = true;
function deriv(px, py) { return [A * px - B * px * py, D * px * py - G * py]; }
function step(dt) {
  const [k1x, k1y] = deriv(x, y);
  const [k2x, k2y] = deriv(x + 0.5 * dt * k1x, y + 0.5 * dt * k1y);
  const [k3x, k3y] = deriv(x + 0.5 * dt * k2x, y + 0.5 * dt * k2y);
  const [k4x, k4y] = deriv(x + dt * k3x, y + dt * k3y);
  x += (dt / 6) * (k1x + 2 * k2x + 2 * k3x + k4x);
  y += (dt / 6) * (k1y + 2 * k2y + 2 * k3y + k4y);
  hist.push([x, y]);
  if (hist.length > 600) hist.shift();
}
function draw() {
  pctx.clearRect(0, 0, pC.width, pC.height);
  pctx.strokeStyle = "#38bdf8"; pctx.lineWidth = 2; pctx.beginPath();
  hist.forEach(([px, py], i) => {
    const sx = 30 + px * 22, sy = pC.height - 30 - py * 32;
    if (i === 0) pctx.moveTo(sx, sy); else pctx.lineTo(sx, sy);
  });
  pctx.stroke();
  pctx.fillStyle = "#f97316";
  pctx.beginPath(); pctx.arc(30 + x * 22, pC.height - 30 - y * 32, 5, 0, Math.PI * 2); pctx.fill();
  tctx.clearRect(0, 0, tC.width, tC.height);
  const drawSeries = (idx, col) => {
    tctx.strokeStyle = col; tctx.lineWidth = 2; tctx.beginPath();
    hist.forEach((pt, i) => {
      const sx = 20 + (i / 600) * (tC.width - 40), sy = tC.height - 30 - pt[idx] * 18;
      if (i === 0) tctx.moveTo(sx, sy); else tctx.lineTo(sx, sy);
    });
    tctx.stroke();
  };
  drawSeries(0, "#22c55e"); drawSeries(1, "#f97316");
  const H = D * x - G * Math.log(x) + B * y - A * Math.log(y);
  statsEl.textContent = `Prey=${x.toFixed(2)} | Predator=${y.toFixed(2)} | Invariant H=${H.toFixed(4)}`;
}
function reset() { x = 10; y = 2; hist = [[x, y]]; draw(); }
function loop() { if (running) step(0.03); draw(); requestAnimationFrame(loop); }
document.getElementById("btnReset").onclick = reset;
document.getElementById("btnToggle").onclick = () => { running = !running; };
reset(); loop();

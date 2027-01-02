const phaseC = document.getElementById("phase");
const traceC = document.getElementById("trace");
const pCtx = phaseC.getContext("2d");
const tCtx = traceC.getContext("2d");
const iSlider = document.getElementById("iSlider");
const rSlider = document.getElementById("rSlider");
const iVal = document.getElementById("iVal");
const rVal = document.getElementById("rVal");

let x = -1.2, y = -6.0, z = 2.0;
let I = 3.25, r = 0.006, running = true, diverged = false;
let yaw = 0.5, pts = [], xHist = [], spikeTimes = [], simTime = 0, armed = true;
const DT = 0.02;
let lastFrame = performance.now();
let accum = 0;

function reset() {
  x = -1.2; y = -6.0; z = 2.0;
  pts = []; xHist = []; spikeTimes = []; simTime = 0; armed = true; diverged = false;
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
    return;
  }
  x = xn; y = yn; z = zn;
  simTime += dt;
  if (armed && x >= 0.5) { spikeTimes.push(simTime); armed = false; if (spikeTimes.length > 200) spikeTimes.shift(); }
  else if (!armed && x <= -0.2) { armed = true; }
  pts.push([x, y, z]);
  xHist.push(x);
  if (pts.length > 2400) pts.shift();
  if (xHist.length > 600) xHist.shift();
}

function draw(now) {
  const elapsed = Math.min(0.05, (now - lastFrame) / 1000);
  lastFrame = now;
  if (running && !diverged) {
    accum += elapsed * 8.0; // fixed-timestep accumulator independent of display Hz
    let guard = 0;
    while (accum >= DT && guard < 16) {
      stepRK4(DT);
      accum -= DT;
      guard++;
    }
    yaw += elapsed * 0.25;
  }
  pCtx.fillStyle = "#0b1120";
  pCtx.fillRect(0, 0, phaseC.width, phaseC.height);
  const cx = phaseC.width / 2, cy = phaseC.height / 2;
  const cosY = Math.cos(yaw), sinY = Math.sin(yaw);
  pCtx.beginPath();
  for (let i = 0; i < pts.length; i++) {
    const [px, py, pz] = pts[i];
    const rx = px * cosY + (pz - 2.5) * sinY;
    const sx = cx + rx * 95;
    const sy = cy - (py * 0.14 + 0.4) * 95;
    if (i === 0) pCtx.moveTo(sx, sy); else pCtx.lineTo(sx, sy);
  }
  pCtx.strokeStyle = "#38bdf8";
  pCtx.lineWidth = 1.4;
  pCtx.stroke();
  if (diverged) {
    pCtx.fillStyle = "#ef4444";
    pCtx.font = "bold 14px system-ui";
    pCtx.fillText("Integration diverged — click Reset", 18, 28);
  }

  tCtx.fillStyle = "#0b1120";
  tCtx.fillRect(0, 0, traceC.width, traceC.height);
  tCtx.beginPath();
  for (let i = 0; i < xHist.length; i++) {
    const tx = (i / 600) * traceC.width;
    const ty = traceC.height * 0.55 - xHist[i] * 70;
    if (i === 0) tCtx.moveTo(tx, ty); else tCtx.lineTo(tx, ty);
  }
  tCtx.strokeStyle = "#f97316";
  tCtx.lineWidth = 1.6;
  tCtx.stroke();

  let meanIsi = 0;
  if (spikeTimes.length >= 2) {
    let sum = 0;
    for (let i = 1; i < spikeTimes.length; i++) sum += spikeTimes[i] - spikeTimes[i - 1];
    meanIsi = sum / (spikeTimes.length - 1);
  }
  tCtx.fillStyle = "#94a3b8";
  tCtx.font = "12px monospace";
  tCtx.fillText(`Spikes: ${spikeTimes.length}  |  Mean ISI: ${meanIsi.toFixed(2)}  |  dt=${DT}`, 12, 20);
  requestAnimationFrame(draw);
}

iSlider.oninput = () => { I = parseFloat(iSlider.value); iVal.textContent = I.toFixed(2); };
rSlider.oninput = () => { r = parseFloat(rSlider.value); rVal.textContent = r.toFixed(3); };
document.getElementById("toggle").onclick = () => { if (!diverged) running = !running; };
document.getElementById("reset").onclick = reset;
requestAnimationFrame(draw);

const c3d = document.getElementById("phase3d");
const ctx3 = c3d.getContext("2d");
const cts = document.getElementById("timeseries");
const ctxT = cts.getContext("2d");
const iSlider = document.getElementById("iext");
const rSlider = document.getElementById("rval");
const yawSlider = document.getElementById("yaw");
const statsEl = document.getElementById("stats");

let state = [-1.3, -7.5, 2.5];
let trail = [];

function rhs(s, I, r) {
  const [x, y, z] = s;
  return [y - x * x * x + 3 * x * x - z + I, 1 - 5 * x * x - y, r * (4 * (x + 1.6) - z)];
}

function rk4Step(s, dt, I, r) {
  const k1 = rhs(s, I, r);
  const k2 = rhs([s[0] + 0.5 * dt * k1[0], s[1] + 0.5 * dt * k1[1], s[2] + 0.5 * dt * k1[2]], I, r);
  const k3 = rhs([s[0] + 0.5 * dt * k2[0], s[1] + 0.5 * dt * k2[1], s[2] + 0.5 * dt * k2[2]], I, r);
  const k4 = rhs([s[0] + dt * k3[0], s[1] + dt * k3[1], s[2] + dt * k3[2]], I, r);
  return [
    s[0] + (dt / 6) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]),
    s[1] + (dt / 6) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]),
    s[2] + (dt / 6) * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]),
  ];
}

function render() {
  const I = parseFloat(iSlider.value);
  const r = parseFloat(rSlider.value);
  const yaw = parseFloat(yawSlider.value);
  document.getElementById("iextVal").textContent = I.toFixed(2);
  document.getElementById("rValText").textContent = r.toFixed(3);
  for (let i = 0; i < 8; i++) {
    state = rk4Step(state, 0.025, I, r);
    trail.push(state.slice());
    if (trail.length > 1400) trail.shift();
  }
  ctx3.fillStyle = "#090d12";
  ctx3.fillRect(0, 0, c3d.width, c3d.height);
  const cy = Math.cos(yaw), sy = Math.sin(yaw);
  ctx3.beginPath();
  for (let i = 0; i < trail.length; i++) {
    const [x, y, z] = trail[i];
    const xr = x * cy - (z - 2.5) * sy;
    const yr = (y + 4) * 0.25;
    const px = c3d.width / 2 + xr * 75;
    const py = c3d.height / 2 - yr * 60;
    if (i === 0) ctx3.moveTo(px, py); else ctx3.lineTo(px, py);
  }
  ctx3.strokeStyle = "#58a6ff";
  ctx3.lineWidth = 1.3;
  ctx3.stroke();

  ctxT.fillStyle = "#090d12";
  ctxT.fillRect(0, 0, cts.width, cts.height);
  ctxT.beginPath();
  const n = Math.min(trail.length, 460);
  const start = trail.length - n;
  for (let i = 0; i < n; i++) {
    const x = trail[start + i][0];
    const py = cts.height * 0.55 - x * 70;
    if (i === 0) ctxT.moveTo(i, py); else ctxT.lineTo(i, py);
  }
  ctxT.strokeStyle = "#3fb950";
  ctxT.lineWidth = 1.5;
  ctxT.stroke();
  statsEl.textContent = `x=${state[0].toFixed(2)} y=${state[1].toFixed(2)} z=${state[2].toFixed(2)}`;
  requestAnimationFrame(render);
}
document.getElementById("resetBtn").onclick = () => { state = [-1.3, -7.5, 2.5]; trail = []; };
requestAnimationFrame(render);

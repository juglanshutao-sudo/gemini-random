const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const hud = document.getElementById("hud");
const CBRT2 = Math.cbrt(2);
const W1 = 1 / (2 - CBRT2);
const W0 = -CBRT2 / (2 - CBRT2);
const C = [0.5 * W1, 0.5 * (W0 + W1), 0.5 * (W0 + W1), 0.5 * W1];
const D = [W1, W0, W1];

let q, v, trails, running = true;
function reset() {
  q = [[-0.97000436, 0.24308753], [0.97000436, -0.24308753], [0, 0]];
  const v3 = [-0.93240737, -0.86473146];
  v = [[-0.5 * v3[0], -0.5 * v3[1]], [-0.5 * v3[0], -0.5 * v3[1]], v3.slice()];
  trails = [[], [], []];
}
function accel(pos) {
  const a = [[0, 0], [0, 0], [0, 0]];
  for (let i = 0; i < 3; i++) {
    for (let j = 0; j < 3; j++) {
      if (i === j) continue;
      const dx = pos[j][0] - pos[i][0], dy = pos[j][1] - pos[i][1];
      const r3 = Math.pow(dx * dx + dy * dy, 1.5);
      a[i][0] += dx / r3; a[i][1] += dy / r3;
    }
  }
  return a;
}
function stepYoshida(dt) {
  for (let i = 0; i < 3; i++) { q[i][0] += C[0] * dt * v[i][0]; q[i][1] += C[0] * dt * v[i][1]; }
  for (let k = 0; k < 3; k++) {
    const a = accel(q);
    for (let i = 0; i < 3; i++) {
      v[i][0] += D[k] * dt * a[i][0]; v[i][1] += D[k] * dt * a[i][1];
      q[i][0] += C[k + 1] * dt * v[i][0]; q[i][1] += C[k + 1] * dt * v[i][1];
    }
  }
}
function energy() {
  let ke = 0, pe = 0;
  for (let i = 0; i < 3; i++) ke += 0.5 * (v[i][0] * v[i][0] + v[i][1] * v[i][1]);
  for (let i = 0; i < 3; i++) for (let j = i + 1; j < 3; j++) {
    pe -= 1 / Math.hypot(q[j][0] - q[i][0], q[j][1] - q[i][1]);
  }
  return ke + pe;
}
function draw() {
  if (running) {
    for (let s = 0; s < 3; s++) stepYoshida(0.008);
    for (let i = 0; i < 3; i++) {
      trails[i].push([q[i][0], q[i][1]]);
      if (trails[i].length > 260) trails[i].shift();
    }
  }
  ctx.fillStyle = "#050811"; ctx.fillRect(0, 0, cv.width, cv.height);
  const colors = ["#38bdf8", "#f472b6", "#facc15"];
  const scale = 230, ox = cv.width / 2, oy = cv.height / 2;
  for (let i = 0; i < 3; i++) {
    ctx.strokeStyle = colors[i]; ctx.lineWidth = 2; ctx.beginPath();
    trails[i].forEach((pt, idx) => {
      const sx = ox + pt[0] * scale, sy = oy - pt[1] * scale;
      if (idx === 0) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
    });
    ctx.stroke();
    ctx.fillStyle = colors[i]; ctx.beginPath();
    ctx.arc(ox + q[i][0] * scale, oy - q[i][1] * scale, 7, 0, Math.PI * 2); ctx.fill();
  }
  hud.textContent = `E = ${energy().toFixed(8)}`;
  requestAnimationFrame(draw);
}
document.getElementById("toggle").onclick = (e) => { running = !running; e.target.textContent = running ? "Pause" : "Resume"; };
document.getElementById("reset").onclick = reset;
reset();
draw();

const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");
const sysEl = document.getElementById("sys");
let angle = 0.4;
function deriv(sys, [x, y, z]) {
  if (sys === "chen") return [35 * (y - x), -7 * x - x * z + 28 * y, x * y - 3 * z];
  if (sys === "lu") return [36 * (y - x), -x * z + 20 * y, x * y - 3 * z];
  return [y - 3 * x + 2.7 * y * z, 1.7 * y - x * z + z, 2 * x * y - 9 * z];
}
function rk4(sys, s, dt) {
  const k1 = deriv(sys, s);
  const k2 = deriv(sys, s.map((v, i) => v + 0.5 * dt * k1[i]));
  const k3 = deriv(sys, s.map((v, i) => v + 0.5 * dt * k2[i]));
  const k4 = deriv(sys, s.map((v, i) => v + dt * k3[i]));
  return s.map((v, i) => v + (dt / 6) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]));
}
function draw() {
  const sys = sysEl.value;
  ctx.fillStyle = "#020617";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  let s = [1, 1, 1];
  const scale = sys === "dadras" ? 26 : 8.5;
  const ca = Math.cos(angle), sa = Math.sin(angle);
  ctx.beginPath();
  for (let i = 0; i < 3500; i++) {
    s = rk4(sys, s, sys === "dadras" ? 0.008 : 0.003);
    const px = canvas.width / 2 + (s[0] * ca - s[1] * sa) * scale;
    const py = canvas.height / 2 - (s[2] - (sys === "dadras" ? 0 : 22)) * scale;
    if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
  }
  ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 1.1; ctx.stroke();
  angle += 0.01;
  requestAnimationFrame(draw);
}
sysEl.addEventListener("change", () => { angle = 0.4; });
draw();

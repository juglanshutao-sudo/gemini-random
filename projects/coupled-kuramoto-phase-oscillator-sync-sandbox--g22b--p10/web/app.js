const N = 60, K = 3.2, dt = 0.05;
const omega = Array.from({length: N}, (_, i) => (i / N - 0.5) * 2.0);
let theta = Array.from({length: N}, (_, i) => (i * 2.39996) % (2 * Math.PI));
function step() {
  let cx = 0, cy = 0;
  for (const th of theta) { cx += Math.cos(th); cy += Math.sin(th); }
  cx /= N; cy /= N;
  const r = Math.hypot(cx, cy), psi = Math.atan2(cy, cx);
  theta = theta.map((th, i) => (th + dt * (omega[i] + K * r * Math.sin(psi - th))) % (2 * Math.PI));
  return {r, psi};
}
function render() {
  const c = typeof document !== "undefined" ? document.getElementById("c") : null;
  if (!c) return;
  const ctx = c.getContext("2d");
  const {r, psi} = step();
  ctx.fillStyle = "#0b1220"; ctx.fillRect(0, 0, c.width, c.height);
  const cx = c.width / 2, cy = c.height / 2, R = 180;
  ctx.strokeStyle = "#334155"; ctx.beginPath(); ctx.arc(cx, cy, R, 0, 2 * Math.PI); ctx.stroke();
  ctx.fillStyle = "#38bdf8";
  for (const th of theta) {
    ctx.beginPath(); ctx.arc(cx + R * Math.cos(th), cy + R * Math.sin(th), 4, 0, 2 * Math.PI); ctx.fill();
  }
  ctx.strokeStyle = "#f97316"; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx + R * r * Math.cos(psi), cy + R * r * Math.sin(psi)); ctx.stroke();
}
render();

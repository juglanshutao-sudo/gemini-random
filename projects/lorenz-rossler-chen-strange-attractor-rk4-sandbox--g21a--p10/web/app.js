let activeSys = "lorenz";
function deriv(s, sys) {
  const [x, y, z] = s;
  if (sys === "lorenz") return [10 * (y - x), x * (28 - z) - y, x * y - (8 / 3) * z];
  if (sys === "rossler") return [-y - z, x + 0.2 * y, 0.2 + z * (x - 5.7)];
  return [35 * (y - x), -7 * x - x * z + 28 * y, x * y - 3 * z];
}
function rk4(s, dt, sys) {
  const k1 = deriv(s, sys);
  const k2 = deriv([s[0] + 0.5 * dt * k1[0], s[1] + 0.5 * dt * k1[1], s[2] + 0.5 * dt * k1[2]], sys);
  const k3 = deriv([s[0] + 0.5 * dt * k2[0], s[1] + 0.5 * dt * k2[1], s[2] + 0.5 * dt * k2[2]], sys);
  const k4 = deriv([s[0] + dt * k3[0], s[1] + dt * k3[1], s[2] + dt * k3[2]], sys);
  return [0, 1, 2].map(i => s[i] + (dt / 6) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]));
}
function render(sys = activeSys) {
  activeSys = sys;
  const c = typeof document !== "undefined" ? document.getElementById("c") : null;
  if (!c) return;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#0b1220";
  ctx.fillRect(0, 0, c.width, c.height);
  let s = [1, 1, 1];
  const dt = sys === "chen" ? 0.002 : 0.008;
  const scale = sys === "rossler" ? 12 : 8;
  ctx.strokeStyle = sys === "lorenz" ? "#38bdf8" : sys === "rossler" ? "#34d399" : "#fb923c";
  ctx.beginPath();
  for (let i = 0; i < 4000; i++) {
    s = rk4(s, dt, sys);
    const px = c.width / 2 + s[0] * scale;
    const py = c.height - 40 - s[2] * (sys === "rossler" ? 10 : 7);
    if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
  }
  ctx.stroke();
}
if (typeof window !== "undefined") window.setSystem = render;
render("lorenz");

const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
function rk4Lorenz(s, dt) {
  const f = ([x, y, z]) => [10 * (y - x), x * (28 - z) - y, x * y - (8 / 3) * z];
  const k1 = f(s);
  const k2 = f(s.map((v, i) => v + 0.5 * dt * k1[i]));
  const k3 = f(s.map((v, i) => v + 0.5 * dt * k2[i]));
  const k4 = f(s.map((v, i) => v + dt * k3[i]));
  return s.map((v, i) => v + (dt / 6) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]));
}
if (cv) {
  const ctx = cv.getContext("2d");
  let s = [1, 1, 1];
  ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 1.1; ctx.beginPath();
  for (let i = 0; i < 3000; i++) {
    s = rk4Lorenz(s, 0.008);
    const px = cv.width / 2 + s[0] * 10, py = cv.height - s[2] * 7.5;
    i === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py);
  }
  ctx.stroke();
}

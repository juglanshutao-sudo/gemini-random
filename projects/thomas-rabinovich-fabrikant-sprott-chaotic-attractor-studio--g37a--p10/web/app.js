const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const sysSel = document.getElementById("sys"), info = document.getElementById("info");
let pts = [], ang = 0.4;
function deriv(name, [x, y, z]) {
  if (name === "thomas") return [Math.sin(y) - 0.208186 * x, Math.sin(z) - 0.208186 * y, Math.sin(x) - 0.208186 * z];
  if (name === "sprott_b") return [0.4 * y * z, x - 1.2 * y, 1 - x * y];
  return [y * (z - 1 + x * x) + 0.1 * x, x * (3 * z + 1 - x * x) + 0.1 * y, -2 * z * (0.14 + x * y)];
}
function init() {
  const name = sysSel.value;
  let s = name === "thomas" ? [0.1, 0, 0] : name === "sprott_b" ? [0.1, 0.1, 0.1] : [-1, 0, 0.5];
  const dt = name === "thomas" ? 0.05 : name === "sprott_b" ? 0.02 : 0.01;
  pts = [];
  for (let i = 0; i < 2400; i++) {
    const k1 = deriv(name, s);
    const k2 = deriv(name, s.map((v, j) => v + 0.5 * dt * k1[j]));
    const k3 = deriv(name, s.map((v, j) => v + 0.5 * dt * k2[j]));
    const k4 = deriv(name, s.map((v, j) => v + dt * k3[j]));
    s = s.map((v, j) => v + (dt / 6) * (k1[j] + 2 * k2[j] + 2 * k3[j] + k4[j]));
    pts.push(s);
  }
  info.textContent = `System: ${name} | Points: ${pts.length}`;
}
function render() {
  ctx.clearRect(0, 0, cv.width, cv.height);
  ang += 0.006;
  const ca = Math.cos(ang), sa = Math.sin(ang);
  ctx.beginPath();
  pts.forEach((p, i) => {
    const x = p[0] * ca - p[2] * sa, y = p[1];
    const sx = cv.width / 2 + x * 75, sy = cv.height / 2 - y * 75;
    if (i === 0) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
  });
  ctx.strokeStyle = "#58a6ff"; ctx.lineWidth = 1.1; ctx.stroke();
  requestAnimationFrame(render);
}
sysSel.onchange = init; document.getElementById("reset").onclick = init;
init(); render();

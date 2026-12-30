const TWO_PI = Math.PI * 2;
const posMod = (x, m) => ((x % m) + m) % m;
function rhs(th, omega, K) {
  const n = th.length;
  return th.map((ti, i) => {
    let s = 0;
    for (let j = 0; j < n; j++) s += Math.sin(th[j] - ti);
    return omega[i] + (K / n) * s;
  });
}
function rk4Step(th, omega, K, dt) {
  const k1 = rhs(th, omega, K);
  const k2 = rhs(th.map((v, i) => v + 0.5 * dt * k1[i]), omega, K);
  const k3 = rhs(th.map((v, i) => v + 0.5 * dt * k2[i]), omega, K);
  const k4 = rhs(th.map((v, i) => v + dt * k3[i]), omega, K);
  return th.map((v, i) => posMod(v + (dt / 6) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]), TWO_PI));
}
if (typeof document !== "undefined") {
  const cv = document.getElementById("c");
  if (cv) {
    const ctx = cv.getContext("2d");
    const n = 36, dt = 0.05;
    let K = 2.5;
    let theta = Array.from({ length: n }, (_, i) => (i / n) * TWO_PI);
    const omega = Array.from({ length: n }, (_, i) => ((i % 7) - 3) * 0.18);
    function draw() {
      ctx.clearRect(0, 0, cv.width, cv.height);
      const cx = cv.width / 2, cy = cv.height / 2, rad = 140;
      ctx.strokeStyle = "#334155"; ctx.beginPath(); ctx.arc(cx, cy, rad, 0, TWO_PI); ctx.stroke();
      theta = rk4Step(theta, omega, K, dt);
      let sx = 0, sy = 0;
      for (const th of theta) {
        const x = cx + Math.cos(th) * rad, y = cy + Math.sin(th) * rad;
        sx += Math.cos(th); sy += Math.sin(th);
        ctx.fillStyle = "#38bdf8"; ctx.beginPath(); ctx.arc(x, y, 5, 0, TWO_PI); ctx.fill();
      }
      ctx.strokeStyle = "#f97316"; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx + (sx / n) * rad, cy + (sy / n) * rad); ctx.stroke();
      requestAnimationFrame(draw);
    }
    requestAnimationFrame(draw);
  }
}

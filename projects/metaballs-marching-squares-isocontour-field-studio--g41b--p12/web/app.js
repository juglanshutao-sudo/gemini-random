const cv = document.getElementById("cv"), ctx = cv.getContext("2d"), isoEl = document.getElementById("iso");
const toggleBtn = document.getElementById("toggle");
let t = 0, running = true, rafId = null;
function interp(p, q, a, b, iso) {
  const diff = b - a;
  const f = Math.abs(diff) > 1e-12 ? Math.max(0, Math.min(1, (iso - a) / diff)) : 0.5;
  return p + f * (q - p);
}
function tick() {
  const dpr = window.devicePixelRatio || 1, W = 460;
  if (cv.width !== W * dpr) { cv.width = W * dpr; cv.height = W * dpr; cv.style.width = W + "px"; cv.style.height = W + "px"; }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  t += 0.025;
  const iso = +isoEl.value, N = 46, step = W / N;
  const balls = [[230 + 95*Math.cos(t), 230 + 75*Math.sin(t*1.3), 58], [230 + 85*Math.sin(t*0.9), 230 + 95*Math.cos(t*1.1), 52], [230 + 60*Math.cos(t*1.6), 230 - 65*Math.sin(t), 44]];
  const F = Array.from({length: N + 1}, (_, j) => Array.from({length: N + 1}, (_, i) => {
    const x = i * step, y = j * step; let s = 0;
    for (const [bx, by, r] of balls) s += (r*r) / ((x - bx)**2 + (y - by)**2 + 1e-4);
    return s;
  }));
  ctx.fillStyle = "#0b1120"; ctx.fillRect(0, 0, W, W);
  ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2; ctx.beginPath();
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const v00 = F[j][i], v10 = F[j][i+1], v11 = F[j+1][i+1], v01 = F[j+1][i];
    const mask = (v00 >= iso ? 1 : 0) | (v10 >= iso ? 2 : 0) | (v11 >= iso ? 4 : 0) | (v01 >= iso ? 8 : 0);
    if (mask === 0 || mask === 15) continue;
    const x0 = i*step, x1 = (i+1)*step, y0 = j*step, y1 = (j+1)*step;
    const e = {};
    if ((v00 >= iso) !== (v10 >= iso)) e[0] = [interp(x0, x1, v00, v10, iso), y0];
    if ((v10 >= iso) !== (v11 >= iso)) e[1] = [x1, interp(y0, y1, v10, v11, iso)];
    if ((v11 >= iso) !== (v01 >= iso)) e[2] = [interp(x1, x0, v11, v01, iso), y1];
    if ((v01 >= iso) !== (v00 >= iso)) e[3] = [x0, interp(y1, y0, v01, v00, iso)];
    if ((mask === 5 || mask === 10) && Object.keys(e).length === 4) {
      const center = 0.25 * (v00 + v10 + v11 + v01);
      const pairs = ((mask === 5 && center >= iso) || (mask === 10 && center < iso)) ? [[e[0], e[1]], [e[2], e[3]]] : [[e[0], e[3]], [e[1], e[2]]];
      for (const [p, q] of pairs) { ctx.moveTo(p[0], p[1]); ctx.lineTo(q[0], q[1]); }
    } else {
      const pts = Object.values(e);
      if (pts.length === 2) { ctx.moveTo(pts[0][0], pts[0][1]); ctx.lineTo(pts[1][0], pts[1][1]); }
    }
  }
  ctx.stroke();
  if (running) rafId = requestAnimationFrame(tick);
}
toggleBtn.onclick = () => { running = !running; toggleBtn.textContent = running ? "Pause" : "Play"; if (running) rafId = requestAnimationFrame(tick); else if (rafId) cancelAnimationFrame(rafId); };
window.addEventListener("beforeunload", () => { if (rafId) cancelAnimationFrame(rafId); });
rafId = requestAnimationFrame(tick);

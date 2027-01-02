const simC = document.getElementById("sim"), ctx = simC.getContext("2d");
const histC = document.getElementById("hist"), hctx = histC.getContext("2d");
const statsEl = document.getElementById("stats");
let particles = [], running = true, N = 80, R = 6, V0 = 150;
function clampWalls() {
  for (const p of particles) {
    if (p.x < R) { p.x = R; p.vx = Math.abs(p.vx); } else if (p.x > simC.width - R) { p.x = simC.width - R; p.vx = -Math.abs(p.vx); }
    if (p.y < R) { p.y = R; p.vy = Math.abs(p.vy); } else if (p.y > simC.height - R) { p.y = simC.height - R; p.vy = -Math.abs(p.vy); }
  }
}
function reset() {
  particles = [];
  const cols = Math.ceil(Math.sqrt(N));
  const dx = simC.width / (cols + 1), dy = simC.height / (Math.ceil(N / cols) + 1);
  for (let i = 0; i < N; i++) {
    const a = Math.random() * Math.PI * 2;
    particles.push({x: (i % cols + 1) * dx, y: (Math.floor(i / cols) + 1) * dy, vx: V0 * Math.cos(a), vy: V0 * Math.sin(a)});
  }
}
function step(dt) {
  for (const p of particles) { p.x += p.vx * dt; p.y += p.vy * dt; }
  clampWalls();
  const md = 2 * R, md2 = md * md;
  for (let i = 0; i < particles.length; i++) {
    for (let j = i + 1; j < particles.length; j++) {
      const a = particles[i], b = particles[j];
      const dx = b.x - a.x, dy = b.y - a.y, d2 = dx * dx + dy * dy;
      if (d2 < md2) {
        const d = d2 > 1e-9 ? Math.sqrt(d2) : 0;
        const nx = d > 0 ? dx / d : 1, ny = d > 0 ? dy / d : 0;
        const vn = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny;
        if (vn < 0) { a.vx += vn * nx; a.vy += vn * ny; b.vx -= vn * nx; b.vy -= vn * ny; }
        const ov = 0.5 * (md - d);
        a.x -= ov * nx; a.y -= ov * ny; b.x += ov * nx; b.y += ov * ny;
      }
    }
  }
  clampWalls();
}
function draw() {
  ctx.clearRect(0, 0, simC.width, simC.height);
  let ke = 0;
  const speeds = [];
  for (const p of particles) {
    const s = Math.hypot(p.vx, p.vy);
    speeds.push(s); ke += 0.5 * s * s;
    const hue = Math.max(0, 240 - Math.min(240, s * 0.75));
    ctx.fillStyle = `hsl(${hue},90%,60%)`;
    ctx.beginPath(); ctx.arc(p.x, p.y, R, 0, Math.PI * 2); ctx.fill();
  }
  const meanKe = particles.length ? ke / particles.length : 0;
  statsEl.textContent = `N=${particles.length} | Mean KE=${meanKe.toFixed(1)}/particle`;
  hctx.clearRect(0, 0, histC.width, histC.height);
  const bins = 16;
  const vmax = Math.max(200, ...speeds.map(s => s * 1.15));
  const counts = new Array(bins).fill(0);
  for (const s of speeds) counts[Math.min(bins - 1, Math.floor((s / vmax) * bins))]++;
  const bw = (histC.width - 40) / bins;
  const maxC = Math.max(10, ...counts);
  for (let i = 0; i < bins; i++) {
    const bh = (counts[i] / maxC) * (histC.height - 60);
    hctx.fillStyle = "#38bdf8";
    hctx.fillRect(20 + i * bw, histC.height - 30 - bh, bw - 3, bh);
  }
  const s2 = meanKe;
  if (s2 > 1e-6) {
    hctx.strokeStyle = "#f97316"; hctx.lineWidth = 2.5; hctx.beginPath();
    for (let px = 0; px <= histC.width - 40; px += 4) {
      const v = (px / (histC.width - 40)) * vmax;
      const pdf = (v / s2) * Math.exp(-(v * v) / (2 * s2));
      const expected = pdf * particles.length * (vmax / bins);
      const y = histC.height - 30 - (expected / maxC) * (histC.height - 60);
      if (px === 0) hctx.moveTo(20 + px, y); else hctx.lineTo(20 + px, y);
    }
    hctx.stroke();
  }
}
function loop() { if (running) step(0.012); draw(); requestAnimationFrame(loop); }
document.getElementById("btnReset").onclick = reset;
document.getElementById("btnToggle").onclick = () => { running = !running; };
reset(); loop();

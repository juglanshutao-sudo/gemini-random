const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const sepEl = document.getElementById("sep"), aliEl = document.getElementById("ali"), cohEl = document.getElementById("coh");
const boids = Array.from({ length: 80 }, () => ({ x: Math.random() * cv.width, y: Math.random() * cv.height, vx: (Math.random() - 0.5) * 4, vy: (Math.random() - 0.5) * 4 }));
let pred = { x: cv.width * 0.5, y: cv.height * 0.5, vx: 1.4, vy: 1.1 };
function wrap(v, m) { return ((v % m) + m) % m; }
function tick() {
  const wS = +sepEl.value, wA = +aliEl.value, wC = +cohEl.value;
  const cell = 50, nx = Math.ceil(cv.width / cell), ny = Math.ceil(cv.height / cell);
  const grid = new Map();
  for (let i = 0; i < boids.length; i++) {
    const k = `${Math.floor(boids[i].x / cell) % nx},${Math.floor(boids[i].y / cell) % ny}`;
    if (!grid.has(k)) grid.set(k, []);
    grid.get(k).push(i);
  }
  pred.x = wrap(pred.x + pred.vx, cv.width); pred.y = wrap(pred.y + pred.vy, cv.height);
  for (let i = 0; i < boids.length; i++) {
    const b = boids[i];
    const cx = Math.floor(b.x / cell) % nx, cy = Math.floor(b.y / cell) % ny;
    let sx = 0, sy = 0, ax = 0, ay = 0, mx = 0, my = 0, c = 0;
    for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) {
      const list = grid.get(`${(cx + dx + nx) % nx},${(cy + dy + ny) % ny}`);
      if (!list) continue;
      for (const j of list) {
        if (i === j) continue;
        const o = boids[j];
        let rx = o.x - b.x, ry = o.y - b.y;
        if (rx > cv.width / 2) rx -= cv.width; else if (rx < -cv.width / 2) rx += cv.width;
        if (ry > cv.height / 2) ry -= cv.height; else if (ry < -cv.height / 2) ry += cv.height;
        const d2 = rx * rx + ry * ry;
        if (d2 < 2500) { c++; ax += o.vx; ay += o.vy; mx += rx; my += ry; if (d2 < 324 && d2 > 1) { sx -= rx / d2; sy -= ry / d2; } }
      }
    }
    if (c) { b.vx += 0.04 * (wS * sx * 18 + wA * (ax / c - b.vx) + wC * (mx / c) * 0.05); b.vy += 0.04 * (wS * sy * 18 + wA * (ay / c - b.vy) + wC * (my / c) * 0.05); }
    const px = b.x - pred.x, py = b.y - pred.y, pd2 = px * px + py * py;
    if (pd2 > 1 && pd2 < 4900) { const pd = Math.sqrt(pd2); b.vx += 0.25 * px / pd; b.vy += 0.25 * py / pd; }
    const sp = Math.hypot(b.vx, b.vy); if (sp > 3.6) { b.vx *= 3.6 / sp; b.vy *= 3.6 / sp; }
    b.x = wrap(b.x + b.vx, cv.width); b.y = wrap(b.y + b.vy, cv.height);
  }
  ctx.fillStyle = "rgba(11,16,32,0.35)"; ctx.fillRect(0, 0, cv.width, cv.height);
  ctx.fillStyle = "#38bdf8";
  for (const b of boids) { ctx.beginPath(); ctx.arc(b.x, b.y, 3, 0, Math.PI * 2); ctx.fill(); }
  ctx.fillStyle = "#f43f5e"; ctx.beginPath(); ctx.arc(pred.x, pred.y, 6, 0, Math.PI * 2); ctx.fill();
  requestAnimationFrame(tick);
}
tick();

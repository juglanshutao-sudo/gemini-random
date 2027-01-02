(function () {
  "use strict";

  const cv = document.getElementById("flock-cv");
  const ctx = cv.getContext("2d");
  const W = cv.width, H = cv.height;
  const CELL = 70;
  const sepSl = document.getElementById("sep-sl");
  const aliSl = document.getElementById("ali-sl");
  const cohSl = document.getElementById("coh-sl");
  const sepV = document.getElementById("sep-v");
  const aliV = document.getElementById("ali-v");
  const cohV = document.getElementById("coh-v");
  const chkHash = document.getElementById("chk-hash");
  const statusEl = document.getElementById("flock-status");
  const btnPlay = document.getElementById("btn-play");

  let rng = 1337;
  const rand = () => { rng = (rng * 1664525 + 1013904223) >>> 0; return rng / 4294967296; };

  const boids = Array.from({ length: 90 }, () => {
    const a = rand() * Math.PI * 2;
    return { x: rand() * W, y: rand() * H, vx: Math.cos(a) * 2.4, vy: Math.sin(a) * 2.4 };
  });
  const hawks = Array.from({ length: 2 }, () => {
    const a = rand() * Math.PI * 2;
    return { x: rand() * W, y: rand() * H, vx: Math.cos(a) * 2.8, vy: Math.sin(a) * 2.8 };
  });

  let rafId = null;

  function step() {
    const wSep = parseFloat(sepSl.value);
    const wAli = parseFloat(aliSl.value);
    const wCoh = parseFloat(cohSl.value);
    const cols = Math.ceil(W / CELL), rows = Math.ceil(H / CELL);
    const grid = new Map();
    boids.forEach((b, i) => {
      const k = Math.floor(b.y / CELL) * cols + Math.floor(b.x / CELL);
      if (!grid.has(k)) grid.set(k, []);
      grid.get(k).push(i);
    });

    for (let i = 0; i < boids.length; i++) {
      const b = boids[i];
      const cx = Math.floor(b.x / CELL), cy = Math.floor(b.y / CELL);
      let sx = 0, sy = 0, ax = 0, ay = 0, mx = 0, my = 0, cnt = 0;
      for (let dy = -1; dy <= 1; dy++) {
        for (let dx = -1; dx <= 1; dx++) {
          const nx = (cx + dx + cols) % cols, ny = (cy + dy + rows) % rows;
          const bucket = grid.get(ny * cols + nx);
          if (!bucket) continue;
          for (const j of bucket) {
            if (j === i) continue;
            const o = boids[j];
            let ddx = o.x - b.x, ddy = o.y - b.y;
            if (ddx > W / 2) ddx -= W; if (ddx < -W / 2) ddx += W;
            if (ddy > H / 2) ddy -= H; if (ddy < -H / 2) ddy += H;
            const d = Math.hypot(ddx, ddy);
            if (d > 0 && d < 62) {
              cnt++;
              ax += o.vx; ay += o.vy;
              mx += ddx; my += ddy;
              if (d < 20) { sx -= ddx / d; sy -= ddy / d; }
            }
          }
        }
      }
      if (cnt > 0) {
        b.vx += (sx * wSep * 0.09) + ((ax / cnt - b.vx) * wAli * 0.05) + ((mx / cnt) * wCoh * 0.004);
        b.vy += (sy * wSep * 0.09) + ((ay / cnt - b.vy) * wAli * 0.05) + ((my / cnt) * wCoh * 0.004);
      }
      for (const h of hawks) {
        const ddx = b.x - h.x, ddy = b.y - h.y;
        const d = Math.hypot(ddx, ddy);
        if (d > 0 && d < 95) { b.vx += (ddx / d) * 0.35; b.vy += (ddy / d) * 0.35; }
      }
      const sp = Math.hypot(b.vx, b.vy) || 1;
      const cl = Math.max(1.5, Math.min(3.4, sp));
      b.vx = (b.vx / sp) * cl; b.vy = (b.vy / sp) * cl;
    }

    for (const b of boids) {
      b.x = (b.x + b.vx + W) % W;
      b.y = (b.y + b.vy + H) % H;
    }
    for (const h of hawks) {
      let best = null, bestD = 1e9;
      for (const b of boids) {
        const d = Math.hypot(b.x - h.x, b.y - h.y);
        if (d < bestD) { bestD = d; best = b; }
      }
      if (best) {
        h.vx += ((best.x - h.x) / (bestD || 1)) * 0.14;
        h.vy += ((best.y - h.y) / (bestD || 1)) * 0.14;
      }
      const sp = Math.hypot(h.vx, h.vy) || 1;
      h.vx = (h.vx / sp) * 2.9; h.vy = (h.vy / sp) * 2.9;
      h.x = (h.x + h.vx + W) % W;
      h.y = (h.y + h.vy + H) % H;
    }
  }

  function draw() {
    sepV.textContent = parseFloat(sepSl.value).toFixed(1);
    aliV.textContent = parseFloat(aliSl.value).toFixed(1);
    cohV.textContent = parseFloat(cohSl.value).toFixed(1);
    statusEl.textContent = `${boids.length} Starlings · ${hawks.length} Hawks · ${rafId ? "Running" : "Paused"}`;

    ctx.fillStyle = "#FAF6EC";
    ctx.fillRect(0, 0, W, H);

    if (chkHash.checked) {
      ctx.strokeStyle = "rgba(46, 91, 71, 0.16)";
      ctx.lineWidth = 1;
      for (let x = CELL; x < W; x += CELL) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
      for (let y = CELL; y < H; y += CELL) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
    }

    ctx.fillStyle = "#1F2937";
    for (const b of boids) {
      const a = Math.atan2(b.vy, b.vx);
      ctx.save(); ctx.translate(b.x, b.y); ctx.rotate(a);
      ctx.beginPath(); ctx.moveTo(7, 0); ctx.lineTo(-5, 3.2); ctx.lineTo(-3, 0); ctx.lineTo(-5, -3.2); ctx.closePath();
      ctx.fill(); ctx.restore();
    }
    ctx.fillStyle = "#B43B27";
    for (const h of hawks) {
      const a = Math.atan2(h.vy, h.vx);
      ctx.save(); ctx.translate(h.x, h.y); ctx.rotate(a);
      ctx.beginPath(); ctx.moveTo(11, 0); ctx.lineTo(-7, 5); ctx.lineTo(-4, 0); ctx.lineTo(-7, -5); ctx.closePath();
      ctx.fill(); ctx.restore();
    }
  }

  function stopAnim() {
    if (rafId !== null) { cancelAnimationFrame(rafId); rafId = null; btnPlay.textContent = "Animate"; draw(); }
  }
  function loop() { step(); draw(); rafId = requestAnimationFrame(loop); }

  btnPlay.addEventListener("click", () => {
    if (rafId !== null) stopAnim();
    else { btnPlay.textContent = "Pause"; rafId = requestAnimationFrame(loop); }
  });
  document.getElementById("btn-step").addEventListener("click", () => {
    stopAnim();
    for (let i = 0; i < 8; i++) step();
    draw();
  });
  [sepSl, aliSl, cohSl, chkHash].forEach(el => el.addEventListener("input", draw));

  for (let i = 0; i < 16; i++) step();
  draw();
})();

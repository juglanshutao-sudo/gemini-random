(() => {
  const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
  const aliEl = document.getElementById("ali");
  const boids = Array.from({length: 70}, (_, i) => ({
    x: (i * 53) % cv.width, y: (i * 97) % cv.height,
    vx: Math.cos(i) * 2.5, vy: Math.sin(i) * 2.5,
  }));
  function tick() {
    const wAli = parseFloat(aliEl.value);
    ctx.fillStyle = "rgba(9,13,22,0.35)"; ctx.fillRect(0, 0, cv.width, cv.height);
    for (let i = 0; i < boids.length; i++) {
      let sx = 0, sy = 0, ax = 0, ay = 0, cx = 0, cy = 0, cnt = 0;
      const b = boids[i];
      for (let j = 0; j < boids.length; j++) {
        if (i === j) continue;
        const o = boids[j], dx = b.x - o.x, dy = b.y - o.y, d2 = dx * dx + dy * dy;
        if (d2 > 1e-4 && d2 < 2025) {
          cnt++; ax += o.vx; ay += o.vy; cx += o.x; cy += o.y;
          if (d2 < 324) { const d = Math.sqrt(d2); sx += dx / d; sy += dy / d; }
        }
      }
      if (cnt > 0) {
        b.vx += (1.5 * sx + wAli * (ax / cnt - b.vx) + 0.015 * (cx / cnt - b.x)) * 0.15;
        b.vy += (1.5 * sy + wAli * (ay / cnt - b.vy) + 0.015 * (cy / cnt - b.y)) * 0.15;
      }
      const sp = Math.hypot(b.vx, b.vy);
      if (sp > 3.6) { b.vx = b.vx / sp * 3.6; b.vy = b.vy / sp * 3.6; }
      b.x = (b.x + b.vx + cv.width) % cv.width;
      b.y = (b.y + b.vy + cv.height) % cv.height;
      ctx.fillStyle = "#38bdf8"; ctx.fillRect(b.x - 2, b.y - 2, 4, 4);
    }
    requestAnimationFrame(tick);
  }
  tick();
})();

const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
let charges = [{ x: 160, y: 180, q: 1 }, { x: 320, y: 180, q: -1 }];

function field(x, y) {
  let ex = 0, ey = 0;
  for (const c of charges) {
    const dx = x - c.x, dy = y - c.y;
    const r2 = dx * dx + dy * dy + 64;
    const inv = c.q / (r2 * Math.sqrt(r2));
    ex += dx * inv; ey += dy * inv;
  }
  return [ex, ey];
}

function potential(x, y) {
  let v = 0;
  for (const c of charges) {
    const r = Math.hypot(x - c.x, y - c.y);
    v += c.q / Math.sqrt(r * r + 64);
  }
  return v;
}

function draw() {
  ctx.fillStyle = "#020617";
  ctx.fillRect(0, 0, cv.width, cv.height);
  // Equipotential band visualization
  const cell = 6;
  for (let y = 0; y < cv.height; y += cell) {
    for (let x = 0; x < cv.width; x += cell) {
      const v = potential(x + 3, y + 3) * 120;
      const band = Math.abs((v % 1.0 + 1.0) % 1.0 - 0.5);
      if (band < 0.08) {
        ctx.fillStyle = v > 0 ? "rgba(239,68,68,0.28)" : "rgba(59,130,246,0.28)";
        ctx.fillRect(x, y, cell, cell);
      }
    }
  }
  // RK2 streamlines with charge-proximity termination
  for (const c of charges) {
    const dir = c.q > 0 ? 1 : -1;
    for (let a = 0; a < 12; a++) {
      const ang = (a / 12) * Math.PI * 2;
      let x = c.x + Math.cos(ang) * 12, y = c.y + Math.sin(ang) * 12;
      ctx.beginPath(); ctx.moveTo(x, y);
      for (let s = 0; s < 140; s++) {
        const [ex1, ey1] = field(x, y);
        const m1 = Math.hypot(ex1, ey1);
        if (m1 < 1e-9) break;
        const mx = x + dir * 2.5 * ex1 / m1, my = y + dir * 2.5 * ey1 / m1;
        const [ex2, ey2] = field(mx, my);
        const m2 = Math.hypot(ex2, ey2);
        if (m2 < 1e-9) break;
        x += dir * 5 * ex2 / m2; y += dir * 5 * ey2 / m2;
        if (x < 0 || x > cv.width || y < 0 || y > cv.height) break;
        ctx.lineTo(x, y);
        if (charges.some(o => o !== c && Math.hypot(x - o.x, y - o.y) < 10)) break;
      }
      ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 1.2; ctx.stroke();
    }
  }
  for (const c of charges) {
    ctx.beginPath(); ctx.arc(c.x, c.y, 10, 0, Math.PI * 2);
    ctx.fillStyle = c.q > 0 ? "#ef4444" : "#3b82f6"; ctx.fill();
  }
}

cv.addEventListener("click", (e) => {
  const r = cv.getBoundingClientRect();
  charges.push({ x: (e.clientX - r.left) * (cv.width / r.width), y: (e.clientY - r.top) * (cv.height / r.height), q: e.shiftKey ? -1 : 1 });
  draw();
});
document.getElementById("reset").addEventListener("click", () => {
  charges = [{ x: 160, y: 180, q: 1 }, { x: 320, y: 180, q: -1 }];
  draw();
});
draw();

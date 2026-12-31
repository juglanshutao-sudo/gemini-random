const cv = document.getElementById("cv"), ctx = cv.getContext("2d"), signEl = document.getElementById("sign");
let charges = [[160, 240, 1], [320, 240, -1]];
function field(x, y) {
  let ex = 0, ey = 0;
  for (const [cx, cy, q] of charges) {
    const dx = x - cx, dy = y - cy, r2 = dx*dx + dy*dy + 16, r = Math.sqrt(r2);
    ex += q * dx / (r2 * r); ey += q * dy / (r2 * r);
  }
  return [ex, ey];
}
function draw() {
  const dpr = window.devicePixelRatio || 1, W = 480;
  if (cv.width !== W * dpr) { cv.width = W * dpr; cv.height = W * dpr; cv.style.width = W + "px"; cv.style.height = W + "px"; }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.fillStyle = "#0b1120"; ctx.fillRect(0, 0, W, W);
  ctx.strokeStyle = "rgba(56,189,248,0.65)"; ctx.lineWidth = 1.4;
  for (const [cx, cy, q] of charges) {
    const dir = q > 0 ? 1 : -1;
    for (let k = 0; k < 14; k++) {
      const ang = (k / 14) * Math.PI * 2;
      let x = cx + 10 * Math.cos(ang), y = cy + 10 * Math.sin(ang);
      ctx.beginPath(); ctx.moveTo(x, y);
      for (let s = 0; s < 120; s++) {
        const [ex, ey] = field(x, y), m = Math.hypot(ex, ey);
        if (m < 1e-8) break;
        x += dir * 4 * ex / m; y += dir * 4 * ey / m;
        ctx.lineTo(x, y);
        if (x < 0 || x > W || y < 0 || y > W) break;
      }
      ctx.stroke();
    }
  }
  for (const [cx, cy, q] of charges) {
    ctx.fillStyle = q > 0 ? "#ef4444" : "#3b82f6";
    ctx.beginPath(); ctx.arc(cx, cy, 8, 0, Math.PI * 2); ctx.fill();
  }
}
cv.onclick = (ev) => {
  const r = cv.getBoundingClientRect();
  charges.push([(ev.clientX - r.left) * 480 / r.width, (ev.clientY - r.top) * 480 / r.height, +signEl.value]);
  draw();
};
document.getElementById("reset").onclick = () => { charges = [[160, 240, 1], [320, 240, -1]]; draw(); };
draw();

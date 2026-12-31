const canvas = document.getElementById("stage");
const ctx = canvas.getContext("2d");
const W = canvas.width, H = canvas.height;
const segments = [
  [[20, 20], [W - 20, 20]], [[W - 20, 20], [W - 20, H - 20]],
  [[W - 20, H - 20], [20, H - 20]], [[20, H - 20], [20, 20]],
  [[140, 110], [260, 110]], [[260, 110], [260, 200]], [[260, 200], [140, 200]], [[140, 200], [140, 110]],
  [[410, 150], [540, 260]], [[540, 260], [440, 320]], [[440, 320], [410, 150]],
  [[200, 320], [330, 360]],
];
let light = [320, 240];

function raySeg(ox, oy, ang, seg) {
  const dx = Math.cos(ang), dy = Math.sin(ang);
  const [x1, y1] = seg[0], [x2, y2] = seg[1];
  const sx = x2 - x1, sy = y2 - y1;
  const denom = dx * sy - dy * sx;
  if (Math.abs(denom) < 1e-10) return null;
  const qpx = x1 - ox, qpy = y1 - oy;
  const t = (qpx * sy - qpy * sx) / denom;
  const u = (qpx * dy - qpy * dx) / denom;
  if (t > 1e-6 && u >= -1e-7 && u <= 1 + 1e-7) return [t, ox + t * dx, oy + t * dy];
  return null;
}

function draw() {
  ctx.fillStyle = "#020617";
  ctx.fillRect(0, 0, W, H);
  const [ox, oy] = light;
  const angles = [];
  for (const s of segments) {
    for (const [px, py] of s) {
      if (Math.abs(px - ox) < 1e-9 && Math.abs(py - oy) < 1e-9) continue;
      const a = Math.atan2(py - oy, px - ox);
      angles.push(a - 1e-4, a, a + 1e-4);
    }
  }
  const hits = [];
  for (const a of angles) {
    let best = null;
    for (const s of segments) {
      const h = raySeg(ox, oy, a, s);
      if (h && (!best || h[0] < best[0])) best = h;
    }
    if (best) hits.push([Math.atan2(best[2] - oy, best[1] - ox), best[1], best[2]]);
  }
  hits.sort((a, b) => a[0] - b[0]);
  if (hits.length >= 3) {
    const grad = ctx.createRadialGradient(ox, oy, 8, ox, oy, 380);
    grad.addColorStop(0, "rgba(250, 204, 21, 0.78)");
    grad.addColorStop(1, "rgba(56, 189, 248, 0.12)");
    ctx.fillStyle = grad;
    ctx.beginPath();
    hits.forEach((h, i) => (i === 0 ? ctx.moveTo(h[1], h[2]) : ctx.lineTo(h[1], h[2])));
    ctx.closePath();
    ctx.fill();
  }
  ctx.strokeStyle = "#f8fafc";
  ctx.lineWidth = 2.2;
  for (const s of segments) {
    ctx.beginPath();
    ctx.moveTo(s[0][0], s[0][1]);
    ctx.lineTo(s[1][0], s[1][1]);
    ctx.stroke();
  }
  ctx.fillStyle = "#fde047";
  ctx.beginPath();
  ctx.arc(ox, oy, 6, 0, Math.PI * 2);
  ctx.fill();
}

canvas.addEventListener("mousemove", (e) => {
  const rect = canvas.getBoundingClientRect();
  const sx = (e.clientX - rect.left) * (canvas.width / rect.width);
  const sy = (e.clientY - rect.top) * (canvas.height / rect.height);
  light = [Math.max(22, Math.min(W - 22, sx)), Math.max(22, Math.min(H - 22, sy))];
  draw();
});
draw();

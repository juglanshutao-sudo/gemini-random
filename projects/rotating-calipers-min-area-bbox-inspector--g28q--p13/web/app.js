const cv = document.getElementById("cv"), ctx = cv.getContext("2d"), info = document.getElementById("info");
let pts = [];
function hull(ps) {
  const sorted = [...ps].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const s = [];
  for (const p of sorted) {
    if (!s.length || Math.hypot(p[0] - s[s.length - 1][0], p[1] - s[s.length - 1][1]) > 1e-9) s.push(p);
  }
  if (s.length <= 2) return s;
  const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lo = [], up = [];
  for (const p of s) { while (lo.length >= 2 && cross(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); }
  for (let i = s.length - 1; i >= 0; i--) { const p = s[i]; while (up.length >= 2 && cross(up[up.length - 2], up[up.length - 1], p) <= 0) up.pop(); up.push(p); }
  return lo.slice(0, -1).concat(up.slice(0, -1));
}
function minBox(h) {
  if (h.length < 3) return null;
  let best = null;
  for (let i = 0; i < h.length; i++) {
    const a = h[i], b = h[(i + 1) % h.length];
    const ex = b[0] - a[0], ey = b[1] - a[1], L = Math.hypot(ex, ey);
    if (L < 1e-9) continue;
    const ux = ex / L, uy = ey / L, vx = -uy, vy = ux;
    let mnu = Infinity, mxu = -Infinity, mnv = Infinity, mxv = -Infinity;
    for (const [x, y] of h) {
      const pu = x * ux + y * uy, pv = x * vx + y * vy;
      if (pu < mnu) mnu = pu; if (pu > mxu) mxu = pu;
      if (pv < mnv) mnv = pv; if (pv > mxv) mxv = pv;
    }
    const area = (mxu - mnu) * (mxv - mnv);
    if (!best || area < best.area) {
      best = {area, corners: [
        [mnu * ux + mnv * vx, mnu * uy + mnv * vy], [mxu * ux + mnv * vx, mxu * uy + mnv * vy],
        [mxu * ux + mxv * vx, mxu * uy + mxv * vy], [mnu * ux + mxv * vx, mnu * uy + mxv * vy]
      ]};
    }
  }
  return best;
}
function draw() {
  ctx.clearRect(0, 0, cv.width, cv.height);
  const h = hull(pts), box = minBox(h);
  if (box) {
    ctx.strokeStyle = "#f97316"; ctx.lineWidth = 2; ctx.beginPath();
    box.corners.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
    ctx.closePath(); ctx.stroke();
    info.textContent = `Points: ${pts.length} | Hull: ${h.length} | Min Area: ${box.area.toFixed(1)} px^2`;
  } else if (h.length === 2) {
    const len = Math.hypot(h[1][0] - h[0][0], h[1][1] - h[0][1]);
    info.textContent = `Points: ${pts.length} | Collinear/Line (len=${len.toFixed(1)} px, Area: 0.0 px^2)`;
  } else {
    info.textContent = `Points: ${pts.length} (click canvas to add)`;
  }
  if (h.length >= 2) {
    ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 1.5; ctx.beginPath();
    h.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
    ctx.closePath(); ctx.stroke();
  }
  ctx.fillStyle = "#f8fafc";
  for (const [x, y] of pts) { ctx.beginPath(); ctx.arc(x, y, 4, 0, Math.PI * 2); ctx.fill(); }
}
cv.onclick = e => {
  const r = cv.getBoundingClientRect();
  pts.push([(e.clientX - r.left) * (cv.width / r.width), (e.clientY - r.top) * (cv.height / r.height)]);
  draw();
};
document.getElementById("btnRand").onclick = () => {
  pts = Array.from({length: 18}, () => {
    const t = Math.random() * 2 - 1, u = Math.random() * 0.4 - 0.2;
    return [300 + t * 180 - u * 80, 220 + t * 90 + u * 140];
  });
  draw();
};
document.getElementById("btnClear").onclick = () => { pts = []; draw(); };
document.getElementById("btnRand").click();

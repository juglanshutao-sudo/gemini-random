const EPS = 1e-9;
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const inC = (c, p) => dist([c[0], c[1]], p) <= c[2] + EPS;
const c2 = (a, b) => [0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]), 0.5 * dist(a, b)];
function c3(a, b, c) {
  const [ax, ay] = a, [bx, by] = b, [cx, cy] = c;
  const d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by));
  if (Math.abs(d) < 1e-12) return [c2(a, b), c2(b, c), c2(a, c)].sort((u, v) => v[2] - u[2])[0];
  const ux = ((ax*ax + ay*ay) * (by - cy) + (bx*bx + by*by) * (cy - ay) + (cx*cx + cy*cy) * (ay - by)) / d;
  const uy = ((ax*ax + ay*ay) * (cx - bx) + (bx*bx + by*by) * (ax - cx) + (cx*cx + cy*cy) * (bx - ax)) / d;
  return [ux, uy, dist([ux, uy], a)];
}
function welzl(points) {
  if (!points.length) return {circle: [0, 0, 0], support: []};
  const pts = points.slice();
  let c = [pts[0][0], pts[0][1], 0], sup = [pts[0]];
  for (let i = 1; i < pts.length; i++) {
    const p = pts[i];
    if (!inC(c, p)) {
      c = [p[0], p[1], 0]; sup = [p];
      for (let j = 0; j < i; j++) {
        const q = pts[j];
        if (!inC(c, q)) {
          c = c2(p, q); sup = [p, q];
          for (let k = 0; k < j; k++) {
            const r = pts[k];
            if (!inC(c, r)) { c = c3(p, q, r); sup = [p, q, r]; }
          }
        }
      }
    }
  }
  return {circle: c, support: sup};
}
if (typeof document !== "undefined") {
  const cv = document.getElementById("cv"), ctx = cv.getContext("2d"), info = document.getElementById("info");
  let pts = [[180, 160], [310, 140], [260, 290], [210, 210], [340, 230]];
  function draw() {
    ctx.fillStyle = "#020617"; ctx.fillRect(0, 0, cv.width, cv.height);
    const {circle, support} = welzl(pts);
    if (pts.length) {
      ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(circle[0], circle[1], circle[2], 0, 2 * Math.PI); ctx.stroke();
    }
    for (const p of pts) {
      const isSup = support.some(s => s[0] === p[0] && s[1] === p[1]);
      ctx.fillStyle = isSup ? "#f43f5e" : "#e2e8f0";
      ctx.beginPath(); ctx.arc(p[0], p[1], isSup ? 6 : 4, 0, 2 * Math.PI); ctx.fill();
    }
    info.textContent = `Points: ${pts.length} | Radius: ${circle[2].toFixed(1)}px | Support Set: ${support.length} pts`;
  }
  cv.onclick = (e) => {
    const r = cv.getBoundingClientRect();
    pts.push([(e.clientX - r.left) * (cv.width / r.width), (e.clientY - r.top) * (cv.height / r.height)]); draw();
  };
  document.getElementById("randBtn").onclick = () => {
    pts = Array.from({length: 16}, () => [110 + Math.random() * 300, 90 + Math.random() * 240]); draw();
  };
  document.getElementById("clearBtn").onclick = () => { pts = []; draw(); };
  draw();
}

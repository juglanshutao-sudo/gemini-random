const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const depthEl = document.getElementById("depth"), critEl = document.getElementById("crit"), clsEl = document.getElementById("cls");
function initData() {
  const arr = [];
  for (let i = 0; i < 60; i++) { const x = Math.random(), y = Math.random(); arr.push([x, y, (x > 0.5) ^ (y > 0.5) ? 1 : 0]); }
  return arr;
}
let pts = initData();
function imp(ys, crit) {
  if (!ys.length) return 0;
  let c1 = 0; for (const v of ys) c1 += v;
  const p1 = c1 / ys.length, p0 = 1 - p1;
  if (crit === "gini") return 1 - p0*p0 - p1*p1;
  return -(p0 > 0 ? p0 * Math.log2(p0) : 0) - (p1 > 0 ? p1 * Math.log2(p1) : 0);
}
function build(data, d, maxD, crit) {
  let c1 = 0; for (const p of data) c1 += p[2];
  const pred = c1 * 2 >= data.length ? 1 : 0;
  if (d >= maxD || c1 === 0 || c1 === data.length) return {pred};
  const base = imp(data.map(p => p[2]), crit);
  let bestG = 0, bestF = -1, bestT = 0;
  for (const f of [0, 1]) {
    const s = [...data].sort((a, b) => a[f] - b[f]);
    for (let i = 1; i < s.length; i++) {
      const thr = 0.5 * (s[i-1][f] + s[i][f]);
      const g = base - (i/s.length)*imp(s.slice(0,i).map(p=>p[2]), crit) - ((s.length-i)/s.length)*imp(s.slice(i).map(p=>p[2]), crit);
      if (g > bestG) { bestG = g; bestF = f; bestT = thr; }
    }
  }
  if (bestF < 0) return {pred};
  return {pred, f: bestF, t: bestT, l: build(data.filter(p=>p[bestF]<=bestT), d+1, maxD, crit), r: build(data.filter(p=>p[bestF]>bestT), d+1, maxD, crit)};
}
function predTree(node, x, y) { while (node.f !== undefined) node = (node.f === 0 ? x : y) <= node.t ? node.l : node.r; return node.pred; }
function draw() {
  const dpr = window.devicePixelRatio || 1, W = 440;
  if (cv.width !== W * dpr) { cv.width = W * dpr; cv.height = W * dpr; cv.style.width = W + "px"; cv.style.height = W + "px"; }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const tree = build(pts, 0, +depthEl.value, critEl.value);
  for (let py = 0; py < W; py += 4) for (let px = 0; px < W; px += 4) {
    ctx.fillStyle = predTree(tree, px/W, py/W) ? "rgba(251,191,36,0.28)" : "rgba(56,189,248,0.28)";
    ctx.fillRect(px, py, 4, 4);
  }
  for (const [x, y, c] of pts) {
    ctx.fillStyle = c ? "#fbbf24" : "#38bdf8";
    ctx.beginPath(); ctx.arc(x*W, y*W, 4, 0, Math.PI*2); ctx.fill();
  }
}
cv.onclick = (ev) => {
  const rect = cv.getBoundingClientRect();
  pts.push([(ev.clientX - rect.left) / rect.width, (ev.clientY - rect.top) / rect.height, +clsEl.value]);
  draw();
};
document.getElementById("reset").onclick = () => { pts = initData(); draw(); };
depthEl.oninput = draw; critEl.onchange = draw; draw();

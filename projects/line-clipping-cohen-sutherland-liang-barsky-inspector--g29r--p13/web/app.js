const cv = document.getElementById("cv"), ctx = cv.getContext("2d"), info = document.getElementById("info");
const W = {xmin: 150, ymin: 95, xmax: 450, ymax: 325};
let segs = [];
function liangBarsky(x0, y0, x1, y1) {
  const dx = x1 - x0, dy = y1 - y0;
  let t0 = 0, t1 = 1;
  for (const [p, q] of [[-dx, x0 - W.xmin], [dx, W.xmax - x0], [-dy, y0 - W.ymin], [dy, W.ymax - y0]]) {
    if (p === 0) { if (q < 0) return null; }
    else {
      const t = q / p;
      if (p < 0) { if (t > t1) return null; if (t > t0) t0 = t; }
      else { if (t < t0) return null; if (t < t1) t1 = t; }
    }
  }
  return [x0 + t0 * dx, y0 + t0 * dy, x0 + t1 * dx, y0 + t1 * dy];
}
function draw() {
  ctx.clearRect(0, 0, cv.width, cv.height);
  ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2;
  ctx.strokeRect(W.xmin, W.ymin, W.xmax - W.xmin, W.ymax - W.ymin);
  let inside = 0;
  for (const [x0, y0, x1, y1] of segs) {
    ctx.strokeStyle = "rgba(148,163,184,0.35)"; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
    const cl = liangBarsky(x0, y0, x1, y1);
    if (cl) {
      inside++;
      ctx.strokeStyle = "#f97316"; ctx.lineWidth = 2.5;
      ctx.beginPath(); ctx.moveTo(cl[0], cl[1]); ctx.lineTo(cl[2], cl[3]); ctx.stroke();
    }
  }
  info.textContent = `Segments: ${segs.length} | Visible after clipping: ${inside}`;
}
document.getElementById("btnRand").onclick = () => {
  segs = Array.from({length: 28}, () => [Math.random() * 600, Math.random() * 420, Math.random() * 600, Math.random() * 420]);
  draw();
};
document.getElementById("btnRand").click();

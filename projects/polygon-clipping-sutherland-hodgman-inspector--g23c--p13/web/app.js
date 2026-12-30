const SUBJ = [[60,80],[340,120],[280,340],[100,290]];
const CLIP = [[120,100],[300,100],[300,300],[120,300]];
function drawPoly(ctx, pts, stroke, fill) {
  if (!pts.length) return;
  ctx.beginPath(); pts.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); ctx.closePath();
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  ctx.strokeStyle = stroke; ctx.lineWidth = 2; ctx.stroke();
}
if (typeof document !== "undefined") {
  const cv = document.getElementById("c");
  if (cv) {
    const ctx = cv.getContext("2d");
    drawPoly(ctx, SUBJ, "#38bdf8", "rgba(56,189,248,0.18)");
    drawPoly(ctx, CLIP, "#f97316", "rgba(249,115,22,0.12)");
  }
}

const polyA = [[120, 100], [340, 110], [320, 320], [180, 260], [100, 310]];
let polyB = [[210, 80], [460, 120], [420, 340], [230, 300]];
let dragIdx = -1;

function drawPoly(ctx, pts, stroke, fill) {
  ctx.beginPath();
  pts.forEach(([x, y], i) => i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y));
  ctx.closePath();
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  ctx.strokeStyle = stroke;
  ctx.lineWidth = 2;
  ctx.stroke();
}

function render() {
  const cv = document.getElementById("cv");
  const ctx = cv.getContext("2d");
  ctx.clearRect(0, 0, cv.width, cv.height);
  drawPoly(ctx, polyA, "#38bdf8", "rgba(56,189,248,0.18)");
  drawPoly(ctx, polyB, "#f59e0b", "rgba(245,158,11,0.18)");
  polyB.forEach(([x, y]) => {
    ctx.fillStyle = "#fbbf24";
    ctx.beginPath(); ctx.arc(x, y, 6, 0, Math.PI * 2); ctx.fill();
  });
}

if (typeof document !== "undefined") {
  const cv = document.getElementById("cv");
  const getPos = e => {
    const r = cv.getBoundingClientRect();
    return [(e.clientX - r.left) * (cv.width / r.width), (e.clientY - r.top) * (cv.height / r.height)];
  };
  cv.addEventListener("mousedown", e => {
    const [mx, my] = getPos(e);
    dragIdx = polyB.findIndex(([x, y]) => Math.hypot(x - mx, y - my) < 14);
  });
  cv.addEventListener("mousemove", e => {
    if (dragIdx >= 0) { polyB[dragIdx] = getPos(e); render(); }
  });
  window.addEventListener("mouseup", () => { dragIdx = -1; });
  render();
}

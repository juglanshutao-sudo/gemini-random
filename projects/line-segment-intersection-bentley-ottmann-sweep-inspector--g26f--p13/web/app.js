const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const sX = document.getElementById("sX");
const info = document.getElementById("info");

let segs = [], ixPts = [], animId = null;

function intersect(a, b) {
  const denom = (a.x1 - a.x2) * (b.y1 - b.y2) - (a.y1 - a.y2) * (b.x1 - b.x2);
  if (Math.abs(denom) < 1e-9) return null;
  const t = ((a.x1 - b.x1) * (b.y1 - b.y2) - (a.y1 - b.y1) * (b.x1 - b.x2)) / denom;
  const u = -((a.x1 - a.x2) * (a.y1 - b.y1) - (a.y1 - a.y2) * (a.x1 - b.x1)) / denom;
  if (t >= 0 && t <= 1 && u >= 0 && u <= 1) return { x: a.x1 + t * (a.x2 - a.x1), y: a.y1 + t * (a.y2 - a.y1), a: a.id, b: b.id };
  return null;
}

function randomize() {
  segs = [];
  for (let i = 0; i < 16; i++) {
    let x1 = 40 + Math.random() * 740, y1 = 40 + Math.random() * 440;
    let x2 = 40 + Math.random() * 740, y2 = 40 + Math.random() * 440;
    if (x1 > x2) { [x1, x2] = [x2, x1]; [y1, y2] = [y2, y1]; }
    segs.push({ id: i, x1, y1, x2, y2 });
  }
  ixPts = [];
  for (let i = 0; i < segs.length; i++) {
    for (let j = i + 1; j < segs.length; j++) {
      const p = intersect(segs[i], segs[j]);
      if (p) ixPts.push(p);
    }
  }
  render();
}

function render() {
  const sx = parseFloat(sX.value);
  document.getElementById("vX").textContent = sx.toFixed(0);
  ctx.clearRect(0, 0, cv.width, cv.height);

  // Active segments crossing sweep line
  const active = segs.filter(s => s.x1 <= sx && sx <= s.x2);
  segs.forEach(s => {
    const isAct = s.x1 <= sx && sx <= s.x2;
    ctx.strokeStyle = isAct ? "#58a6ff" : "#3b4657";
    ctx.lineWidth = isAct ? 2.4 : 1.4;
    ctx.beginPath(); ctx.moveTo(s.x1, s.y1); ctx.lineTo(s.x2, s.y2); ctx.stroke();
  });

  // Sweep line
  ctx.strokeStyle = "#f97316"; ctx.lineWidth = 2; ctx.setLineDash([6, 4]);
  ctx.beginPath(); ctx.moveTo(sx, 0); ctx.lineTo(sx, cv.height); ctx.stroke(); ctx.setLineDash([]);

  // Intersections discovered up to sx
  const found = ixPts.filter(p => p.x <= sx);
  found.forEach(p => {
    ctx.fillStyle = "#22c55e";
    ctx.beginPath(); ctx.arc(p.x, p.y, 4.5, 0, Math.PI * 2); ctx.fill();
  });
  info.textContent = `Active in sweep status: ${active.length} | Discovered intersections: ${found.length} / ${ixPts.length}`;
}

sX.addEventListener("input", render);
document.getElementById("btnRand").addEventListener("click", randomize);
document.getElementById("btnAnim").addEventListener("click", () => {
  if (animId) { cancelAnimationFrame(animId); animId = null; return; }
  sX.value = "0";
  const step = () => {
    const v = parseFloat(sX.value) + 4;
    if (v > cv.width) { animId = null; return; }
    sX.value = String(v);
    render();
    animId = requestAnimationFrame(step);
  };
  animId = requestAnimationFrame(step);
});
randomize();

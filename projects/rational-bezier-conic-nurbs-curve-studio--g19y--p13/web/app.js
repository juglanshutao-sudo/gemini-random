const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const slider = document.getElementById("w1"), wval = document.getElementById("wval");
const P0 = [100, 340], P1 = [440, 340], P2 = [440, 60];
function evalRat(t, w1) {
  const b0 = (1 - t) * (1 - t), b1 = 2 * t * (1 - t) * w1, b2 = t * t;
  const denom = b0 + b1 + b2;
  return [(b0 * P0[0] + b1 * P1[0] + b2 * P2[0]) / denom, (b0 * P0[1] + b1 * P1[1] + b2 * P2[1]) / denom];
}
function draw() {
  const w1 = parseFloat(slider.value);
  const kind = Math.abs(w1 - 1) < 0.02 ? "Parabola" : (w1 < 1 ? "Ellipse / Circle" : "Hyperbola");
  wval.textContent = `${w1.toFixed(2)} (${kind})`;
  ctx.fillStyle = "#060a14"; ctx.fillRect(0, 0, cv.width, cv.height);
  ctx.strokeStyle = "#475569"; ctx.setLineDash([5, 5]); ctx.beginPath();
  ctx.moveTo(...P0); ctx.lineTo(...P1); ctx.lineTo(...P2); ctx.stroke(); ctx.setLineDash([]);
  ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 3; ctx.beginPath();
  for (let i = 0; i <= 100; i++) {
    const pt = evalRat(i / 100, w1);
    if (i === 0) ctx.moveTo(...pt); else ctx.lineTo(...pt);
  }
  ctx.stroke();
  [P0, P1, P2].forEach((p) => { ctx.fillStyle = "#f472b6"; ctx.beginPath(); ctx.arc(p[0], p[1], 6, 0, Math.PI * 2); ctx.fill(); });
}
slider.oninput = draw;
draw();

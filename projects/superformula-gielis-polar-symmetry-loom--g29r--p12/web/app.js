const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const els = ["m", "n1", "n2", "n3"].map(id => document.getElementById(id));
const lbl = document.getElementById("lbl");
function draw() {
  const [m, n1, n2, n3] = els.map(e => parseFloat(e.value));
  lbl.textContent = `m=${m} n1=${n1} n2=${n2} n3=${n3}`;
  ctx.clearRect(0, 0, cv.width, cv.height);
  const pts = [];
  let maxR = 1e-6;
  for (let i = 0; i <= 512; i++) {
    const phi = (i / 512) * Math.PI * 2;
    const s = Math.pow(Math.abs(Math.cos(m * phi / 4)), n2) + Math.pow(Math.abs(Math.sin(m * phi / 4)), n3);
    const r = s > 1e-12 ? Math.pow(s, -1 / n1) : 0;
    if (r > maxR) maxR = r;
    pts.push([r * Math.cos(phi), r * Math.sin(phi)]);
  }
  const sc = (cv.width * 0.42) / maxR;
  ctx.save(); ctx.translate(cv.width / 2, cv.height / 2);
  ctx.fillStyle = "rgba(56,189,248,0.2)"; ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2.4;
  ctx.beginPath();
  pts.forEach(([x, y], i) => i ? ctx.lineTo(x * sc, y * sc) : ctx.moveTo(x * sc, y * sc));
  ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.restore();
}
els.forEach(e => { e.oninput = draw; });
draw();

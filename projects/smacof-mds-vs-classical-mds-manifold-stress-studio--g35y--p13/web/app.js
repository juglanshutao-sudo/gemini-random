const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const dsEl = document.getElementById("ds"), infoEl = document.getElementById("info");
let D = [], Z = [], n = 36, iters = 0;
function buildData(kind) {
  const X = [];
  for (let i = 0; i < n; i++) {
    if (kind === "swiss") { const t = 4.7 + (i / n) * 9.4; X.push([t*Math.cos(t), ((i*37)%11 - 5)*0.5, t*Math.sin(t)]); }
    else { const c = i % 3, ang = c * 2.094; X.push([4*Math.cos(ang)+Math.sin(i)*0.7, 4*Math.sin(ang)+Math.cos(i*2)*0.7, (c-1)*2]); }
  }
  D = Array.from({length:n}, (_, i) => Array.from({length:n}, (_, j) => Math.hypot(X[i][0]-X[j][0], X[i][1]-X[j][1], X[i][2]-X[j][2])));
  Z = Array.from({length:n}, (_, i) => [Math.cos(i*1.7), Math.sin(i*2.3)]);
  iters = 0;
}
function stress1() {
  let num = 0, den = 0;
  for (let i=0;i<n;i++) for (let j=0;j<n;j++) { const dz = Math.hypot(Z[i][0]-Z[j][0], Z[i][1]-Z[j][1]); num += (D[i][j]-dz)**2; den += D[i][j]**2; }
  return Math.sqrt(num / Math.max(den, 1e-12));
}
function smacofStep() {
  const nxt = Array.from({length:n}, () => [0, 0]);
  for (let i=0;i<n;i++) {
    let diag = 0;
    for (let j=0;j<n;j++) if (i !== j) {
      const dz = Math.hypot(Z[i][0]-Z[j][0], Z[i][1]-Z[j][1]);
      const bij = dz > 1e-9 ? -D[i][j] / dz : 0;
      diag -= bij; nxt[i][0] += bij * Z[j][0]; nxt[i][1] += bij * Z[j][1];
    }
    nxt[i][0] = (nxt[i][0] + diag * Z[i][0]) / n;
    nxt[i][1] = (nxt[i][1] + diag * Z[i][1]) / n;
  }
  Z = nxt; iters++;
}
function draw() {
  ctx.fillStyle = "#090d12"; ctx.fillRect(0, 0, cv.width, cv.height);
  let maxAbs = 1e-6;
  for (const [x,y] of Z) maxAbs = Math.max(maxAbs, Math.abs(x), Math.abs(y));
  const sc = 240 / maxAbs;
  for (let i=0;i<n;i++) {
    const px = cv.width/2 + Z[i][0]*sc, py = cv.height/2 - Z[i][1]*sc;
    ctx.fillStyle = `hsl(${(i / n) * 280 + 160}, 85%, 60%)`;
    ctx.beginPath(); ctx.arc(px, py, 6, 0, Math.PI*2); ctx.fill();
  }
  infoEl.textContent = `Dataset=${dsEl.value} | Iters=${iters} | Kruskal Stress-1=${stress1().toFixed(4)}`;
}
document.getElementById("step").onclick = () => { for (let k=0;k<25;k++) smacofStep(); draw(); };
document.getElementById("reset").onclick = () => { buildData(dsEl.value); draw(); };
dsEl.onchange = () => { buildData(dsEl.value); draw(); };
buildData("swiss"); for (let k=0;k<20;k++) smacofStep(); draw();

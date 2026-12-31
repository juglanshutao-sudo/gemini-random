const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");
const modeEl = document.getElementById("mode");
const pts = [];
for (let i = 0; i < 60; i++) {
  const t = (Math.PI * i) / 59;
  pts.push([Math.cos(t), Math.sin(t)]);
  pts.push([1 - Math.cos(t), 0.5 - Math.sin(t)]);
}
function runKMeans(data) {
  let c0 = data[0].slice(), c1 = data[data.length - 1].slice();
  let labels = new Array(data.length).fill(0);
  for (let it = 0; it < 20; it++) {
    for (let i = 0; i < data.length; i++) {
      const d0 = (data[i][0] - c0[0]) ** 2 + (data[i][1] - c0[1]) ** 2;
      const d1 = (data[i][0] - c1[0]) ** 2 + (data[i][1] - c1[1]) ** 2;
      labels[i] = d0 <= d1 ? 0 : 1;
    }
    let s0 = [0, 0, 0], s1 = [0, 0, 0];
    data.forEach((p, i) => { const s = labels[i] === 0 ? s0 : s1; s[0] += p[0]; s[1] += p[1]; s[2]++; });
    if (s0[2]) c0 = [s0[0] / s0[2], s0[1] / s0[2]];
    if (s1[2]) c1 = [s1[0] / s1[2], s1[1] / s1[2]];
  }
  return labels;
}
function runSpectralKNN(data, kNN = 6) {
  const n = data.length;
  const adj = Array.from({ length: n }, () => new Set());
  for (let i = 0; i < n; i++) {
    const dists = data.map((p, j) => [j, (p[0] - data[i][0]) ** 2 + (p[1] - data[i][1]) ** 2]).sort((a, b) => a[1] - b[1]);
    for (let t = 1; t <= kNN; t++) { adj[i].add(dists[t][0]); adj[dists[t][0]].add(i); }
  }
  const labels = new Array(n).fill(-1);
  let cid = 0;
  for (let i = 0; i < n; i++) {
    if (labels[i] !== -1) continue;
    const q = [i]; labels[i] = cid;
    while (q.length) {
      const u = q.shift();
      for (const v of adj[u]) { if (labels[v] === -1) { labels[v] = cid; q.push(v); } }
    }
    cid++;
  }
  return labels;
}
function draw() {
  ctx.fillStyle = "#020617"; ctx.fillRect(0, 0, canvas.width, canvas.height);
  const labels = modeEl.value === "spectral" ? runSpectralKNN(pts) : runKMeans(pts);
  pts.forEach(([x, y], i) => {
    const px = 220 + x * 180, py = 300 - y * 180;
    ctx.fillStyle = labels[i] % 2 === 0 ? "#38bdf8" : "#f472b6";
    ctx.beginPath(); ctx.arc(px, py, 5, 0, Math.PI * 2); ctx.fill();
  });
}
modeEl.addEventListener("change", draw);
draw();

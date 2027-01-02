const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const algoEl = document.getElementById("algo"), radEl = document.getElementById("rad");
const pts = [];
for (let i = 0; i < 60; i++) { const a = i * 0.11; pts.push([150 + Math.cos(a) * 65 + (i % 5) * 2, 180 + Math.sin(a) * 65 + (i % 3) * 2]); }
for (let i = 0; i < 60; i++) { const a = i * 0.11; pts.push([330 + Math.cos(a) * 45 + (i % 4) * 2, 180 + Math.sin(a) * 45 + (i % 3) * 2]); }
const palette = ["#38bdf8", "#f59e0b", "#34d399", "#a78bfa", "#f43f5e", "#94a3b8"];

function dist(a, b) { return Math.hypot(a[0] - b[0], a[1] - b[1]); }

function runDBSCAN(eps, minPts = 4) {
  const n = pts.length, labels = Array(n).fill(-2);
  let cid = 0;
  for (let i = 0; i < n; i++) {
    if (labels[i] !== -2) continue;
    const nbrs = [];
    for (let j = 0; j < n; j++) if (dist(pts[i], pts[j]) <= eps) nbrs.push(j);
    if (nbrs.length < minPts) { labels[i] = -1; continue; }
    labels[i] = cid;
    for (let k = 0; k < nbrs.length; k++) {
      const q = nbrs[k];
      if (labels[q] === -1) labels[q] = cid;
      if (labels[q] !== -2) continue;
      labels[q] = cid;
      const qn = [];
      for (let j = 0; j < n; j++) if (dist(pts[q], pts[j]) <= eps) qn.push(j);
      if (qn.length >= minPts) nbrs.push(...qn);
    }
    cid++;
  }
  return labels;
}

function runOPTICS(eps, minPts = 4) {
  const n = pts.length, proc = Array(n).fill(false), reach = Array(n).fill(Infinity), labels = Array(n).fill(-1);
  let cid = 0;
  for (let i = 0; i < n; i++) {
    if (proc[i]) continue;
    const seeds = [i];
    let inCluster = false;
    while (seeds.length) {
      seeds.sort((a, b) => reach[a] - reach[b]);
      const p = seeds.shift();
      if (proc[p]) continue;
      proc[p] = true;
      const ds = pts.map(q => dist(pts[p], q)).filter(d => d <= eps).sort((a, b) => a - b);
      const cd = ds.length >= minPts ? ds[minPts - 1] : Infinity;
      if (reach[p] <= eps * 0.7 || cd < Infinity) { labels[p] = cid; inCluster = true; }
      if (cd < Infinity) {
        for (let q = 0; q < n; q++) {
          if (!proc[q]) {
            const d = dist(pts[p], pts[q]);
            if (d <= eps) {
              const nr = Math.max(cd, d);
              if (nr < reach[q]) { reach[q] = nr; if (!seeds.includes(q)) seeds.push(q); }
            }
          }
        }
      }
    }
    if (inCluster) cid++;
  }
  return labels;
}

function runMeanShift(bw) {
  const cur = pts.map(p => [p[0], p[1]]), inv = 1 / (2 * bw * bw);
  for (let it = 0; it < 15; it++) {
    for (let i = 0; i < cur.length; i++) {
      let sx = 0, sy = 0, sw = 0;
      for (let j = 0; j < pts.length; j++) {
        const dx = cur[i][0] - pts[j][0], dy = cur[i][1] - pts[j][1];
        const w = Math.exp(-(dx * dx + dy * dy) * inv);
        sx += w * pts[j][0]; sy += w * pts[j][1]; sw += w;
      }
      cur[i][0] = sx / sw; cur[i][1] = sy / sw;
    }
  }
  const modes = [], labels = [];
  for (const p of cur) {
    let f = -1;
    for (let k = 0; k < modes.length; k++) if (dist(p, modes[k]) < bw * 0.5) { f = k; break; }
    if (f === -1) { modes.push(p); f = modes.length - 1; }
    labels.push(f);
  }
  return labels;
}

function draw() {
  ctx.fillStyle = "#0b1020"; ctx.fillRect(0, 0, cv.width, cv.height);
  const r = +radEl.value;
  const labels = algoEl.value === "dbscan" ? runDBSCAN(r) : (algoEl.value === "optics" ? runOPTICS(r * 1.4) : runMeanShift(r));
  pts.forEach((p, i) => {
    const c = labels[i] < 0 ? "#64748b" : palette[labels[i] % palette.length];
    ctx.fillStyle = c; ctx.beginPath(); ctx.arc(p[0], p[1], 4.5, 0, Math.PI * 2); ctx.fill();
  });
}
algoEl.addEventListener("change", draw); radEl.addEventListener("input", draw); draw();

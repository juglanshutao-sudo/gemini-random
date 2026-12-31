const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const algoSel = document.getElementById("algo");
const infoEl = document.getElementById("info");
const colors = ["#38bdf8", "#f472b6", "#34d399", "#fbbf24"];
let pts = [];

function genPoints() {
  pts = [];
  const centers = [[160, 140], [430, 130], [300, 310]];
  for (const [cx, cy] of centers) {
    for (let i = 0; i < 32; i++) {
      pts.push([cx + (Math.random() - 0.5) * 110, cy + (Math.random() - 0.5) * 110]);
    }
  }
}

function dist(a, b) { return Math.hypot(a[0] - b[0], a[1] - b[1]); }

function runPAM(data, k) {
  let meds = [0, Math.floor(data.length / 3), Math.floor((2 * data.length) / 3)];
  let labels = new Array(data.length).fill(0);
  for (let it = 0; it < 20; it++) {
    for (let i = 0; i < data.length; i++) {
      let best = 0, bd = Infinity;
      for (let c = 0; c < k; c++) { const d = dist(data[i], data[meds[c]]); if (d < bd) { bd = d; best = c; } }
      labels[i] = best;
    }
    let changed = false;
    for (let c = 0; c < k; c++) {
      const members = [];
      for (let i = 0; i < data.length; i++) if (labels[i] === c) members.push(i);
      if (!members.length) continue;
      let bestM = meds[c], bestS = Infinity;
      for (const cand of members) {
        let s = 0;
        for (const o of members) s += dist(data[cand], data[o]);
        if (s < bestS) { bestS = s; bestM = cand; }
      }
      if (bestM !== meds[c]) { meds[c] = bestM; changed = true; }
    }
    if (!changed) break;
  }
  return { labels, centers: meds.map((i) => data[i]) };
}

function runFCM(data, k) {
  const n = data.length;
  let U = Array.from({ length: n }, () => {
    const r = Array.from({ length: k }, () => Math.random() + 0.1);
    const s = r.reduce((a, b) => a + b, 0);
    return r.map((v) => v / s);
  });
  let centers = Array.from({ length: k }, () => [0, 0]);
  for (let it = 0; it < 30; it++) {
    for (let c = 0; c < k; c++) {
      let sx = 0, sy = 0, sw = 0;
      for (let i = 0; i < n; i++) { const w = U[i][c] * U[i][c]; sx += w * data[i][0]; sy += w * data[i][1]; sw += w; }
      centers[c] = [sx / (sw || 1), sy / (sw || 1)];
    }
    for (let i = 0; i < n; i++) {
      const inv = centers.map((ctr) => 1 / Math.max(1e-6, dist(data[i], ctr) ** 2));
      const s = inv.reduce((a, b) => a + b, 0);
      U[i] = inv.map((v) => v / s);
    }
  }
  const labels = U.map((row) => row.indexOf(Math.max(...row)));
  return { labels, centers };
}

function render() {
  ctx.fillStyle = "#020617";
  ctx.fillRect(0, 0, cv.width, cv.height);
  const algo = algoSel.value;
  let res;
  if (algo === "pam") res = runPAM(pts, 3);
  else if (algo === "clara") {
    const sub = pts.slice(0, 36);
    const subRes = runPAM(sub, 3);
    const labels = pts.map((p) => {
      let b = 0, bd = Infinity;
      subRes.centers.forEach((c, idx) => { const d = dist(p, c); if (d < bd) { bd = d; b = idx; } });
      return b;
    });
    res = { labels, centers: subRes.centers };
  } else res = runFCM(pts, 3);

  pts.forEach((p, i) => {
    ctx.fillStyle = colors[res.labels[i] % colors.length];
    ctx.beginPath(); ctx.arc(p[0], p[1], 4.5, 0, Math.PI * 2); ctx.fill();
  });
  res.centers.forEach((c, idx) => {
    ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 2.5;
    ctx.fillStyle = colors[idx % colors.length];
    ctx.beginPath(); ctx.arc(c[0], c[1], 9, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  });
  infoEl.textContent = `Algorithm: ${algo.toUpperCase()} · ${pts.length} points · 3 clusters`;
}

document.getElementById("run").addEventListener("click", render);
document.getElementById("regen").addEventListener("click", () => { genPoints(); render(); });
algoSel.addEventListener("change", render);
genPoints();
render();

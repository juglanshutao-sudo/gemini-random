(() => {
  const cv = document.getElementById("cv");
  const ctx = cv.getContext("2d");
  const algoEl = document.getElementById("algo");
  const mEl = document.getElementById("mval");
  const colors = ["#38bdf8", "#f472b6", "#4ade80", "#facc15"];
  const pts = [];

  function genPoints() {
    pts.length = 0;
    const centers = [[160, 150], [420, 160], [290, 340]];
    let s = 42;
    const rand = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
    for (const [cx, cy] of centers) {
      for (let i = 0; i < 32; i++) {
        const a = rand() * 2 * Math.PI;
        const r = Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-6))) * 34;
        pts.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]);
      }
    }
  }

  function dist(a, b) { return Math.hypot(a[0] - b[0], a[1] - b[1]); }

  function runPAM(data, k) {
    const n = data.length;
    const meds = [];
    for (let i = 0; i < k; i++) meds.push(Math.floor((i * n) / k));
    const assign = (ms) => data.map((p) => {
      let bi = 0, bd = 1e9;
      for (let j = 0; j < ms.length; j++) { const d = dist(p, data[ms[j]]); if (d < bd) { bd = d; bi = j; } }
      return [bi, bd];
    });
    for (let it = 0; it < 12; it++) {
      let cur = assign(meds).reduce((a, b) => a + b[1], 0);
      let imp = false;
      for (let j = 0; j < k; j++) {
        for (let c = 0; c < n; c++) {
          if (meds.includes(c)) continue;
          const tr = meds.slice(); tr[j] = c;
          const cost = assign(tr).reduce((a, b) => a + b[1], 0);
          if (cost + 1e-6 < cur) { meds[j] = c; cur = cost; imp = true; }
        }
      }
      if (!imp) break;
    }
    return { centers: meds.map((i) => data[i]), labels: assign(meds).map((x) => x[0]) };
  }

  function runCLARA(data, k, sampleSize = 36, nDraws = 5) {
    // Fisher-Yates random sampling across nDraws, picking lowest full-dataset cost (R5 P0 fix)
    let seed = 1337;
    const rand = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
    let best = null, bestCost = Infinity;
    for (let d = 0; d < nDraws; d++) {
      const idx = Array.from({ length: data.length }, (_, i) => i);
      for (let i = idx.length - 1; i > 0; i--) {
        const j = Math.floor(rand() * (i + 1));
        [idx[i], idx[j]] = [idx[j], idx[i]];
      }
      const sub = idx.slice(0, Math.min(sampleSize, data.length)).map((i) => data[i]);
      const res = runPAM(sub, k);
      let totalCost = 0;
      const labels = data.map((p) => {
        let bi = 0, bd = 1e9;
        res.centers.forEach((c, ci) => { const dd = dist(p, c); if (dd < bd) { bd = dd; bi = ci; } });
        totalCost += bd;
        return bi;
      });
      if (totalCost < bestCost) {
        bestCost = totalCost;
        best = { centers: res.centers, labels };
      }
    }
    return best;
  }

  function runFCM(data, k, m) {
    const n = data.length;
    let U = data.map((_, i) => Array.from({ length: k }, (_, j) => (i % k === j ? 0.7 : 0.3 / (k - 1))));
    let centers = Array.from({ length: k }, (_, j) => data[Math.floor((j * n) / k)].slice());
    const exp = 2 / (m - 1);
    for (let it = 0; it < 25; it++) {
      for (let j = 0; j < k; j++) {
        let sx = 0, sy = 0, sw = 0;
        for (let i = 0; i < n; i++) { const w = Math.pow(U[i][j], m); sx += w * data[i][0]; sy += w * data[i][1]; sw += w; }
        if (sw > 1e-9) centers[j] = [sx / sw, sy / sw];
      }
      let maxDiff = 0;
      const U2 = data.map((p, i) => {
        const logW = centers.map((c) => -exp * Math.log(Math.max(dist(p, c), 1e-6)));
        const mx = Math.max(...logW);
        const ws = logW.map((v) => Math.exp(v - mx));
        const s = ws.reduce((a, b) => a + b, 0);
        return ws.map((w, j) => {
          const v = w / s;
          maxDiff = Math.max(maxDiff, Math.abs(v - U[i][j]));
          return v;
        });
      });
      U = U2;
      if (maxDiff < 1e-4) break;
    }
    return { centers, U };
  }

  function draw() {
    ctx.fillStyle = "#090d16";
    ctx.fillRect(0, 0, cv.width, cv.height);
    const algo = algoEl.value;
    const m = parseFloat(mEl.value);
    if (algo === "fcm") {
      const { centers, U } = runFCM(pts, 3, m);
      pts.forEach((p, i) => {
        const bi = U[i].indexOf(Math.max(...U[i]));
        ctx.globalAlpha = 0.35 + 0.65 * U[i][bi];
        ctx.fillStyle = colors[bi];
        ctx.beginPath(); ctx.arc(p[0], p[1], 4.5, 0, 2 * Math.PI); ctx.fill();
      });
      ctx.globalAlpha = 1.0;
      centers.forEach((c) => { ctx.strokeStyle = "#fff"; ctx.lineWidth = 2.5; ctx.strokeRect(c[0] - 6, c[1] - 6, 12, 12); });
    } else {
      const res = algo === "pam" ? runPAM(pts, 3) : runCLARA(pts, 3);
      pts.forEach((p, i) => {
        ctx.fillStyle = colors[res.labels[i]];
        ctx.beginPath(); ctx.arc(p[0], p[1], 4.5, 0, 2 * Math.PI); ctx.fill();
      });
      res.centers.forEach((c) => { ctx.strokeStyle = "#fff"; ctx.lineWidth = 2.5; ctx.strokeRect(c[0] - 6, c[1] - 6, 12, 12); });
    }
  }

  genPoints();
  algoEl.addEventListener("change", draw);
  mEl.addEventListener("input", draw);
  draw();
})();

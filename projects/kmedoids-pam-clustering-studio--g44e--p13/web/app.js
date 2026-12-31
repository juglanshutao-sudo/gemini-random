(() => {
  const cv = document.getElementById("cv");
  const ctx = cv.getContext("2d");
  const rk = document.getElementById("rk");
  const vk = document.getElementById("vk");
  const metricEl = document.getElementById("metric");
  const stats = document.getElementById("stats");
  const COLORS = ["#38bdf8", "#fbbf24", "#34d399", "#f472b6", "#a78bfa"];
  let pts = [];

  function dist(a, b, m) {
    if (m === "l1") return Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]);
    if (m === "cosine") {
      const na = Math.hypot(a[0], a[1]), nb = Math.hypot(b[0], b[1]);
      if (na === 0 || nb === 0) return 1;
      return 1 - Math.max(-1, Math.min(1, (a[0] * b[0] + a[1] * b[1]) / (na * nb)));
    }
    return Math.hypot(a[0] - b[0], a[1] - b[1]);
  }
  function drawStar(cx, cy, r) {
    ctx.beginPath();
    for (let i = 0; i < 10; i++) {
      const rad = i % 2 === 0 ? r : r * 0.45;
      const ang = (Math.PI / 5) * i - Math.PI / 2;
      if (i === 0) ctx.moveTo(cx + Math.cos(ang) * rad, cy + Math.sin(ang) * rad);
      else ctx.lineTo(cx + Math.cos(ang) * rad, cy + Math.sin(ang) * rad);
    }
    ctx.closePath();
  }

  function genBlobs() {
    pts = [];
    const centers = [[170, 160], [460, 170], [320, 380]];
    centers.forEach(([cx, cy]) => {
      for (let i = 0; i < 14; i++) {
        pts.push([cx + (Math.random() - 0.5) * 110, cy + (Math.random() - 0.5) * 110]);
      }
    });
    runAndDraw();
  }

  function pam(points, k, metric) {
    const n = points.length;
    const d = Array.from({ length: n }, (_, i) => Array.from({ length: n }, (_, j) => dist(points[i], points[j], metric)));
    let first = 0, bestSum = Infinity;
    for (let i = 0; i < n; i++) {
      const s = d[i].reduce((a, b) => a + b, 0);
      if (s < bestSum) { bestSum = s; first = i; }
    }
    let meds = [first];
    while (meds.length < k) {
      let bestC = -1, bestG = -1;
      for (let c = 0; c < n; c++) {
        if (meds.includes(c)) continue;
        let g = 0;
        for (let j = 0; j < n; j++) {
          const dj = Math.min(...meds.map((m) => d[j][m]));
          if (dj > d[j][c]) g += dj - d[j][c];
        }
        if (g > bestG) { bestG = g; bestC = c; }
      }
      meds.push(bestC);
    }
    const evalMeds = (ms) => {
      let cost = 0;
      const labels = [];
      for (let i = 0; i < n; i++) {
        let best = 0, bd = d[i][ms[0]];
        for (let m = 1; m < ms.length; m++) if (d[i][ms[m]] < bd) { bd = d[i][ms[m]]; best = m; }
        labels.push(best);
        cost += bd;
      }
      return { labels, cost };
    };
    let cur = evalMeds(meds);
    for (let it = 0; it < 20; it++) {
      let improved = false;
      for (let mi = 0; mi < k; mi++) {
        for (let c = 0; c < n; c++) {
          if (meds.includes(c)) continue;
          const trial = meds.slice(); trial[mi] = c;
          const ev = evalMeds(trial);
          if (ev.cost + 1e-9 < cur.cost) { meds = trial; cur = ev; improved = true; }
        }
      }
      if (!improved) break;
    }
    return { meds, labels: cur.labels, cost: cur.cost };
  }

  function runAndDraw() {
    const k = Number(rk.value), metric = metricEl.value;
    vk.textContent = String(k);
    ctx.clearRect(0, 0, cv.width, cv.height);
    if (pts.length < k) return;
    const res = pam(pts, k, metric);
    pts.forEach(([x, y], i) => {
      ctx.fillStyle = COLORS[res.labels[i] % COLORS.length];
      ctx.beginPath(); ctx.arc(x, y, 5, 0, Math.PI * 2); ctx.fill();
    });
    // Draw K-Means centroids (white crosses) for each cluster
    for (let c = 0; c < k; c++) {
      const members = pts.filter((_, i) => res.labels[i] === c);
      if (members.length) {
        const mx = members.reduce((s, p) => s + p[0], 0) / members.length;
        const my = members.reduce((s, p) => s + p[1], 0) / members.length;
        ctx.strokeStyle = "#e2e8f0";
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.moveTo(mx - 7, my - 7); ctx.lineTo(mx + 7, my + 7);
        ctx.moveTo(mx + 7, my - 7); ctx.lineTo(mx - 7, my + 7);
        ctx.stroke();
      }
    }
    // Draw PAM medoids as stars
    res.meds.forEach((mi, idx) => {
      const [x, y] = pts[mi];
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 2;
      ctx.fillStyle = COLORS[idx % COLORS.length];
      drawStar(x, y, 11); ctx.fill(); ctx.stroke();
    });
    stats.innerHTML =
      `Points: ${pts.length}<br>` +
      `Metric: ${metric.toUpperCase()}<br>` +
      `PAM Total Cost: ${res.cost.toFixed(1)}<br>` +
      `Medoid Indices: [${res.meds.join(", ")}]`;
  }

  cv.addEventListener("click", (ev) => {
    const rect = cv.getBoundingClientRect();
    const x = (ev.clientX - rect.left) * (cv.width / rect.width);
    const y = (ev.clientY - rect.top) * (cv.height / rect.height);
    pts.push([x, y]);
    runAndDraw();
  });
  rk.addEventListener("input", runAndDraw);
  metricEl.addEventListener("change", runAndDraw);
  document.getElementById("regenBtn").addEventListener("click", genBlobs);
  genBlobs();
})();

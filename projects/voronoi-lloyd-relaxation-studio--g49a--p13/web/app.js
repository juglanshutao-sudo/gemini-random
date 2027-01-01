const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const metricEl = document.getElementById("metric"), statusEl = document.getElementById("status");
let sites = [], colors = [], stepCount = 0, lastDpr = 0;

function syncHiDPI() {
  const dpr = window.devicePixelRatio || 1;
  if (dpr !== lastDpr) {
    lastDpr = dpr;
    cv.width = Math.round(480 * dpr); cv.height = Math.round(480 * dpr);
    cv.style.width = "480px"; cv.style.height = "480px";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
}

function initSites() {
  sites = Array.from({length: 14}, () => [Math.random(), Math.random()]);
  colors = sites.map((_, i) => `hsl(${(i * 137.5) % 360}, 62%, 38%)`);
  stepCount = 0; draw();
}

function draw() {
  syncHiDPI();
  const G = 120, cell = 480 / G, m = metricEl.value;
  for (let y = 0; y < G; y++) for (let x = 0; x < G; x++) {
    const px = (x + 0.5) / G, py = (y + 0.5) / G;
    let bi = 0, bd = 1e9;
    for (let i = 0; i < sites.length; i++) {
      const dx = px - sites[i][0], dy = py - sites[i][1];
      const d = m === "euclidean" ? dx * dx + dy * dy : Math.abs(dx) + Math.abs(dy);
      if (d < bd) { bd = d; bi = i; }
    }
    ctx.fillStyle = colors[bi];
    ctx.fillRect(x * cell, y * cell, cell + 0.5, cell + 0.5);
  }
  ctx.fillStyle = "#ffffff";
  sites.forEach(([sx, sy]) => {
    ctx.beginPath(); ctx.arc(sx * 480, sy * 480, 4, 0, Math.PI * 2); ctx.fill();
  });
  statusEl.textContent = `Sites: ${sites.length} | Lloyd steps: ${stepCount} | Metric: ${m}`;
}

function relaxOnce() {
  const G = 80, m = metricEl.value;
  const xs = Array.from({length: sites.length}, () => []);
  const ys = Array.from({length: sites.length}, () => []);
  for (let y = 0; y < G; y++) for (let x = 0; x < G; x++) {
    const px = (x + 0.5) / G, py = (y + 0.5) / G;
    let bi = 0, bd = 1e9;
    for (let i = 0; i < sites.length; i++) {
      const dx = px - sites[i][0], dy = py - sites[i][1];
      const d = m === "euclidean" ? dx * dx + dy * dy : Math.abs(dx) + Math.abs(dy);
      if (d < bd) { bd = d; bi = i; }
    }
    xs[bi].push(px); ys[bi].push(py);
  }
  const med = arr => { const a = arr.slice().sort((u, v) => u - v); return a[a.length >> 1]; };
  sites = sites.map((s, i) => {
    if (!xs[i].length) return s;
    if (m === "manhattan") return [med(xs[i]), med(ys[i])];
    return [xs[i].reduce((a, b) => a + b, 0) / xs[i].length, ys[i].reduce((a, b) => a + b, 0) / ys[i].length];
  });
  stepCount++; draw();
}

cv.addEventListener("click", (e) => {
  const rect = cv.getBoundingClientRect();
  sites.push([(e.clientX - rect.left) / rect.width, (e.clientY - rect.top) / rect.height]);
  colors.push(`hsl(${(sites.length * 137.5) % 360}, 62%, 38%)`);
  draw();
});
document.getElementById("step").addEventListener("click", relaxOnce);
document.getElementById("reset").addEventListener("click", initSites);
metricEl.addEventListener("change", draw);
window.addEventListener("resize", draw);
initSites();

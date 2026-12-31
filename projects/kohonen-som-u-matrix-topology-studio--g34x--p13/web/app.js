(function () {
  const canvas = document.getElementById("canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  const gridEl = document.getElementById("gridSize");
  const lrEl = document.getElementById("lr");
  const viewEl = document.getElementById("viewMode");
  const metricsEl = document.getElementById("metrics");

  const PALETTE = [
    [0.95, 0.22, 0.25], [0.15, 0.78, 0.42], [0.20, 0.48, 0.96],
    [0.96, 0.80, 0.18], [0.76, 0.25, 0.90], [0.12, 0.84, 0.86],
  ];
  let N = 14, weights = [], epoch = 0;

  function init() {
    N = parseInt(gridEl.value, 10);
    document.getElementById("valGrid").textContent = `${N}x${N}`;
    weights = Array.from({ length: N }, () =>
      Array.from({ length: N }, () => [Math.random(), Math.random(), Math.random()])
    );
    epoch = 0;
    draw();
  }

  function stepEpoch(totalEpochs) {
    const lr0 = parseFloat(lrEl.value);
    const t = Math.min(1, epoch / Math.max(1, totalEpochs));
    const lr = lr0 * Math.exp(-2.2 * t);
    const sigma = Math.max(0.6, (N / 2) * Math.exp(-2.2 * t));
    for (const sample of PALETTE) {
      let br = 0, bc = 0, best = Infinity;
      for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
        const w = weights[r][c];
        const d = (w[0]-sample[0])**2 + (w[1]-sample[1])**2 + (w[2]-sample[2])**2;
        if (d < best) { best = d; br = r; bc = c; }
      }
      for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
        const d2 = (r - br)**2 + (c - bc)**2;
        const h = Math.exp(-d2 / (2 * sigma * sigma));
        for (let k = 0; k < 3; k++) weights[r][c][k] += lr * h * (sample[k] - weights[r][c][k]);
      }
    }
    epoch++;
  }

  function uMatrix() {
    const u = Array.from({ length: N }, () => new Array(N).fill(0));
    let maxU = 1e-6;
    for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
      let s = 0, cnt = 0;
      for (const [dr, dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
        const nr = r + dr, nc = c + dc;
        if (nr >= 0 && nr < N && nc >= 0 && nc < N) {
          const a = weights[r][c], b = weights[nr][nc];
          s += Math.hypot(a[0]-b[0], a[1]-b[1], a[2]-b[2]);
          cnt++;
        }
      }
      u[r][c] = s / cnt;
      if (u[r][c] > maxU) maxU = u[r][c];
    }
    return { u, maxU };
  }

  function draw() {
    const cell = canvas.width / N;
    const mode = viewEl.value;
    const { u, maxU } = uMatrix();
    for (let r = 0; r < N; r++) {
      for (let c = 0; c < N; c++) {
        if (mode === "rgb") {
          const [R, G, B] = weights[r][c].map(v => Math.round(Math.max(0, Math.min(1, v)) * 255));
          ctx.fillStyle = `rgb(${R},${G},${B})`;
        } else {
          const v = Math.round((u[r][c] / maxU) * 255);
          ctx.fillStyle = `rgb(${v}, ${Math.round(v * 0.55)}, ${255 - v})`;
        }
        ctx.fillRect(c * cell, r * cell, cell + 0.5, cell + 0.5);
      }
    }
    // Quantization error
    let qe = 0;
    for (const s of PALETTE) {
      let best = Infinity;
      for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
        const w = weights[r][c];
        best = Math.min(best, Math.hypot(w[0]-s[0], w[1]-s[1], w[2]-s[2]));
      }
      qe += best;
    }
    metricsEl.textContent = `Epoch: ${epoch} | Grid: ${N}x${N} | Mean QE: ${(qe / PALETTE.length).toFixed(4)}`;
  }

  document.getElementById("trainBtn").onclick = () => {
    for (let i = 0; i < 40; i++) stepEpoch(Math.max(epoch + 40, 120));
    draw();
  };
  document.getElementById("resetBtn").onclick = init;
  gridEl.oninput = init;
  lrEl.oninput = () => { document.getElementById("valLr").textContent = parseFloat(lrEl.value).toFixed(2); };
  viewEl.onchange = draw;
  init();
})();

// Abelian Sandpile Avalanche Studio — Nordic Indigo Ceramic Glaze Lattice
const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
const ctx = cv ? cv.getContext("2d") : null;
const sizeEl = typeof document !== "undefined" ? document.getElementById("size") : null;
const stat = typeof document !== "undefined" ? document.getElementById("stat") : null;

let N = sizeEl ? Number(sizeEl.value) : 44;
let grid = new Int32Array(N * N);
let topples = 0, waves = 0;
const PAL = ["#f8fafc", "#93c5fd", "#2563eb", "#1e3a8a"];

function relax() {
  let changed = true, guard = 0;
  while (changed && guard++ < 8000) {
    changed = false;
    const next = new Int32Array(grid);
    for (let r = 0; r < N; r++) {
      const row = r * N;
      for (let c = 0; c < N; c++) {
        const idx = row + c, v = grid[idx];
        if (v >= 4) {
          const t = (v / 4) | 0;
          next[idx] -= 4 * t; topples += t; changed = true;
          if (r > 0) next[idx - N] += t;
          if (r + 1 < N) next[idx + N] += t;
          if (c > 0) next[idx - 1] += t;
          if (c + 1 < N) next[idx + 1] += t;
        }
      }
    }
    if (changed) waves += 1;
    grid = next;
  }
}

function draw() {
  if (!ctx) return;
  const W = 460, cell = W / N;
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    ctx.fillStyle = PAL[Math.min(3, Math.max(0, grid[r * N + c]))];
    ctx.fillRect(c * cell, r * cell, Math.ceil(cell), Math.ceil(cell));
  }
  if (stat) stat.textContent = `Topples: ${topples.toLocaleString()} · Waves: ${waves.toLocaleString()}`;
}

if (cv) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = 460 * dpr; cv.height = 460 * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  sizeEl.addEventListener("change", () => { N = Number(sizeEl.value); grid = new Int32Array(N * N); topples = 0; waves = 0; grid[(N >> 1) * N + (N >> 1)] = 1000; relax(); draw(); });
  document.getElementById("drop1k").addEventListener("click", () => { grid[(N >> 1) * N + (N >> 1)] += 1000; relax(); draw(); });
  document.getElementById("btnScatter").addEventListener("click", () => {
    for (let k = 0; k < 200; k++) grid[Math.floor(Math.random() * N * N)] += 1;
    relax(); draw();
  });
  document.getElementById("clear").addEventListener("click", () => { grid.fill(0); topples = 0; waves = 0; draw(); });
  cv.addEventListener("click", e => {
    const rect = cv.getBoundingClientRect();
    const c = Math.floor(((e.clientX - rect.left) / rect.width) * N);
    const r = Math.floor(((e.clientY - rect.top) / rect.height) * N);
    if (r >= 0 && r < N && c >= 0 && c < N) { grid[r * N + c] += 16; relax(); draw(); }
  });

  grid[(N >> 1) * N + (N >> 1)] = 1000;
  relax();
  draw();
}

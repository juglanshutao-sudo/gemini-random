const cv = document.getElementById("cv"), ctx = cv.getContext("2d"), stat = document.getElementById("stat");
const sizeEl = document.getElementById("size");
let N = +sizeEl.value, grid = new Int32Array(N * N), topples = 0, waves = 0;
const PAL = ["#0b1120", "#1d4ed8", "#10b981", "#f59e0b"];
function relax() {
  let changed = true;
  while (changed) {
    changed = false;
    const next = new Int32Array(grid);
    for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
      const idx = r * N + c, v = grid[idx];
      if (v >= 4) {
        const t = (v / 4) | 0;
        next[idx] -= 4 * t; topples += t; changed = true;
        if (r > 0) next[idx - N] += t;
        if (r + 1 < N) next[idx + N] += t;
        if (c > 0) next[idx - 1] += t;
        if (c + 1 < N) next[idx + 1] += t;
      }
    }
    if (changed) waves += 1;
    grid = next;
  }
}
function draw() {
  const dpr = window.devicePixelRatio || 1, W = 440;
  if (cv.width !== W * dpr) { cv.width = W * dpr; cv.height = W * dpr; cv.style.width = W + "px"; cv.style.height = W + "px"; }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const cell = W / N;
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    ctx.fillStyle = PAL[Math.min(3, grid[r * N + c])];
    ctx.fillRect(c * cell, r * cell, cell, cell);
  }
  stat.textContent = `Topples: ${topples} | Waves: ${waves}`;
}
sizeEl.onchange = () => { N = +sizeEl.value; grid = new Int32Array(N * N); topples = 0; waves = 0; draw(); };
document.getElementById("drop1k").onclick = () => { grid[((N >> 1) * N) + (N >> 1)] += 1000; relax(); draw(); };
document.getElementById("clear").onclick = () => { grid.fill(0); topples = 0; waves = 0; draw(); };
cv.onclick = (ev) => {
  const rect = cv.getBoundingClientRect();
  const c = Math.floor(((ev.clientX - rect.left) / rect.width) * N);
  const r = Math.floor(((ev.clientY - rect.top) / rect.height) * N);
  if (r >= 0 && r < N && c >= 0 && c < N) { grid[r * N + c] += 100; relax(); draw(); }
};
draw();

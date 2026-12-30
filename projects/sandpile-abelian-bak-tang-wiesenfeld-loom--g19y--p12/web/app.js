const N = 64, cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const grid = new Int32Array(N * N);
const palette = ["#0f172a", "#38bdf8", "#f59e0b", "#ef4444"];
function stepTopple() {
  let changed = false;
  const next = new Int32Array(grid);
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    const i = r * N + c;
    if (grid[i] >= 4) {
      const q = (grid[i] / 4) | 0;
      next[i] -= 4 * q;
      if (r > 0) next[i - N] += q;
      if (r + 1 < N) next[i + N] += q;
      if (c > 0) next[i - 1] += q;
      if (c + 1 < N) next[i + 1] += q;
      changed = true;
    }
  }
  grid.set(next);
  return changed;
}
function render() {
  for (let k = 0; k < 25; k++) if (!stepTopple()) break;
  const cell = cv.width / N;
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    ctx.fillStyle = palette[Math.min(3, grid[r * N + c])];
    ctx.fillRect(c * cell, r * cell, cell, cell);
  }
  requestAnimationFrame(render);
}
document.getElementById("drop").onclick = () => { grid[(N >> 1) * N + (N >> 1)] += 4096; };
grid[(N >> 1) * N + (N >> 1)] = 4096;
render();

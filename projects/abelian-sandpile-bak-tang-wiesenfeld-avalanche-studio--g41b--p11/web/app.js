const cv = document.getElementById("cv"), ctx = cv.getContext("2d"), statEl = document.getElementById("stat");
const N = 44, cell = cv.width / N;
const colors = ["#0f172a", "#38bdf8", "#f59e0b", "#f43f5e"];
let grid = Array.from({ length: N }, () => Array(N).fill(0));
function relax() {
  let topples = 0, changed = true;
  while (changed) {
    changed = false;
    const nxt = grid.map(r => r.slice());
    for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
      if (grid[r][c] >= 4) {
        const q = Math.floor(grid[r][c] / 4);
        topples += q; nxt[r][c] -= 4 * q; changed = true;
        if (r > 0) nxt[r - 1][c] += q; if (r + 1 < N) nxt[r + 1][c] += q;
        if (c > 0) nxt[r][c - 1] += q; if (c + 1 < N) nxt[r][c + 1] += q;
      }
    }
    grid = nxt;
  }
  return topples;
}
function draw(t = 0) {
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    ctx.fillStyle = colors[Math.min(3, grid[r][c])];
    ctx.fillRect(c * cell, r * cell, cell, cell);
  }
  statEl.textContent = `Last avalanche topples: ${t}`;
}
document.getElementById("drop1k").addEventListener("click", () => { grid[N >> 1][N >> 1] += 1000; draw(relax()); });
document.getElementById("clear").addEventListener("click", () => { grid = Array.from({ length: N }, () => Array(N).fill(0)); draw(0); });
draw(0);

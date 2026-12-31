const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const statusEl = document.getElementById("status");
const regions = [
  [0, 0, 0, 1, 1],
  [0, 2, 0, 1, 1],
  [2, 2, 2, 3, 1],
  [2, 4, 3, 3, 3],
  [4, 4, 4, 4, 3],
];
const colors = ["#1e3a5f", "#3b2f4a", "#1f4e3d", "#5a3d1e", "#4a2535"];
const n = regions.length;
const grid = Array.from({ length: n }, () => Array(n).fill(0));

function draw() {
  const cell = cv.width / n;
  for (let r = 0; r < n; r++) {
    for (let c = 0; c < n; c++) {
      ctx.fillStyle = colors[regions[r][c] % colors.length];
      ctx.fillRect(c * cell, r * cell, cell, cell);
      ctx.strokeStyle = "#4b5563";
      ctx.lineWidth = 1;
      ctx.strokeRect(c * cell, r * cell, cell, cell);
      if (grid[r][c] === 1) {
        ctx.fillStyle = "#fbbf24";
        ctx.font = `${Math.floor(cell * 0.55)}px system-ui`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText("★", (c + 0.5) * cell, (r + 0.5) * cell);
      }
    }
  }
}

cv.addEventListener("click", (e) => {
  const rect = cv.getBoundingClientRect();
  const x = (e.clientX - rect.left) * (cv.width / rect.width);
  const y = (e.clientY - rect.top) * (cv.height / rect.height);
  const c = Math.floor(x / (cv.width / n));
  const r = Math.floor(y / (cv.height / n));
  if (r < 0 || r >= n || c < 0 || c >= n) return;
  grid[r][c] = grid[r][c] ? 0 : 1;
  draw();
});

document.getElementById("check").addEventListener("click", () => {
  const regCnt = new Map();
  let ok = true;
  for (let r = 0; r < n; r++) {
    let rc = 0, cc = 0;
    for (let c = 0; c < n; c++) {
      rc += grid[r][c];
      cc += grid[c][r];
      regCnt.set(regions[r][c], (regCnt.get(regions[r][c]) || 0) + grid[r][c]);
      if (grid[r][c]) {
        for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
          if (!dr && !dc) continue;
          const nr = r + dr, nc = c + dc;
          if (nr >= 0 && nr < n && nc >= 0 && nc < n && grid[nr][nc]) ok = false;
        }
      }
    }
    if (rc !== 1 || cc !== 1) ok = false;
  }
  for (const v of regCnt.values()) if (v !== 1) ok = false;
  statusEl.textContent = ok ? "Solved! Valid Star Battle configuration." : "Not yet valid — check rows, cols, regions & adjacency.";
});

document.getElementById("clear").addEventListener("click", () => {
  for (let r = 0; r < n; r++) grid[r].fill(0);
  statusEl.textContent = "Cleared.";
  draw();
});
draw();

const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const statusEl = document.getElementById("status");
const clues = [[0,1,-1,1],[-1,-1,0,-1],[0,-1,-1,1],[0,0,-1,1]];
const grid = clues.map(r => r.slice());
const N = 4, S = cv.width / N;

function isConnected(color) {
  const cells = [];
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) if (grid[r][c] === color) cells.push([r, c]);
  if (cells.length === 0) return false;
  const seen = new Set([cells[0][0] + "," + cells[0][1]]);
  const q = [cells[0]];
  while (q.length) {
    const [r, c] = q.shift();
    for (const [dr, dc] of [[1,0],[-1,0],[0,1],[0,-1]]) {
      const nr = r + dr, nc = c + dc, key = nr + "," + nc;
      if (nr >= 0 && nr < N && nc >= 0 && nc < N && grid[nr][nc] === color && !seen.has(key)) {
        seen.add(key); q.push([nr, nc]);
      }
    }
  }
  return seen.size === cells.length;
}

function updateStatus() {
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) if (grid[r][c] === -1) {
    statusEl.textContent = "In progress — fill all empty cells.";
    return;
  }
  for (let r = 0; r < N - 1; r++) for (let c = 0; c < N - 1; c++) {
    const v = grid[r][c];
    if (v === grid[r][c+1] && v === grid[r+1][c] && v === grid[r+1][c+1]) {
      statusEl.textContent = "Invalid: 2×2 monochromatic block detected.";
      return;
    }
  }
  statusEl.textContent = (isConnected(0) && isConnected(1))
    ? "Solved! Both White and Black form single connected regions."
    : "Invalid: one or both colors are disconnected.";
}

function draw() {
  ctx.clearRect(0, 0, cv.width, cv.height);
  for (let r = 0; r < N; r++) {
    for (let c = 0; c < N; c++) {
      ctx.strokeStyle = "#4b5563";
      ctx.strokeRect(c * S, r * S, S, S);
      if (grid[r][c] !== -1) {
        ctx.beginPath();
        ctx.arc(c * S + S / 2, r * S + S / 2, S * 0.34, 0, Math.PI * 2);
        ctx.fillStyle = grid[r][c] === 0 ? "#f8fafc" : "#0f172a";
        ctx.fill();
        ctx.strokeStyle = "#94a3b8";
        ctx.lineWidth = clues[r][c] !== -1 ? 3 : 1.5;
        ctx.stroke();
      }
    }
  }
  updateStatus();
}

cv.addEventListener("click", (e) => {
  const rect = cv.getBoundingClientRect();
  const c = Math.floor(((e.clientX - rect.left) / rect.width) * N);
  const r = Math.floor(((e.clientY - rect.top) / rect.height) * N);
  if (r < 0 || r >= N || c < 0 || c >= N) return;
  if (clues[r][c] === -1) {
    grid[r][c] = grid[r][c] === -1 ? 0 : (grid[r][c] === 0 ? 1 : -1);
    draw();
  }
});
draw();

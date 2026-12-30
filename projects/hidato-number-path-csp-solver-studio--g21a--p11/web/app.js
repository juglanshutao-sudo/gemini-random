const DEFAULT_GRID = [[1, 0, 0, 0], [8, 0, 0, 5], [0, 0, 0, 12], [16, 0, 0, 0]];
let grid = DEFAULT_GRID.map(r => r.slice());
let useDiag = true;

function solveJS(board, diag) {
  const R = board.length, C = board[0].length, total = R * C;
  const g = board.map(r => r.slice());
  const clues = new Map();
  for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) if (g[r][c] > 0) clues.set(g[r][c], [r, c]);
  const dirs = diag ? [[-1,0],[1,0],[0,-1],[0,1],[-1,-1],[-1,1],[1,-1],[1,1]] : [[-1,0],[1,0],[0,-1],[0,1]];
  function dfs(r, c, val) {
    if (val === total) return true;
    const nxt = val + 1;
    if (clues.has(nxt)) {
      const [tr, tc] = clues.get(nxt);
      const ok = diag ? Math.max(Math.abs(tr - r), Math.abs(tc - c)) === 1 : Math.abs(tr - r) + Math.abs(tc - c) === 1;
      return ok ? dfs(tr, tc, nxt) : false;
    }
    for (const [dr, dc] of dirs) {
      const nr = r + dr, nc = c + dc;
      if (nr >= 0 && nr < R && nc >= 0 && nc < C && g[nr][nc] === 0) {
        g[nr][nc] = nxt;
        if (dfs(nr, nc, nxt)) return true;
        g[nr][nc] = 0;
      }
    }
    return false;
  }
  const s = clues.get(1) || [0, 0];
  if (!clues.has(1)) g[s[0]][s[1]] = 1;
  return dfs(s[0], s[1], 1) ? g : null;
}

function render(data = grid) {
  const el = typeof document !== "undefined" ? document.getElementById("grid") : null;
  if (!el) return;
  el.innerHTML = "";
  for (const row of data) {
    for (const v of row) {
      const d = document.createElement("div");
      d.className = v > 0 ? "cell clue" : "cell";
      d.textContent = v > 0 ? String(v) : "";
      el.appendChild(d);
    }
  }
}
if (typeof window !== "undefined") {
  window.solvePuzzle = () => { const s = solveJS(grid, useDiag); if (s) render(s); };
  window.resetPuzzle = () => { grid = DEFAULT_GRID.map(r => r.slice()); render(grid); };
}
render(grid);

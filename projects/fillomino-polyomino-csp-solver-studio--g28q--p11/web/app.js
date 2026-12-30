const CLUES = [[3,0,2,0],[0,1,0,4],[5,0,4,0],[0,5,0,1]];
let grid = CLUES.map(r => [...r]);
const palette = ["#1f2937","#0ea5e9","#10b981","#f59e0b","#ec4899","#8b5cf6","#ef4444"];
function render(overrideMsg) {
  const tb = document.getElementById("board"); tb.innerHTML = "";
  for (let r = 0; r < 4; r++) {
    const tr = document.createElement("tr");
    for (let c = 0; c < 4; c++) {
      const td = document.createElement("td");
      const v = grid[r][c];
      td.textContent = v || "";
      td.style.background = palette[v % palette.length];
      if (CLUES[r][c]) td.style.outline = "2px solid #f8fafc";
      td.onclick = () => { if (!CLUES[r][c]) { grid[r][c] = (grid[r][c] + 1) % 7; render(); } };
      tr.appendChild(td);
    }
    tb.appendChild(tr);
  }
  document.getElementById("status").textContent = overrideMsg || (isValid(grid) ? "Valid Fillomino!" : "Click empty cells to cycle 1-6");
}
function isValid(g) {
  const seen = Array.from({length: 4}, () => Array(4).fill(false));
  for (let r = 0; r < 4; r++) for (let c = 0; c < 4; c++) {
    const v = g[r][c]; if (v <= 0) return false; if (seen[r][c]) continue;
    const q = [[r, c]]; seen[r][c] = true; let sz = 0;
    while (q.length) {
      const [cr, cc] = q.shift(); sz++;
      for (const [dr, dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
        const nr = cr + dr, nc = cc + dc;
        if (nr >= 0 && nr < 4 && nc >= 0 && nc < 4 && !seen[nr][nc] && g[nr][nc] === v) { seen[nr][nc] = true; q.push([nr, nc]); }
      }
    }
    if (sz !== v) return false;
  }
  return true;
}
function solve(g) {
  for (let r = 0; r < 4; r++) for (let c = 0; c < 4; c++) if (g[r][c] === 0) {
    for (let v = 1; v <= 6; v++) { g[r][c] = v; if (solve(g)) return true; g[r][c] = 0; }
    return false;
  }
  return isValid(g);
}
document.getElementById("btnSolve").onclick = () => {
  grid = CLUES.map(r => [...r]);
  const ok = solve(grid);
  render(ok ? "Solved!" : "Unsolvable puzzle!");
};
document.getElementById("btnReset").onclick = () => { grid = CLUES.map(r => [...r]); render(); };
render();

const CLUES = [[1,-1,-1,0,-1,-1],[-1,-1,1,-1,-1,0],[-1,0,-1,-1,1,-1],[0,-1,-1,1,-1,-1],[-1,-1,0,-1,-1,1],[-1,1,-1,-1,0,-1]];
let grid = CLUES.map(r => [...r]);
function render(msg) {
  const tb = document.getElementById("board"); tb.innerHTML = "";
  for (let r = 0; r < 6; r++) {
    const tr = document.createElement("tr");
    for (let c = 0; c < 6; c++) {
      const td = document.createElement("td");
      const v = grid[r][c];
      td.textContent = v === -1 ? "" : String(v);
      td.style.background = v === 0 ? "#0ea5e9" : v === 1 ? "#f97316" : "#1e293b";
      if (CLUES[r][c] !== -1) td.style.outline = "2px solid #f8fafc";
      td.onclick = () => { if (CLUES[r][c] === -1) { grid[r][c] = v === -1 ? 0 : v === 0 ? 1 : -1; render(); } };
      tr.appendChild(td);
    }
    tb.appendChild(tr);
  }
  document.getElementById("status").textContent = msg || "Click empty cells to toggle 0 / 1";
}
function lineOk(a) {
  if (a.filter(x => x === 0).length > 3 || a.filter(x => x === 1).length > 3) return false;
  for (let i = 0; i < 4; i++) if (a[i] !== -1 && a[i] === a[i + 1] && a[i] === a[i + 2]) return false;
  return true;
}
function solve(g) {
  for (let r = 0; r < 6; r++) for (let c = 0; c < 6; c++) if (g[r][c] === -1) {
    for (const v of [0, 1]) {
      g[r][c] = v;
      if (lineOk(g[r]) && lineOk(g.map(row => row[c])) && solve(g)) return true;
      g[r][c] = -1;
    }
    return false;
  }
  const rs = new Set(g.map(r => r.join("")));
  const cs = new Set([0,1,2,3,4,5].map(c => g.map(r => r[c]).join("")));
  return rs.size === 6 && cs.size === 6;
}
document.getElementById("btnSolve").onclick = () => { grid = CLUES.map(r => [...r]); render(solve(grid) ? "Solved!" : "Unsolvable!"); };
document.getElementById("btnReset").onclick = () => { grid = CLUES.map(r => [...r]); render(); };
render();

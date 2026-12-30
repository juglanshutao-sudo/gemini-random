const REGIONS = [
  [0,0,1,1,1],
  [0,2,2,1,3],
  [0,2,4,3,3],
  [2,2,4,4,3],
  [4,4,4,3,3]
];
const COLORS = ["#1e3a8a","#14532d","#581c87","#7c2d12","#134e4a"];
let grid = Array.from({length: 5}, () => Array(5).fill(0));

function solveCSP(regions) {
  const n = regions.length, g = Array.from({length: n}, () => Array(n).fill(0));
  const rc = Array(n).fill(0), cc = Array(n).fill(0), rg = Array(n).fill(0);
  function ok(r, c) {
    if (rc[r] || cc[c] || rg[regions[r][c]]) return false;
    for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
      const nr = r + dr, nc = c + dc;
      if (nr >= 0 && nr < n && nc >= 0 && nc < n && g[nr][nc]) return false;
    }
    return true;
  }
  function bt(r) {
    if (r === n) return true;
    for (let c = 0; c < n; c++) {
      if (ok(r, c)) {
        g[r][c] = 1; rc[r] = cc[c] = rg[regions[r][c]] = 1;
        if (bt(r + 1)) return true;
        g[r][c] = 0; rc[r] = cc[c] = rg[regions[r][c]] = 0;
      }
    }
    return false;
  }
  return bt(0) ? g : null;
}

if (typeof document !== "undefined") {
  const board = document.getElementById("board");
  function render() {
    board.innerHTML = "";
    for (let r = 0; r < 5; r++) for (let c = 0; c < 5; c++) {
      const d = document.createElement("div");
      d.className = "cell";
      d.style.background = COLORS[REGIONS[r][c]];
      d.textContent = grid[r][c] ? "★" : "";
      d.onclick = () => { grid[r][c] ^= 1; render(); };
      board.appendChild(d);
    }
  }
  document.getElementById("solve").onclick = () => { const s = solveCSP(REGIONS); if (s) { grid = s; render(); } };
  document.getElementById("clear").onclick = () => { grid = Array.from({length: 5}, () => Array(5).fill(0)); render(); };
  render();
}

// Hidato Number-Path CSP Solver Studio — Verified Solvable Presets + Interactive Editing + CSP Backtracker
const PUZZLES = [
  { name: "4×4 Classic Snake", clues: [[1,0,0,0],[8,0,0,5],[0,0,0,12],[16,0,0,0]] },
  { name: "4×4 Spiral", clues: [[1,0,0,4],[12,0,15,0],[0,16,0,6],[10,0,8,0]] },
  { name: "5×5 Studio Grid", clues: [[1,0,0,0,5],[0,9,0,7,0],[11,0,13,0,15],[0,19,0,17,0],[21,0,0,0,25]] }
];

let pIdx = 0;
let base = PUZZLES[0].clues.map(r => r.slice());
let grid = PUZZLES[0].clues.map(r => r.slice());
let cellEls = [];

function solveJS(board) {
  const R = board.length, C = board[0].length, total = R * C;
  const g = board.map(r => r.slice());
  const clues = new Map();
  for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) if (g[r][c] > 0) clues.set(g[r][c], [r, c]);
  const dirs = [[-1,0],[1,0],[0,-1],[0,1],[-1,-1],[-1,1],[1,-1],[1,1]];
  let nodes = 0;
  function dfs(r, c, val) {
    if (++nodes > 60000) return false;
    if (val === total) return true;
    const nxt = val + 1;
    if (clues.has(nxt)) {
      const [tr, tc] = clues.get(nxt);
      return Math.max(Math.abs(tr - r), Math.abs(tc - c)) === 1 ? dfs(tr, tc, nxt) : false;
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
  const s = clues.get(1);
  if (!s) return null;
  return dfs(s[0], s[1], 1) ? { grid: g, nodes } : null;
}

function nextMissing() {
  const total = grid.length * grid[0].length;
  const used = new Set(grid.flat().filter(v => v > 0));
  for (let n = 1; n <= total; n++) if (!used.has(n)) return n;
  return 0;
}

function buildGrid() {
  const el = document.getElementById("grid");
  if (!el) return;
  const R = grid.length, C = grid[0].length;
  el.style.gridTemplateColumns = `repeat(${C}, auto)`;
  el.innerHTML = "";
  cellEls = [];
  for (let r = 0; r < R; r++) {
    const row = [];
    for (let c = 0; c < C; c++) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "cell";
      btn.addEventListener("click", () => {
        if (base[r][c] > 0) return;
        grid[r][c] = grid[r][c] > 0 ? 0 : nextMissing();
        syncGrid(false);
      });
      btn.addEventListener("contextmenu", e => {
        e.preventDefault();
        if (base[r][c] > 0) return;
        grid[r][c] = 0;
        syncGrid(false);
      });
      el.appendChild(btn);
      row.push(btn);
    }
    cellEls.push(row);
  }
}

function syncGrid(isSolved) {
  const R = grid.length, C = grid[0].length;
  for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) {
    const btn = cellEls[r][c], v = grid[r][c], isClue = base[r][c] > 0;
    btn.textContent = v > 0 ? String(v) : "";
    btn.className = isClue ? "cell clue" : isSolved && v > 0 ? "cell solved" : "cell";
    btn.disabled = isClue;
    btn.setAttribute("aria-label", `Row ${r + 1} Col ${c + 1}: ${v > 0 ? v : "empty"}${isClue ? " (given clue)" : ""}`);
  }
}

function validatePath() {
  const R = grid.length, C = grid[0].length, total = R * C;
  const pos = new Map();
  for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) {
    if (grid[r][c] <= 0) return `Incomplete: cell (${r+1},${c+1}) is empty.`;
    if (pos.has(grid[r][c])) return `Duplicate number ${grid[r][c]}.`;
    pos.set(grid[r][c], [r, c]);
  }
  for (let n = 1; n < total; n++) {
    const [r1, c1] = pos.get(n), [r2, c2] = pos.get(n + 1);
    if (Math.max(Math.abs(r1 - r2), Math.abs(c1 - c2)) !== 1) return `Break between ${n} and ${n + 1}.`;
  }
  return "Valid complete Hidato path!";
}

function loadPuzzle(idx) {
  pIdx = idx;
  base = PUZZLES[idx].clues.map(r => r.slice());
  grid = PUZZLES[idx].clues.map(r => r.slice());
  buildGrid();
  syncGrid(false);
  document.getElementById("statusBadge").textContent = `${PUZZLES[idx].name} Ready`;
  document.getElementById("statusLog").textContent = "Click empty cells to place the next consecutive integer, or run the CSP solver.";
}

if (typeof document !== "undefined" && document.getElementById("grid")) {
  document.querySelectorAll("#presetGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#presetGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    loadPuzzle(Number(btn.dataset.idx));
  }));
  document.getElementById("btnSolve").addEventListener("click", () => {
    const res = solveJS(base);
    if (res) {
      grid = res.grid;
      syncGrid(true);
      document.getElementById("statusBadge").textContent = "Solved";
      document.getElementById("statusLog").textContent = `CSP solved in ${res.nodes} search nodes.`;
    } else {
      document.getElementById("statusBadge").textContent = "Unsolvable";
      document.getElementById("statusLog").textContent = "No valid Hamiltonian number path found.";
    }
  });
  document.getElementById("btnCheck").addEventListener("click", () => {
    const msg = validatePath();
    document.getElementById("statusLog").textContent = msg;
    if (msg.startsWith("Valid")) { document.getElementById("statusBadge").textContent = "Solved"; syncGrid(true); }
  });
  document.getElementById("btnReset").addEventListener("click", () => loadPuzzle(pIdx));
  loadPuzzle(0);
}

// Skyscrapers Visibility CSP Solver Studio — Live Visibility Clue Feedback + Real Backtracking CSP Solver
const PUZZLES = [
  { name: "4×4 Midtown Block", N: 4, clues: { top: [3,2,1,2], bottom: [2,2,3,1], left: [2,2,1,3], right: [2,2,3,1] } },
  { name: "4×4 Harbor Plaza",  N: 4, clues: { top: [2, 1, 4, 3], bottom: [2, 2, 1, 2], left: [2, 1, 4, 3], right: [2, 2, 1, 2] } },
  { name: "5×5 Civic Center",  N: 5, clues: { top: [5, 3, 1, 2, 2], bottom: [1, 3, 2, 3, 2], left: [3, 3, 2, 2, 1], right: [2, 2, 3, 1, 4] } }
];

let pIdx = 0, N = 4, grid = [];
let cellEls = [], clueEls = { top: [], bottom: [], left: [], right: [] };

function visibleCount(line) {
  let mx = 0, cnt = 0;
  for (const h of line) if (h > mx) { mx = h; cnt++; }
  return cnt;
}

function solveSkyscrapers(size, clues) {
  const g = Array.from({ length: size }, () => Array(size).fill(0));
  const rowUsed = Array.from({ length: size }, () => new Set());
  const colUsed = Array.from({ length: size }, () => new Set());
  function dfs(idx) {
    if (idx === size * size) {
      for (let c = 0; c < size; c++) {
        const col = g.map(r => r[c]);
        if (clues.top[c] && visibleCount(col) !== clues.top[c]) return false;
        if (clues.bottom[c] && visibleCount([...col].reverse()) !== clues.bottom[c]) return false;
      }
      return true;
    }
    const r = (idx / size) | 0, c = idx % size;
    for (let h = 1; h <= size; h++) {
      if (rowUsed[r].has(h) || colUsed[c].has(h)) continue;
      g[r][c] = h; rowUsed[r].add(h); colUsed[c].add(h);
      let ok = true;
      if (c === size - 1) {
        if (clues.left[r] && visibleCount(g[r]) !== clues.left[r]) ok = false;
        if (ok && clues.right[r] && visibleCount([...g[r]].reverse()) !== clues.right[r]) ok = false;
      }
      if (ok && dfs(idx + 1)) return true;
      g[r][c] = 0; rowUsed[r].delete(h); colUsed[c].delete(h);
    }
    return false;
  }
  return dfs(0) ? g : null;
}

function buildBoard() {
  const el = document.getElementById("board");
  if (!el) return;
  const p = PUZZLES[pIdx];
  N = p.N;
  el.style.gridTemplateColumns = `repeat(${N + 2}, auto)`;
  el.innerHTML = "";
  cellEls = Array.from({ length: N }, () => Array(N));
  clueEls = { top: [], bottom: [], left: [], right: [] };

  for (let r = -1; r <= N; r++) {
    for (let c = -1; c <= N; c++) {
      if (r === -1 && c >= 0 && c < N) {
        const d = document.createElement("div"); d.className = "clue"; d.textContent = String(p.clues.top[c]);
        clueEls.top[c] = d; el.appendChild(d);
      } else if (r === N && c >= 0 && c < N) {
        const d = document.createElement("div"); d.className = "clue"; d.textContent = String(p.clues.bottom[c]);
        clueEls.bottom[c] = d; el.appendChild(d);
      } else if (c === -1 && r >= 0 && r < N) {
        const d = document.createElement("div"); d.className = "clue"; d.textContent = String(p.clues.left[r]);
        clueEls.left[r] = d; el.appendChild(d);
      } else if (c === N && r >= 0 && r < N) {
        const d = document.createElement("div"); d.className = "clue"; d.textContent = String(p.clues.right[r]);
        clueEls.right[r] = d; el.appendChild(d);
      } else if (r >= 0 && r < N && c >= 0 && c < N) {
        const btn = document.createElement("button");
        btn.type = "button"; btn.className = "cell";
        btn.addEventListener("click", () => {
          grid[r][c] = (grid[r][c] + 1) % (N + 1);
          syncBoard();
        });
        cellEls[r][c] = btn; el.appendChild(btn);
      } else {
        const sp = document.createElement("div"); sp.className = "clue"; el.appendChild(sp);
      }
    }
  }
}

function syncBoard() {
  const clues = PUZZLES[pIdx].clues;
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    const h = grid[r][c], btn = cellEls[r][c];
    btn.textContent = h ? String(h) : "";
    btn.className = h ? `cell h${h}` : "cell";
    btn.setAttribute("aria-label", `Tower ${r+1},${c+1}: height ${h || "empty"}`);
  }
  let allOk = true;
  const checkLine = (line, target, el) => {
    const complete = line.every(v => v > 0) && new Set(line).size === N;
    if (!complete) { el.className = "clue"; el.setAttribute("aria-label", `Clue ${target}: incomplete`); allOk = false; return; }
    const ok = visibleCount(line) === target;
    el.className = ok ? "clue ok" : "clue bad";
    el.setAttribute("aria-label", `Clue ${target}: ${ok ? "satisfied" : "violated"}`);
    if (!ok) allOk = false;
  };
  for (let r = 0; r < N; r++) {
    checkLine(grid[r], clues.left[r], clueEls.left[r]);
    checkLine([...grid[r]].reverse(), clues.right[r], clueEls.right[r]);
  }
  for (let c = 0; c < N; c++) {
    const col = grid.map(row => row[c]);
    checkLine(col, clues.top[c], clueEls.top[c]);
    checkLine([...col].reverse(), clues.bottom[c], clueEls.bottom[c]);
  }
  document.getElementById("status").textContent = allOk ? "Solved! All visibility clues satisfied." : `Click cells to cycle heights 1–${N}`;
}

function loadPuzzle(idx) {
  pIdx = idx; N = PUZZLES[idx].N;
  grid = Array.from({ length: N }, () => Array(N).fill(0));
  buildBoard();
  syncBoard();
}

if (typeof document !== "undefined" && document.getElementById("board")) {
  document.querySelectorAll("#presetGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#presetGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    loadPuzzle(Number(btn.dataset.idx));
  }));
  document.getElementById("solve").addEventListener("click", () => {
    const sol = solveSkyscrapers(N, PUZZLES[pIdx].clues);
    if (sol) { grid = sol; syncBoard(); }
    else document.getElementById("status").textContent = "No solution found.";
  });
  document.getElementById("btnClear").addEventListener("click", () => {
    grid = Array.from({ length: N }, () => Array(N).fill(0));
    syncBoard();
  });
  loadPuzzle(0);
}

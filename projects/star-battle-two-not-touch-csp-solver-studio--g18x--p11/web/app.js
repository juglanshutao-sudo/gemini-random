// Star Battle CSP Solver Studio — Persistent Region Grid + Live No-Touch Validator + CSP Solver
const REG_COLORS = ["#fef3c7", "#dbeafe", "#dcfce7", "#fce7f3", "#ede9fe", "#ffedd5"];
const PUZZLES = [
  { name: "5×5 Classic Regions", N: 5, regions: [
    [0,0,1,1,1],[0,0,2,1,1],[0,2,2,2,3],[4,4,2,3,3],[4,4,4,3,3]
  ]},
  { name: "6×6 Terraces", N: 6, regions: [
    [0,0,0,1,1,1],[0,2,2,2,1,1],[0,2,3,3,1,4],[5,2,3,3,4,4],[5,5,3,4,4,4],[5,5,5,5,4,4]
  ]}
];

let pIdx = 0, stars = new Set(), cellEls = [];

function solveStarBattle(N, regions) {
  const usedCol = new Set(), usedReg = new Set(), placed = [];
  function dfs(r) {
    if (r === N) return true;
    for (let c = 0; c < N; c++) {
      const reg = regions[r][c];
      if (usedCol.has(c) || usedReg.has(reg)) continue;
      if (placed.some(([pr, pc]) => Math.abs(pr - r) <= 1 && Math.abs(pc - c) <= 1)) continue;
      usedCol.add(c); usedReg.add(reg); placed.push([r, c]);
      if (dfs(r + 1)) return true;
      usedCol.delete(c); usedReg.delete(reg); placed.pop();
    }
    return false;
  }
  return dfs(0) ? new Set(placed.map(([r, c]) => `${r},${c}`)) : null;
}

function buildGrid() {
  const p = PUZZLES[pIdx], el = document.getElementById("grid");
  if (!el) return;
  el.style.gridTemplateColumns = `repeat(${p.N}, auto)`;
  el.innerHTML = ""; cellEls = [];
  for (let r = 0; r < p.N; r++) {
    const row = [];
    for (let c = 0; c < p.N; c++) {
      const btn = document.createElement("button");
      btn.type = "button"; btn.className = "cell";
      btn.style.background = REG_COLORS[p.regions[r][c] % REG_COLORS.length];
      btn.addEventListener("click", () => {
        const k = `${r},${c}`;
        if (stars.has(k)) stars.delete(k); else stars.add(k);
        syncGrid();
      });
      el.appendChild(btn); row.push(btn);
    }
    cellEls.push(row);
  }
}

function syncGrid() {
  const p = PUZZLES[pIdx], N = p.N;
  const rowCnt = Array(N).fill(0), colCnt = Array(N).fill(0), regCnt = Array(N).fill(0);
  const pts = [...stars].map(k => k.split(",").map(Number));
  for (const [r, c] of pts) { rowCnt[r]++; colCnt[c]++; regCnt[p.regions[r][c]]++; }

  let badCount = 0;
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    const btn = cellEls[r][c], k = `${r},${c}`, has = stars.has(k);
    let bad = false;
    if (has) {
      if (rowCnt[r] > 1 || colCnt[c] > 1 || regCnt[p.regions[r][c]] > 1) bad = true;
      if (pts.some(([pr, pc]) => !(pr === r && pc === c) && Math.abs(pr - r) <= 1 && Math.abs(pc - c) <= 1)) bad = true;
      if (bad) badCount++;
    }
    btn.textContent = has ? "★" : "";
    btn.className = bad ? "cell bad" : "cell";
    btn.setAttribute("aria-label", `Row ${r+1} Col ${c+1} region ${p.regions[r][c]+1}: ${has ? (bad ? "star conflict" : "star") : "empty"}`);
  }
  document.getElementById("mStars").textContent = `${stars.size}/${N}`;
  document.getElementById("mBad").textContent = String(badCount);
  if (stars.size === N && badCount === 0) document.getElementById("statusLog").textContent = "Solved! Every row, column, and region has 1 non-touching star.";
}

function loadPuzzle(idx) {
  pIdx = idx; stars.clear();
  buildGrid(); syncGrid();
  document.getElementById("statusLog").textContent = `Loaded ${PUZZLES[idx].name}. Place ${PUZZLES[idx].N} non-touching stars.`;
}

if (typeof document !== "undefined" && document.getElementById("grid")) {
  document.querySelectorAll("#presetGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#presetGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    loadPuzzle(Number(btn.dataset.idx));
  }));
  document.getElementById("btnSolve").addEventListener("click", () => {
    const sol = solveStarBattle(PUZZLES[pIdx].N, PUZZLES[pIdx].regions);
    if (sol) { stars = sol; syncGrid(); }
    else document.getElementById("statusLog").textContent = "No valid star placement found.";
  });
  document.getElementById("btnClear").addEventListener("click", () => { stars.clear(); syncGrid(); document.getElementById("statusLog").textContent = "Stars cleared."; });
  loadPuzzle(0);
}

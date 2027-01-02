// Akari (Light Up) CSP Solver Studio — Real-Time Corridor Illumination + Built-in Backtracking CSP Solver
const PUZZLES = [
  { name: "5×5 Courtyard", board: ["..1..", ".#...", "1...#", "...#.", "..2.."] },
  { name: "5×5 Gallery",   board: [".2...", "...#.", "..1..", ".#...", "...1."] },
  { name: "7×7 Pavilion",  board: ["..1....", ".#...2.", "...#...", "2..#..1", "...#...", ".1...#.", "....2.."] }
];

let pIdx = 0;
let bulbs = new Set();
let cellEls = [];

function getBoard() { return PUZZLES[pIdx].board; }

function computeLighting(board, bulbSet) {
  const R = board.length, C = board[0].length;
  const lit = new Set(), conflicts = new Set();
  for (const key of bulbSet) {
    const [r, c] = key.split(",").map(Number);
    lit.add(key);
    for (const [dr, dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
      let nr = r + dr, nc = c + dc;
      while (nr >= 0 && nr < R && nc >= 0 && nc < C && board[nr][nc] === ".") {
        const nk = `${nr},${nc}`;
        lit.add(nk);
        if (bulbSet.has(nk)) { conflicts.add(key); conflicts.add(nk); }
        nr += dr; nc += dc;
      }
    }
  }
  return { lit, conflicts };
}

function solveAkari(board) {
  const R = board.length, C = board[0].length;
  const whites = [];
  for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) if (board[r][c] === ".") whites.push([r, c]);
  const cur = new Set();
  let nodes = 0;

  function checkWalls(finalCheck) {
    for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) {
      const ch = board[r][c];
      if (ch < "0" || ch > "4") continue;
      const req = Number(ch);
      let adj = 0, rem = 0;
      for (const [dr, dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
        const nr = r + dr, nc = c + dc;
        if (nr >= 0 && nr < R && nc >= 0 && nc < C && board[nr][nc] === ".") {
          if (cur.has(`${nr},${nc}`)) adj++;
          else rem++;
        }
      }
      if (adj > req) return false;
      if (finalCheck && adj !== req) return false;
      if (!finalCheck && adj + rem < req) return false;
    }
    return true;
  }

  function dfs() {
    if (++nodes > 40000) return false;
    const { lit, conflicts } = computeLighting(board, cur);
    if (conflicts.size > 0 || !checkWalls(false)) return false;
    // Find first unlit white cell
    let target = null;
    for (const [r, c] of whites) if (!lit.has(`${r},${c}`)) { target = [r, c]; break; }
    if (!target) return checkWalls(true);
    // Candidates that can illuminate target: target itself + visible cells in row/col
    const [tr, tc] = target;
    const cands = [[tr, tc]];
    for (const [dr, dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
      let nr = tr + dr, nc = tc + dc;
      while (nr >= 0 && nr < R && nc >= 0 && nc < C && board[nr][nc] === ".") {
        cands.push([nr, nc]);
        nr += dr; nc += dc;
      }
    }
    for (const [cr, cc] of cands) {
      const k = `${cr},${cc}`;
      if (lit.has(k)) continue;
      cur.add(k);
      if (dfs()) return true;
      cur.delete(k);
    }
    return false;
  }
  return dfs() ? { bulbs: cur, nodes } : null;
}

function buildGrid() {
  const el = document.getElementById("grid");
  if (!el) return;
  const b = getBoard(), R = b.length, C = b[0].length;
  el.style.gridTemplateColumns = `repeat(${C}, auto)`;
  el.innerHTML = "";
  cellEls = [];
  for (let r = 0; r < R; r++) {
    const row = [];
    for (let c = 0; c < C; c++) {
      const ch = b[r][c];
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = ch === "." ? "cell" : "cell wall";
      if (ch !== ".") { btn.disabled = true; btn.textContent = ch === "#" ? "" : ch; }
      else btn.addEventListener("click", () => {
        const k = `${r},${c}`;
        if (bulbs.has(k)) bulbs.delete(k); else bulbs.add(k);
        syncGrid();
      });
      el.appendChild(btn);
      row.push(btn);
    }
    cellEls.push(row);
  }
}

function syncGrid() {
  const b = getBoard(), R = b.length, C = b[0].length;
  const { lit, conflicts } = computeLighting(b, bulbs);
  let totalWhite = 0, wallBad = 0;
  for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) {
    const ch = b[r][c], btn = cellEls[r][c], k = `${r},${c}`;
    if (ch === ".") {
      totalWhite++;
      const hasBulb = bulbs.has(k), isLit = lit.has(k), isBad = conflicts.has(k);
      btn.className = isBad ? "cell conflict" : hasBulb ? "cell bulb" : isLit ? "cell lit" : "cell";
      btn.textContent = hasBulb ? "●" : "";
      btn.setAttribute("aria-label", `Tile ${r+1},${c+1}: ${hasBulb ? "lantern" : isLit ? "illuminated" : "dark"}${isBad ? " conflict" : ""}`);
    } else if (ch >= "0" && ch <= "4") {
      const req = Number(ch);
      let adj = 0;
      for (const [dr, dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
        const nr = r + dr, nc = c + dc;
        if (nr >= 0 && nr < R && nc >= 0 && nc < C && bulbs.has(`${nr},${nc}`)) adj++;
      }
      if (adj > req) wallBad++;
      btn.className = adj === req ? "cell wall ok" : adj > req ? "cell wall bad" : "cell wall";
      btn.setAttribute("aria-label", `Wall clue ${req} at ${r+1},${c+1}: ${adj} adjacent lanterns`);
    }
  }
  document.getElementById("mLit").textContent = `${lit.size}/${totalWhite}`;
  document.getElementById("mConf").textContent = String(conflicts.size + wallBad);
  if (lit.size === totalWhite && conflicts.size === 0 && wallBad === 0) {
    let allExact = true;
    for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) {
      if (b[r][c] >= "0" && b[r][c] <= "4" && !cellEls[r][c].classList.contains("ok")) allExact = false;
    }
    if (allExact) document.getElementById("statusLog").textContent = "Floorplan completely illuminated with zero conflicts!";
  }
}

function loadPuzzle(idx) {
  pIdx = idx;
  bulbs = new Set();
  buildGrid();
  syncGrid();
  document.getElementById("statusLog").textContent = `Loaded ${PUZZLES[idx].name}. Place lanterns or run CSP solver.`;
}

if (typeof document !== "undefined" && document.getElementById("grid")) {
  document.querySelectorAll("#presetGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#presetGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    loadPuzzle(Number(btn.dataset.idx));
  }));
  document.getElementById("btnSolve").addEventListener("click", () => {
    const res = solveAkari(getBoard());
    if (res) {
      bulbs = res.bulbs;
      syncGrid();
      document.getElementById("statusLog").textContent = `CSP solved with ${bulbs.size} lanterns (${res.nodes} nodes).`;
    } else {
      document.getElementById("statusLog").textContent = "No valid lighting configuration found.";
    }
  });
  document.getElementById("btnClear").addEventListener("click", () => { bulbs.clear(); syncGrid(); document.getElementById("statusLog").textContent = "Lanterns cleared."; });
  loadPuzzle(0);
}

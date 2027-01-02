const PUZZLES = [
  [[4, 8, 1, 6, 3], [3, 6, 7, 2, 1], [2, 3, 4, 8, 2], [1, 4, 2, 5, 3], [3, 5, 3, 1, 4]],
  [[2, 2, 1, 5, 3, 4], [4, 3, 2, 4, 1, 6], [5, 1, 3, 2, 6, 2], [1, 4, 6, 3, 5, 3], [3, 5, 4, 1, 2, 5], [6, 2, 5, 6, 4, 1]],
];

const gridEl = document.getElementById("grid");
const statusEl = document.getElementById("status");
const hintEl = document.getElementById("hintText");
const solveStamp = document.getElementById("solveStamp");
const puzzleSel = document.getElementById("puzzleSel");
const undoBtn = document.getElementById("undoBtn");
const ruleUnique = document.getElementById("ruleUnique");
const ruleAdj = document.getElementById("ruleAdj");
const ruleConn = document.getElementById("ruleConn");
const statShaded = document.getElementById("statShaded");
const statCircled = document.getElementById("statCircled");
const statConflicts = document.getElementById("statConflicts");

let grid = PUZZLES[0];
let shaded = [];
let circled = [];
let history = [];
let hintCell = null;
let focusPos = [0, 0];

function cloneMatrix(mat) {
  return mat.map((row) => row.slice());
}

function pushUndo() {
  history.push({ shaded: cloneMatrix(shaded), circled: cloneMatrix(circled) });
  if (history.length > 80) history.shift();
  undoBtn.disabled = history.length === 0;
}

function init(idx) {
  grid = PUZZLES[idx];
  shaded = grid.map((r) => r.map(() => false));
  circled = grid.map((r) => r.map(() => false));
  history = [];
  hintCell = null;
  focusPos = [0, 0];
  undoBtn.disabled = true;
  hintEl.textContent = "";
  render();
}

function isConnected(sh) {
  const n = sh.length;
  let start = null;
  let total = 0;
  for (let r = 0; r < n; r++) {
    for (let c = 0; c < n; c++) {
      if (!sh[r][c]) {
        total++;
        if (!start) start = [r, c];
      }
    }
  }
  if (!total) return false;
  const q = [start];
  const seen = new Set([`${start[0]},${start[1]}`]);
  while (q.length) {
    const [r, c] = q.shift();
    for (const [dr, dc] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) {
      const nr = r + dr;
      const nc = c + dc;
      const k = `${nr},${nc}`;
      if (nr >= 0 && nr < n && nc >= 0 && nc < n && !sh[nr][nc] && !seen.has(k)) {
        seen.add(k);
        q.push([nr, nc]);
      }
    }
  }
  return seen.size === total;
}

function setRuleState(el, ok) {
  el.classList.toggle("is-pass", ok);
  el.classList.toggle("is-fail", !ok);
}

function toggleShade(r, c) {
  pushUndo();
  hintCell = null;
  hintEl.textContent = "";
  shaded[r][c] = !shaded[r][c];
  if (shaded[r][c]) circled[r][c] = false;
  focusPos = [r, c];
  render(true);
}

function toggleCircle(r, c) {
  pushUndo();
  hintCell = null;
  hintEl.textContent = "";
  circled[r][c] = !circled[r][c];
  if (circled[r][c]) shaded[r][c] = false;
  focusPos = [r, c];
  render(true);
}

function render(restoreFocus = false) {
  const n = grid.length;
  gridEl.style.gridTemplateColumns = `repeat(${n}, minmax(0, 1fr))`;
  gridEl.innerHTML = "";

  let dupConflicts = 0;
  let adjConflicts = 0;
  let shadedCount = 0;
  let circledCount = 0;

  for (let r = 0; r < n; r++) {
    for (let c = 0; c < n; c++) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "cell";
      btn.dataset.r = String(r);
      btn.dataset.c = String(c);
      btn.textContent = String(grid[r][c]);

      if (shaded[r][c]) {
        btn.classList.add("shaded");
        shadedCount++;
      } else if (circled[r][c]) {
        btn.classList.add("circled");
        circledCount++;
      }

      let isDup = false;
      let isAdj = false;
      if (shaded[r][c]) {
        for (const [dr, dc] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) {
          const nr = r + dr;
          const nc = c + dc;
          if (nr >= 0 && nr < n && nc >= 0 && nc < n && shaded[nr][nc]) {
            isAdj = true;
          }
        }
        if (isAdj) adjConflicts++;
      } else {
        for (let k = 0; k < n; k++) {
          if ((k !== c && !shaded[r][k] && grid[r][k] === grid[r][c]) ||
              (k !== r && !shaded[k][c] && grid[k][c] === grid[r][c])) {
            isDup = true;
          }
        }
        if (isDup) dupConflicts++;
      }

      if (isDup || isAdj) btn.classList.add("conflict");
      if (hintCell && hintCell[0] === r && hintCell[1] === c) btn.classList.add("hinted");

      const stateLabel = shaded[r][c] ? "shaded" : circled[r][c] ? "circled" : "open";
      const conflictLabel = isDup || isAdj ? ", conflict" : "";
      btn.setAttribute("aria-label", `Row ${r + 1}, Column ${c + 1}, value ${grid[r][c]}, ${stateLabel}${conflictLabel}`);

      btn.addEventListener("click", (e) => {
        if (e.shiftKey) toggleCircle(r, c);
        else toggleShade(r, c);
      });
      btn.addEventListener("contextmenu", (e) => {
        e.preventDefault();
        toggleCircle(r, c);
      });
      btn.addEventListener("keydown", (e) => {
        if (e.key === "ArrowUp") { e.preventDefault(); focusPos = [(r - 1 + n) % n, c]; render(true); }
        else if (e.key === "ArrowDown") { e.preventDefault(); focusPos = [(r + 1) % n, c]; render(true); }
        else if (e.key === "ArrowLeft") { e.preventDefault(); focusPos = [r, (c - 1 + n) % n]; render(true); }
        else if (e.key === "ArrowRight") { e.preventDefault(); focusPos = [r, (c + 1) % n]; render(true); }
        else if (e.key === "c" || e.key === "C") { e.preventDefault(); toggleCircle(r, c); }
      });

      gridEl.appendChild(btn);
    }
  }

  const totalConflicts = dupConflicts + adjConflicts;
  const conn = isConnected(shaded);
  const solved = totalConflicts === 0 && conn;

  setRuleState(ruleUnique, dupConflicts === 0);
  setRuleState(ruleAdj, adjConflicts === 0);
  setRuleState(ruleConn, conn);

  statShaded.textContent = String(shadedCount);
  statCircled.textContent = String(circledCount);
  statConflicts.textContent = String(totalConflicts);

  solveStamp.classList.remove("is-solved", "is-conflict");
  statusEl.classList.remove("is-ok", "is-err");

  if (solved) {
    statusEl.textContent = "SOLVED! All 3 Hitori constraints satisfied.";
    statusEl.classList.add("is-ok");
    solveStamp.textContent = "SOLVED";
    solveStamp.classList.add("is-solved");
  } else {
    statusEl.textContent = `Conflicts: ${totalConflicts} · Connected: ${conn ? "Yes" : "No"}`;
    statusEl.classList.add("is-err");
    solveStamp.textContent = "CONFLICT";
    solveStamp.classList.add("is-conflict");
  }

  if (restoreFocus) {
    const target = gridEl.querySelector(`[data-r="${focusPos[0]}"][data-c="${focusPos[1]}"]`);
    if (target) target.focus();
  }
}

function solveState(g) {
  const n = g.length;
  const st = Array.from({ length: n }, () => Array(n).fill(0));
  function bt(idx) {
    if (idx === n * n) return isConnected(st.map((r) => r.map((v) => v === 2)));
    const r = Math.floor(idx / n);
    const c = idx % n;
    const val = g[r][c];
    let okKeep = true;
    for (let k = 0; k < n; k++) {
      if ((k !== c && st[r][k] === 1 && g[r][k] === val) || (k !== r && st[k][c] === 1 && g[k][c] === val)) {
        okKeep = false;
      }
    }
    if (okKeep) {
      st[r][c] = 1;
      if (bt(idx + 1)) return true;
      st[r][c] = 0;
    }
    let okShade = true;
    for (const [dr, dc] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) {
      const nr = r + dr;
      const nc = c + dc;
      if (nr >= 0 && nr < n && nc >= 0 && nc < n && st[nr][nc] === 2) okShade = false;
    }
    if (okShade) {
      st[r][c] = 2;
      if (isConnected(st.map((rw) => rw.map((v) => v === 2))) && bt(idx + 1)) return true;
      st[r][c] = 0;
    }
    return false;
  }
  return bt(0) ? st : null;
}

function autoSolve() {
  const solved = solveState(grid);
  if (solved) {
    pushUndo();
    shaded = solved.map((r) => r.map((v) => v === 2));
    circled = solved.map((r) => r.map((v) => v === 1));
    hintCell = null;
    hintEl.textContent = "Solved with backtracking + BFS connectivity pruning.";
    render();
  }
}

function showHint() {
  const n = grid.length;
  // 1. Direct logic: neighbor of shaded tile must be unshaded (circle)
  for (let r = 0; r < n; r++) {
    for (let c = 0; c < n; c++) {
      if (shaded[r][c]) {
        for (const [dr, dc] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) {
          const nr = r + dr;
          const nc = c + dc;
          if (nr >= 0 && nr < n && nc >= 0 && nc < n && !shaded[nr][nc] && !circled[nr][nc]) {
            hintCell = [nr, nc];
            hintEl.textContent = `Hint: (${nr + 1}, ${nc + 1}) borders a shaded tile — circle it unshaded.`;
            render();
            return;
          }
        }
      }
    }
  }
  // 2. Direct logic: duplicate of circled tile in same row/col must be shaded
  for (let r = 0; r < n; r++) {
    for (let c = 0; c < n; c++) {
      if (circled[r][c]) {
        for (let k = 0; k < n; k++) {
          if (k !== c && !shaded[r][k] && grid[r][k] === grid[r][c]) {
            hintCell = [r, k];
            hintEl.textContent = `Hint: (${r + 1}, ${k + 1}) duplicates circled ${grid[r][c]} in row ${r + 1} — shade it.`;
            render();
            return;
          }
          if (k !== r && !shaded[k][c] && grid[k][c] === grid[r][c]) {
            hintCell = [k, c];
            hintEl.textContent = `Hint: (${k + 1}, ${c + 1}) duplicates circled ${grid[r][c]} in col ${c + 1} — shade it.`;
            render();
            return;
          }
        }
      }
    }
  }
  // 3. Fallback: consult solver for next discrepancy
  const sol = solveState(grid);
  if (sol) {
    for (let r = 0; r < n; r++) {
      for (let c = 0; c < n; c++) {
        const shouldShade = sol[r][c] === 2;
        if (shouldShade && !shaded[r][c]) {
          hintCell = [r, c];
          hintEl.textContent = `Hint: Consider shading (${r + 1}, ${c + 1}) value ${grid[r][c]}.`;
          render();
          return;
        }
        if (!shouldShade && shaded[r][c]) {
          hintCell = [r, c];
          hintEl.textContent = `Hint: (${r + 1}, ${c + 1}) value ${grid[r][c]} should stay unshaded.`;
          render();
          return;
        }
      }
    }
  }
  hintEl.textContent = "All cells match a valid solution!";
}

puzzleSel.addEventListener("change", (e) => init(parseInt(e.target.value, 10)));
document.getElementById("solveBtn").addEventListener("click", autoSolve);
document.getElementById("hintBtn").addEventListener("click", showHint);
document.getElementById("resetBtn").addEventListener("click", () => init(parseInt(puzzleSel.value, 10)));
undoBtn.addEventListener("click", () => {
  if (!history.length) return;
  const prev = history.pop();
  shaded = prev.shaded;
  circled = prev.circled;
  hintCell = null;
  undoBtn.disabled = history.length === 0;
  render();
});

init(0);

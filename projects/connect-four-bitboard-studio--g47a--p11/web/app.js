const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const statsEl = document.getElementById("stats");
const depthSlider = document.getElementById("depthSlider");
const COLS = 7, ROWS = 6, ORDER = [3, 2, 4, 1, 5, 0, 6];
let grid = Array.from({ length: ROWS }, () => Array(COLS).fill(0));
let turn = 1, over = false, moveCount = 0, aiTimer = null;

function resize() {
  const dpr = window.devicePixelRatio || 1;
  const r = cv.getBoundingClientRect();
  cv.width = Math.max(300, Math.floor(r.width * dpr));
  cv.height = Math.max(300, Math.floor(r.height * dpr));
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  draw();
}

function checkWin(g, p) {
  const dirs = [[1,0],[0,1],[1,1],[1,-1]];
  for (let r = 0; r < ROWS; r++) {
    for (let c = 0; c < COLS; c++) {
      if (g[r][c] !== p) continue;
      for (const [dr, dc] of dirs) {
        let k = 1;
        while (k < 4) {
          const nr = r + dr * k, nc = c + dc * k;
          if (nr < 0 || nr >= ROWS || nc < 0 || nc >= COLS || g[nr][nc] !== p) break;
          k++;
        }
        if (k === 4) return true;
      }
    }
  }
  return false;
}

function dropRow(g, c) {
  for (let r = ROWS - 1; r >= 0; r--) if (g[r][c] === 0) return r;
  return -1;
}

function evalBoard(g, p) {
  let s = 0;
  const opp = 3 - p;
  for (let r = 0; r < ROWS; r++) {
    if (g[r][3] === p) s += 4;
    else if (g[r][3] === opp) s -= 4;
    for (let c = 0; c < COLS; c++) {
      const v = g[r][c];
      if (v === 0) continue;
      const sign = v === p ? 3 : -3;
      if (c + 1 < COLS && g[r][c + 1] === v) s += sign;
      if (r + 1 < ROWS && g[r + 1][c] === v) s += sign;
    }
  }
  return s;
}

function negamax(g, depth, alpha, beta, p, moves) {
  const legal = ORDER.filter((c) => dropRow(g, c) !== -1);
  if (legal.length === 0) return 0;
  for (const c of legal) {
    const r = dropRow(g, c);
    g[r][c] = p;
    const w = checkWin(g, p);
    g[r][c] = 0;
    if (w) return 10000 - moves;
  }
  if (depth === 0) return evalBoard(g, p);
  let best = -1e9;
  for (const c of legal) {
    const r = dropRow(g, c);
    g[r][c] = p;
    const v = -negamax(g, depth - 1, -beta, -alpha, 3 - p, moves + 1);
    g[r][c] = 0;
    if (v > best) best = v;
    if (best > alpha) alpha = best;
    if (alpha >= beta) break;
  }
  return best;
}

function bestAiCol() {
  const d = parseInt(depthSlider.value, 10);
  const legal = ORDER.filter((c) => dropRow(grid, c) !== -1);
  let bestC = legal[0], bestV = -1e9;
  for (const c of legal) {
    const r = dropRow(grid, c);
    grid[r][c] = turn;
    if (checkWin(grid, turn)) { grid[r][c] = 0; return c; }
    const v = -negamax(grid, d - 1, -1e9, 1e9, 3 - turn, moveCount + 1);
    grid[r][c] = 0;
    if (v > bestV) { bestV = v; bestC = c; }
  }
  return bestC;
}

function playCol(c) {
  if (over || c < 0 || c >= COLS) return;
  const r = dropRow(grid, c);
  if (r === -1) return;
  grid[r][c] = turn;
  moveCount++;
  if (checkWin(grid, turn)) {
    over = true;
    statsEl.textContent = (turn === 1 ? "Red (You)" : "Yellow (AI)") + " wins!";
  } else if (moveCount >= COLS * ROWS) {
    over = true;
    statsEl.textContent = "Draw game!";
  } else {
    turn = 3 - turn;
    statsEl.textContent = turn === 1 ? "Red (You) to play." : "Yellow (AI) thinking...";
  }
  draw();
}

function draw() {
  const rect = cv.getBoundingClientRect();
  const w = rect.width, h = rect.height;
  ctx.clearRect(0, 0, w, h);
  const cell = Math.min(w / COLS, h / ROWS) * 0.9;
  const ox = (w - cell * COLS) / 2, oy = (h - cell * ROWS) / 2;
  ctx.fillStyle = "#1d4ed8";
  ctx.fillRect(ox, oy, cell * COLS, cell * ROWS);
  for (let r = 0; r < ROWS; r++) {
    for (let c = 0; c < COLS; c++) {
      const cx = ox + (c + 0.5) * cell, cy = oy + (r + 0.5) * cell;
      ctx.fillStyle = grid[r][c] === 0 ? "#020617" : (grid[r][c] === 1 ? "#ef4444" : "#facc15");
      ctx.beginPath(); ctx.arc(cx, cy, cell * 0.39, 0, 2 * Math.PI); ctx.fill();
    }
  }
}

cv.addEventListener("click", (e) => {
  if (over || turn !== 1 || aiTimer !== null) return;
  const rect = cv.getBoundingClientRect();
  const cell = Math.min(rect.width / COLS, rect.height / ROWS) * 0.9;
  const ox = (rect.width - cell * COLS) / 2;
  const col = Math.floor((e.clientX - rect.left - ox) / cell);
  if (col < 0 || col >= COLS) return;
  playCol(col);
  if (!over && turn === 2) {
    aiTimer = setTimeout(() => { aiTimer = null; if (!over && turn === 2) playCol(bestAiCol()); }, 120);
  }
});

depthSlider.addEventListener("input", () => { document.getElementById("dVal").textContent = depthSlider.value; });
document.getElementById("aiMoveBtn").addEventListener("click", () => {
  if (over || aiTimer !== null) return;
  playCol(bestAiCol());
});
document.getElementById("resetBtn").addEventListener("click", () => {
  if (aiTimer !== null) { clearTimeout(aiTimer); aiTimer = null; }
  grid = Array.from({ length: ROWS }, () => Array(COLS).fill(0));
  turn = 1; over = false; moveCount = 0;
  statsEl.textContent = "Red (You) to play. Click a column."; draw();
});
window.addEventListener("resize", resize);
resize();

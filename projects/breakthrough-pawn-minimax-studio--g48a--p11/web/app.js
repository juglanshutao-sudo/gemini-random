const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const statsEl = document.getElementById("stats");
const N = 8, CELL = 60, LOGICAL = N * CELL;
let grid = [], turn = 1, winner = 0, selected = null, gameGen = 0, timerId = null;

function hasPieces(g, side) {
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) if (g[r][c] === side) return true;
  return false;
}

function init() {
  gameGen++;
  if (timerId) { clearTimeout(timerId); timerId = null; }
  grid = Array.from({ length: N }, () => Array(N).fill(0));
  for (let r = 0; r < 2; r++) for (let c = 0; c < N; c++) { grid[r][c] = -1; grid[N - 1 - r][c] = 1; }
  turn = 1; winner = 0; selected = null;
  draw();
}

function legalMoves(g, t) {
  const mvs = [], dr = t === 1 ? -1 : 1;
  for (let r = 0; r < N; r++) {
    const nr = r + dr;
    if (nr < 0 || nr >= N) continue;
    for (let c = 0; c < N; c++) {
      if (g[r][c] !== t) continue;
      if (g[nr][c] === 0) mvs.push([r, c, nr, c]);
      for (const dc of [-1, 1]) {
        const nc = c + dc;
        if (nc >= 0 && nc < N && g[nr][nc] !== t) mvs.push([r, c, nr, nc]);
      }
    }
  }
  return mvs;
}

function evalBoard(g) {
  let s = 0;
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    if (g[r][c] === 1) { const a = N - 1 - r; s += 10 + a * a; }
    else if (g[r][c] === -1) { s -= 10 + r * r; }
  }
  return s;
}

function aiMove() {
  const myGen = gameGen;
  if (winner !== 0 || turn !== -1) return;
  const mvs = legalMoves(grid, -1);
  if (!mvs.length) { winner = 1; draw(); return; }
  let best = mvs[0], bestVal = 1e9;
  for (const [r1, c1, r2, c2] of mvs) {
    const g2 = grid.map((row) => row.slice());
    g2[r2][c2] = -1; g2[r1][c1] = 0;
    const val = (r2 === N - 1 || !hasPieces(g2, 1)) ? -10000 : evalBoard(g2);
    if (val < bestVal) { bestVal = val; best = [r1, c1, r2, c2]; }
  }
  if (myGen !== gameGen) return;
  const [r1, c1, r2, c2] = best;
  grid[r2][c2] = -1; grid[r1][c1] = 0;
  if (r2 === N - 1 || !hasPieces(grid, 1)) winner = -1;
  turn = 1;
  draw();
}

function draw() {
  const dpr = window.devicePixelRatio || 1;
  cv.style.width = `${LOGICAL}px`; cv.style.height = `${LOGICAL}px`;
  cv.width = LOGICAL * dpr; cv.height = LOGICAL * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    ctx.fillStyle = (r + c) % 2 === 0 ? "#1e293b" : "#0f172a";
    ctx.fillRect(c * CELL, r * CELL, CELL, CELL);
    if (selected && selected[0] === r && selected[1] === c) {
      ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 3;
      ctx.strokeRect(c * CELL + 2, r * CELL + 2, CELL - 4, CELL - 4);
    }
    if (grid[r][c] !== 0) {
      ctx.fillStyle = grid[r][c] === 1 ? "#f8fafc" : "#f43f5e";
      ctx.beginPath(); ctx.arc(c * CELL + CELL / 2, r * CELL + CELL / 2, 20, 0, 2 * Math.PI); ctx.fill();
    }
  }
  statsEl.textContent = winner === 1 ? "White (You) Win!" : winner === -1 ? "Red (AI) Wins!" : (turn === 1 ? "Your turn (White, move up)" : "AI thinking...");
}

cv.onclick = (e) => {
  if (winner !== 0 || turn !== 1) return;
  const rect = cv.getBoundingClientRect();
  const c = Math.floor(((e.clientX - rect.left) * LOGICAL / rect.width) / CELL);
  const r = Math.floor(((e.clientY - rect.top) * LOGICAL / rect.height) / CELL);
  if (r < 0 || r >= N || c < 0 || c >= N) return;
  if (grid[r][c] === 1) { selected = [r, c]; draw(); return; }
  if (selected) {
    const mvs = legalMoves(grid, 1);
    const ok = mvs.some(([r1, c1, r2, c2]) => r1 === selected[0] && c1 === selected[1] && r2 === r && c2 === c);
    if (ok) {
      grid[r][c] = 1; grid[selected[0]][selected[1]] = 0; selected = null;
      if (r === 0 || !hasPieces(grid, -1)) { winner = 1; draw(); return; }
      turn = -1; draw();
      const myGen = gameGen;
      timerId = setTimeout(() => { if (myGen === gameGen) aiMove(); }, 180);
    }
  }
};
document.getElementById("resetBtn").onclick = init;
init();

const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const statusEl = document.getElementById("status");
const DIRS = [[-1,-1],[-1,0],[-1,1],[0,-1],[0,1],[1,-1],[1,0],[1,1]];
let board = [], turn = 1, lastDpr = 0;

function syncHiDPI() {
  const dpr = window.devicePixelRatio || 1;
  if (dpr !== lastDpr) {
    lastDpr = dpr;
    cv.width = Math.round(420 * dpr); cv.height = Math.round(420 * dpr);
    cv.style.width = "420px"; cv.style.height = "420px";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
}

function flipsFor(r, c, p) {
  if (r < 0 || r >= 6 || c < 0 || c >= 6 || board[r][c] !== 0) return [];
  const opp = p === 1 ? 2 : 1, out = [];
  for (const [dr, dc] of DIRS) {
    const line = []; let nr = r + dr, nc = c + dc;
    while (nr >= 0 && nr < 6 && nc >= 0 && nc < 6 && board[nr][nc] === opp) {
      line.push([nr, nc]); nr += dr; nc += dc;
    }
    if (line.length && nr >= 0 && nr < 6 && nc >= 0 && nc < 6 && board[nr][nc] === p) out.push(...line);
  }
  return out;
}

function legalMoves(p) {
  const m = [];
  for (let r = 0; r < 6; r++) for (let c = 0; c < 6; c++) if (flipsFor(r, c, p).length) m.push([r, c]);
  return m;
}

function draw() {
  syncHiDPI();
  ctx.fillStyle = "#065f46"; ctx.fillRect(0, 0, 420, 420);
  const cell = 70;
  for (let r = 0; r < 6; r++) for (let c = 0; c < 6; c++) {
    ctx.strokeStyle = "#047857"; ctx.strokeRect(c * cell, r * cell, cell, cell);
    if (board[r][c]) {
      ctx.beginPath(); ctx.arc(c * cell + 35, r * cell + 35, 25, 0, Math.PI * 2);
      ctx.fillStyle = board[r][c] === 1 ? "#0f172a" : "#f8fafc"; ctx.fill();
    } else if (turn === 1 && flipsFor(r, c, 1).length) {
      ctx.beginPath(); ctx.arc(c * cell + 35, r * cell + 35, 6, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(250,204,21,0.6)"; ctx.fill();
    }
  }
  let b = 0, w = 0;
  board.forEach(row => row.forEach(v => { if (v === 1) b++; else if (v === 2) w++; }));
  if (turn === 0) statusEl.textContent = b > w ? `Black wins (${b}-${w})!` : (w > b ? `White AI wins (${w}-${b})!` : `Draw (${b}-${w})!`);
  else statusEl.textContent = `Black: ${b} | White AI: ${w} — ${turn === 1 ? "Your turn" : "AI thinking"}`;
}

function applyMove(r, c) {
  const fl = flipsFor(r, c, turn);
  if (!fl.length) return false;
  board[r][c] = turn; fl.forEach(([fr, fc]) => { board[fr][fc] = turn; });
  const nxt = turn === 1 ? 2 : 1;
  turn = legalMoves(nxt).length ? nxt : (legalMoves(turn).length ? turn : 0);
  draw();
  return true;
}

cv.addEventListener("click", (e) => {
  if (turn !== 1) return;
  const rect = cv.getBoundingClientRect();
  const c = Math.floor((e.clientX - rect.left) * (420 / rect.width) / 70);
  const r = Math.floor((e.clientY - rect.top) * (420 / rect.height) / 70);
  if (!applyMove(r, c)) return;
  while (turn === 2) {
    const mvs = legalMoves(2);
    if (!mvs.length) break;
    mvs.sort((a, b) => flipsFor(b[0], b[1], 2).length - flipsFor(a[0], a[1], 2).length);
    applyMove(mvs[0][0], mvs[0][1]);
  }
});

function reset() {
  board = Array.from({length: 6}, () => Array(6).fill(0));
  board[2][2] = board[3][3] = 2; board[2][3] = board[3][2] = 1; turn = 1; draw();
}
document.getElementById("reset").addEventListener("click", reset);
reset();

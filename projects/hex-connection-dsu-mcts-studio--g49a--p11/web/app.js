const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const statusEl = document.getElementById("status");
const N = 7, R = 24, OX = 90, OY = 65;
let board = [], over = false, lastDpr = 0;

function syncHiDPI() {
  const dpr = window.devicePixelRatio || 1;
  if (dpr !== lastDpr) {
    lastDpr = dpr;
    cv.width = Math.round(600 * dpr); cv.height = Math.round(440 * dpr);
    cv.style.width = "600px"; cv.style.height = "440px";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
}

function center(r, c) {
  return [OX + c * R * 1.78 + r * R * 0.89, OY + r * R * 1.54];
}

function checkWin(p) {
  const vis = Array.from({length: N}, () => Array(N).fill(false));
  const q = [];
  for (let i = 0; i < N; i++) {
    const r = p === 1 ? 0 : i, c = p === 1 ? i : 0;
    if (board[r][c] === p) { vis[r][c] = true; q.push([r, c]); }
  }
  const dirs = [[-1,0],[-1,1],[0,-1],[0,1],[1,-1],[1,0]];
  while (q.length) {
    const [r, c] = q.shift();
    if ((p === 1 && r === N - 1) || (p === 2 && c === N - 1)) return true;
    for (const [dr, dc] of dirs) {
      const nr = r + dr, nc = c + dc;
      if (nr >= 0 && nr < N && nc >= 0 && nc < N && !vis[nr][nc] && board[nr][nc] === p) {
        vis[nr][nc] = true; q.push([nr, nc]);
      }
    }
  }
  return false;
}

function draw() {
  syncHiDPI();
  ctx.fillStyle = "#020617"; ctx.fillRect(0, 0, 600, 440);
  for (let r = 0; r < N; r++) {
    for (let c = 0; c < N; c++) {
      const [x, y] = center(r, c);
      ctx.beginPath();
      for (let k = 0; k < 6; k++) {
        const a = Math.PI / 6 + k * Math.PI / 3;
        const px = x + (R - 1.5) * Math.cos(a), py = y + (R - 1.5) * Math.sin(a);
        if (k === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.fillStyle = board[r][c] === 1 ? "#ef4444" : (board[r][c] === 2 ? "#3b82f6" : "#1e293b");
      ctx.fill();
      ctx.strokeStyle = "#64748b"; ctx.lineWidth = 1.2; ctx.stroke();
    }
  }
}

function aiMove() {
  const empty = [];
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) if (board[r][c] === 0) empty.push([r, c]);
  if (!empty.length) return;
  empty.sort((a, b) => (Math.abs(a[0] - 3) + Math.abs(a[1] - 3)) - (Math.abs(b[0] - 3) + Math.abs(b[1] - 3)));
  const [mr, mc] = empty[0];
  board[mr][mc] = 2;
  if (checkWin(2)) { over = true; statusEl.textContent = "Blue AI wins!"; }
  else statusEl.textContent = "Red's turn (connect Top to Bottom)";
  draw();
}

cv.addEventListener("click", (e) => {
  if (over) return;
  const rect = cv.getBoundingClientRect();
  const mx = (e.clientX - rect.left) * (600 / rect.width);
  const my = (e.clientY - rect.top) * (440 / rect.height);
  let best = null, bestD = R * 0.95;
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    const [x, y] = center(r, c);
    const d = Math.hypot(mx - x, my - y);
    if (d < bestD) { bestD = d; best = [r, c]; }
  }
  if (!best || board[best[0]][best[1]] !== 0) return;
  board[best[0]][best[1]] = 1;
  if (checkWin(1)) { over = true; statusEl.textContent = "Red wins!"; draw(); return; }
  draw();
  aiMove();
});

function reset() {
  board = Array.from({length: N}, () => Array(N).fill(0));
  over = false; statusEl.textContent = "Red's turn (connect Top to Bottom)"; draw();
}
document.getElementById("reset").addEventListener("click", reset);
reset();

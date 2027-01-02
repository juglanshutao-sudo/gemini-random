const N = 15, CELL = 32, PAD = 31;
let grid = Array.from({ length: N }, () => Array(N).fill(0));
let turn = 1, winner = 0;

function syncHiDPI(canvas, w, h) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.round(w * dpr);
  canvas.height = Math.round(h * dpr);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return ctx;
}

function checkWin(r, c, p) {
  const dirs = [[1, 0], [0, 1], [1, 1], [1, -1]];
  for (const [dr, dc] of dirs) {
    let cnt = 1;
    for (const s of [1, -1]) {
      let nr = r + dr * s, nc = c + dc * s;
      while (nr >= 0 && nr < N && nc >= 0 && nc < N && grid[nr][nc] === p) { cnt++; nr += dr * s; nc += dc * s; }
    }
    if (cnt >= 5) return true;
  }
  return false;
}

if (typeof document !== "undefined") {
  const cv = document.getElementById("cv");
  const ctx = syncHiDPI(cv, 510, 510);
  const status = document.getElementById("status");
  function draw() {
    ctx.clearRect(0, 0, 510, 510);
    ctx.strokeStyle = "#3a2a12";
    for (let i = 0; i < N; i++) {
      ctx.beginPath(); ctx.moveTo(PAD, PAD + i * CELL); ctx.lineTo(PAD + (N - 1) * CELL, PAD + i * CELL); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(PAD + i * CELL, PAD); ctx.lineTo(PAD + i * CELL, PAD + (N - 1) * CELL); ctx.stroke();
    }
    for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) if (grid[r][c] !== 0) {
      ctx.beginPath(); ctx.arc(PAD + c * CELL, PAD + r * CELL, 13, 0, Math.PI * 2);
      ctx.fillStyle = grid[r][c] === 1 ? "#111" : "#f8f8f8"; ctx.fill(); ctx.stroke();
    }
  }
  cv.onclick = (e) => {
    if (winner) return;
    const rect = cv.getBoundingClientRect();
    const c = Math.round((e.clientX - rect.left - PAD) / CELL);
    const r = Math.round((e.clientY - rect.top - PAD) / CELL);
    if (r >= 0 && r < N && c >= 0 && c < N && grid[r][c] === 0) {
      grid[r][c] = turn;
      if (checkWin(r, c, turn)) { winner = turn; status.textContent = (turn === 1 ? "Black" : "White") + " wins!"; }
      else { turn = -turn; status.textContent = (turn === 1 ? "Black" : "White") + " to move"; }
      draw();
    }
  };
  document.getElementById("resetBtn").onclick = () => { grid = Array.from({ length: N }, () => Array(N).fill(0)); turn = 1; winner = 0; status.textContent = "Black to move"; draw(); };
  draw();
}

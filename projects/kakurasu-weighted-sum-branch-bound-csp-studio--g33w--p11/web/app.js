const canvas = document.getElementById("board");
const ctx = canvas.getContext("2d");
const statusEl = document.getElementById("status");
const N = 5;
const rowClues = [9, 6, 12, 7, 10];
const colClues = [9, 5, 5, 14, 9];
let grid = Array.from({ length: N }, () => Array(N).fill(0));
const cell = 64, pad = 64;

function draw() {
  ctx.fillStyle = "#0f172a";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.font = "bold 16px system-ui";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  for (let i = 0; i < N; i++) {
    ctx.fillStyle = "#94a3b8";
    ctx.fillText(String(i + 1), pad + i * cell + cell / 2, pad - 24);
    ctx.fillText(String(i + 1), pad - 24, pad + i * cell + cell / 2);
    const rSum = grid[i].reduce((a, v, c) => a + (v ? c + 1 : 0), 0);
    ctx.fillStyle = rSum === rowClues[i] ? "#22c55e" : "#f8fafc";
    ctx.fillText(String(rowClues[i]), pad + N * cell + 28, pad + i * cell + cell / 2);
    const cSum = grid.reduce((a, row, r) => a + (row[i] ? r + 1 : 0), 0);
    ctx.fillStyle = cSum === colClues[i] ? "#22c55e" : "#f8fafc";
    ctx.fillText(String(colClues[i]), pad + i * cell + cell / 2, pad + N * cell + 28);
  }
  for (let r = 0; r < N; r++) {
    for (let c = 0; c < N; c++) {
      ctx.fillStyle = grid[r][c] ? "#38bdf8" : "#1e293b";
      ctx.fillRect(pad + c * cell + 3, pad + r * cell + 3, cell - 6, cell - 6);
      ctx.strokeStyle = "#334155";
      ctx.strokeRect(pad + c * cell + 3, pad + r * cell + 3, cell - 6, cell - 6);
    }
  }
}

canvas.addEventListener("click", (e) => {
  const rect = canvas.getBoundingClientRect();
  const scaleX = canvas.width / rect.width;
  const scaleY = canvas.height / rect.height;
  const c = Math.floor(((e.clientX - rect.left) * scaleX - pad) / cell);
  const r = Math.floor(((e.clientY - rect.top) * scaleY - pad) / cell);
  if (r >= 0 && r < N && c >= 0 && c < N) { grid[r][c] ^= 1; draw(); }
});

function solveCSP() {
  const cands = rowClues.map((rc) => {
    const out = [];
    for (let m = 0; m < (1 << N); m++) {
      let s = 0;
      for (let c = 0; c < N; c++) if ((m >> c) & 1) s += c + 1;
      if (s === rc) out.push(m);
    }
    return out;
  });
  const suffixMax = Array(N + 1).fill(0);
  for (let r = N - 1; r >= 0; r--) suffixMax[r] = suffixMax[r + 1] + (r + 1);
  const colSums = Array(N).fill(0);
  const chosen = Array(N).fill(0);
  let found = false;
  function bt(r) {
    if (found) return;
    if (r === N) {
      if (colSums.every((v, i) => v === colClues[i])) {
        for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) grid[i][j] = (chosen[i] >> j) & 1;
        found = true;
      }
      return;
    }
    const remMax = suffixMax[r + 1];
    for (const m of cands[r]) {
      let ok = true;
      for (let c = 0; c < N; c++) {
        const nv = colSums[c] + (((m >> c) & 1) ? r + 1 : 0);
        if (nv > colClues[c] || nv + remMax < colClues[c]) { ok = false; break; }
      }
      if (!ok) continue;
      for (let c = 0; c < N; c++) if ((m >> c) & 1) colSums[c] += r + 1;
      chosen[r] = m;
      bt(r + 1);
      if (found) return;
      for (let c = 0; c < N; c++) if ((m >> c) & 1) colSums[c] -= r + 1;
    }
  }
  bt(0);
  statusEl.textContent = found ? "Solved via branch-and-bound CSP!" : "No solution exists for current clues.";
  draw();
}

document.getElementById("solve").onclick = solveCSP;
document.getElementById("clear").onclick = () => { grid = Array.from({ length: N }, () => Array(N).fill(0)); statusEl.textContent = ""; draw(); };
draw();

const canvas = document.getElementById("board");
const ctx = canvas.getContext("2d");
const statusEl = document.getElementById("status");
const N = 5;
const rowClues = [9, 6, 12, 7, 10];
const colClues = [9, 5, 5, 14, 9];
let grid = Array.from({ length: N }, () => Array(N).fill(0));
const cell = 60, pad = 70;

function draw() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.font = "bold 16px system-ui";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  for (let i = 0; i < N; i++) {
    ctx.fillStyle = "#94a3b8";
    ctx.fillText(String(i + 1), pad + i * cell + cell / 2, pad - 24);
    ctx.fillText(String(i + 1), pad - 24, pad + i * cell + cell / 2);
  }
  let allOk = true;
  for (let r = 0; r < N; r++) {
    let rs = 0;
    for (let c = 0; c < N; c++) {
      if (grid[r][c]) rs += c + 1;
      const x = pad + c * cell, y = pad + r * cell;
      ctx.fillStyle = grid[r][c] ? "#3b82f6" : "#0f172a";
      ctx.fillRect(x + 2, y + 2, cell - 4, cell - 4);
      ctx.strokeStyle = "#475569";
      ctx.strokeRect(x + 2, y + 2, cell - 4, cell - 4);
    }
    const ok = rs === rowClues[r];
    if (!ok) allOk = false;
    ctx.fillStyle = ok ? "#4ade80" : (rs > rowClues[r] ? "#f87171" : "#f8fafc");
    ctx.fillText(String(rowClues[r]), pad + N * cell + 28, pad + r * cell + cell / 2);
  }
  for (let c = 0; c < N; c++) {
    let cs = 0;
    for (let r = 0; r < N; r++) if (grid[r][c]) cs += r + 1;
    const ok = cs === colClues[c];
    if (!ok) allOk = false;
    ctx.fillStyle = ok ? "#4ade80" : (cs > colClues[c] ? "#f87171" : "#f8fafc");
    ctx.fillText(String(colClues[c]), pad + c * cell + cell / 2, pad + N * cell + 28);
  }
  statusEl.textContent = allOk ? "SOLVED! All weighted sums match." : "Click cells to toggle";
}

function solveCSP() {
  const rowCands = rowClues.map((t) => {
    const out = [];
    for (let m = 0; m < (1 << N); m++) {
      let s = 0;
      for (let c = 0; c < N; c++) if ((m >> c) & 1) s += c + 1;
      if (s === t) out.push(m);
    }
    return out;
  });
  const colSum = Array(N).fill(0);
  const chosen = Array(N).fill(0);
  function dfs(r) {
    if (r === N) return colSum.every((v, i) => v === colClues[i]);
    for (const m of rowCands[r]) {
      let ok = true;
      for (let c = 0; c < N; c++) if (colSum[c] + (((m >> c) & 1) ? r + 1 : 0) > colClues[c]) { ok = false; break; }
      if (!ok) continue;
      for (let c = 0; c < N; c++) if ((m >> c) & 1) colSum[c] += r + 1;
      chosen[r] = m;
      if (dfs(r + 1)) return true;
      for (let c = 0; c < N; c++) if ((m >> c) & 1) colSum[c] -= r + 1;
    }
    return false;
  }
  if (dfs(0)) {
    for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) grid[r][c] = (chosen[r] >> c) & 1;
    draw();
  }
}

canvas.addEventListener("click", (e) => {
  const rect = canvas.getBoundingClientRect();
  const c = Math.floor((e.clientX - rect.left - pad) / cell);
  const r = Math.floor((e.clientY - rect.top - pad) / cell);
  if (r >= 0 && r < N && c >= 0 && c < N) { grid[r][c] ^= 1; draw(); }
});
document.getElementById("solveBtn").onclick = solveCSP;
document.getElementById("clearBtn").onclick = () => { grid = Array.from({ length: N }, () => Array(N).fill(0)); draw(); };
draw();

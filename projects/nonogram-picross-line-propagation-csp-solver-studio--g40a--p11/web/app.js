const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const rowClues = [[1, 1], [5], [5], [3], [1]];
const colClues = [[2], [4], [4], [4], [2]];
const N = 5;
let grid = Array.from({ length: N }, () => Array(N).fill(0));

function linePossibilities(len, clue, cur) {
  const clean = clue.filter(c => c > 0);
  if (!clean.length) return cur.every(v => v !== 1) ? [Array(len).fill(0)] : [];
  const out = [];
  function dfs(idx, pos, row) {
    if (idx === clean.length) {
      for (let k = pos; k < len; k++) if (cur[k] === 1) return;
      out.push(row.concat(Array(len - pos).fill(0)));
      return;
    }
    const run = clean[idx];
    const rem = clean.slice(idx + 1).reduce((a, b) => a + b, 0) + Math.max(0, clean.length - idx - 1);
    for (let s = pos; s <= len - run - rem; s++) {
      let ok = true;
      for (let k = pos; k < s; k++) if (cur[k] === 1) { ok = false; break; }
      if (!ok) break;
      for (let k = s; k < s + run; k++) if (cur[k] === 0) { ok = false; break; }
      if (!ok) continue;
      if (s + run < len && cur[s + run] === 1) continue;
      const nxt = row.concat(Array(s - pos).fill(0), Array(run).fill(1));
      if (s + run < len) dfs(idx + 1, s + run + 1, nxt.concat([0]));
      else dfs(idx + 1, s + run, nxt);
    }
  }
  dfs(0, 0, []);
  return out;
}

function solveCSP(rClues, cClues) {
  const g = Array.from({ length: N }, () => Array(N).fill(-1));
  let changed = true;
  while (changed) {
    changed = false;
    for (let r = 0; r < N; r++) {
      const poss = linePossibilities(N, rClues[r], g[r]);
      if (!poss.length) return null;
      for (let c = 0; c < N; c++) {
        const v0 = poss[0][c];
        if (g[r][c] === -1 && poss.every(p => p[c] === v0)) { g[r][c] = v0; changed = true; }
      }
    }
    for (let c = 0; c < N; c++) {
      const col = g.map(row => row[c]);
      const poss = linePossibilities(N, cClues[c], col);
      if (!poss.length) return null;
      for (let r = 0; r < N; r++) {
        const v0 = poss[0][r];
        if (g[r][c] === -1 && poss.every(p => p[r] === v0)) { g[r][c] = v0; changed = true; }
      }
    }
  }
  return g.map(row => row.map(v => (v === 1 ? 1 : 0)));
}

function draw() {
  ctx.fillStyle = "#0b1020"; ctx.fillRect(0, 0, cv.width, cv.height);
  const cell = 64, off = 72;
  ctx.fillStyle = "#93c5fd"; ctx.font = "14px monospace";
  for (let r = 0; r < N; r++) ctx.fillText(rowClues[r].join(" "), 16, off + r * cell + 38);
  for (let c = 0; c < N; c++) ctx.fillText(colClues[c].join(" "), off + c * cell + 24, 42);
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    ctx.fillStyle = grid[r][c] ? "#38bdf8" : "#1e293b";
    ctx.fillRect(off + c * cell, off + r * cell, cell - 4, cell - 4);
  }
}
cv.addEventListener("click", e => {
  const rect = cv.getBoundingClientRect();
  const c = Math.floor((e.clientX - rect.left - 72) / 64), r = Math.floor((e.clientY - rect.top - 72) / 64);
  if (r >= 0 && r < N && c >= 0 && c < N) { grid[r][c] ^= 1; draw(); }
});
document.getElementById("solve").addEventListener("click", () => {
  const ans = solveCSP(rowClues, colClues);
  if (ans) { grid = ans; draw(); }
});
document.getElementById("clear").addEventListener("click", () => { grid = Array.from({ length: N }, () => Array(N).fill(0)); draw(); });
draw();
